//! 方案 B 原型：Rust 引擎 + loopback HTTP/Socket.IO 兼容桥。
//!
//! 目标：让 qq-farm-evolution 的 Vue 面板直接连到 qq-farm-rust 的
//! `AppContext`，不启动 Node sidecar。当前版本覆盖健康检查、本地登录、
//! 账号/状态/地块/好友/日志与实时事件转发。

use std::{collections::HashMap, path::{Path, PathBuf}, sync::Arc};

use anyhow::Context;
use axum::{
    extract::{Query, State},
    http::HeaderMap,
    routing::get,
    Json, Router,
};
use qq_farm_app::{
    events::AppEvent,
    runtime_lease::EngineLease,
    session::AppContext,
};
use serde_json::{json, Value};
use socketioxide::{extract::SocketRef, SocketIo};
use tokio::sync::broadcast::error::RecvError;
use tower_http::services::{ServeDir, ServeFile};

#[derive(Clone)]
struct Credentials {
    username: String,
    password: String,
}

#[derive(Clone)]
struct BridgeState {
    app: Arc<AppContext>,
    credentials: Credentials,
    token: String,
}

fn load_or_create_credentials(data_dir: &Path) -> anyhow::Result<Credentials> {
    let path = data_dir.join("admin-credentials.txt");
    if path.exists() {
        let text = std::fs::read_to_string(&path)?;
        let username = text
            .lines()
            .find_map(|line| line.strip_prefix("username="))
            .map(str::trim)
            .filter(|s| !s.is_empty());
        let password = text
            .lines()
            .find_map(|line| line.strip_prefix("password="))
            .map(str::trim)
            .filter(|s| !s.is_empty());
        return match (username, password) {
            (Some(u), Some(p)) => Ok(Credentials { username: u.to_string(), password: p.to_string() }),
            _ => anyhow::bail!("管理员凭据文件格式错误：{}", path.display()),
        };
    }

    let credentials = Credentials {
        username: "farm_admin".to_string(),
        password: format!("Aa1_{}", uuid::Uuid::new_v4().simple()),
    };
    std::fs::write(
        &path,
        format!(
            "username={}\npassword={}\n# 方案 B 兼容桥首次启动自动生成。\n",
            credentials.username, credentials.password
        ),
    )?;
    Ok(credentials)
}

fn ok(data: Value) -> Json<Value> {
    Json(json!({ "ok": true, "data": data }))
}

fn fail(error: impl std::fmt::Display) -> Json<Value> {
    Json(json!({ "ok": false, "error": error.to_string() }))
}

fn app_result<T: serde::Serialize>(result: qq_farm_app::AppResult<T>) -> Json<Value> {
    match result {
        Ok(value) => match serde_json::to_value(value) {
            Ok(value) => ok(value),
            Err(error) => fail(error),
        },
        Err(error) => fail(error),
    }
}

fn authorized(state: &BridgeState, headers: &HeaderMap) -> bool {
    headers
        .get("x-admin-token")
        .and_then(|value| value.to_str().ok())
        .is_some_and(|value| value == state.token)
}

async fn health() -> Json<Value> {
    Json(json!({
        "ok": true,
        "bridge": "qq-farm-bridge",
        "engine": "qq-farm-rust",
        "version": "0.1.0"
    }))
}

async fn ping() -> Json<Value> {
    health().await
}

async fn login(State(state): State<BridgeState>, Json(body): Json<Value>) -> Json<Value> {
    let username = body.get("username").and_then(Value::as_str).unwrap_or("");
    let password = body.get("password").and_then(Value::as_str).unwrap_or("");
    if username == state.credentials.username && password == state.credentials.password {
        ok(json!({
            "token": state.token,
            "username": state.credentials.username,
            "role": "admin"
        }))
    } else {
        fail("用户名或密码不正确")
    }
}

async fn user_me(State(state): State<BridgeState>, headers: HeaderMap) -> Json<Value> {
    if !authorized(&state, &headers) {
        return fail("未登录或令牌无效");
    }
    ok(json!({
        "username": state.credentials.username,
        "role": "admin"
    }))
}

async fn auth_validate(State(state): State<BridgeState>, headers: HeaderMap) -> Json<Value> {
    if !authorized(&state, &headers) {
        return fail("令牌无效");
    }
    ok(json!({ "valid": true }))
}

async fn accounts(State(state): State<BridgeState>) -> Json<Value> {
    ok(qq_farm_app::accounts::list_accounts_enriched(&state.app, None))
}

fn account_id(params: &HashMap<String, String>) -> Result<&str, Json<Value>> {
    params
        .get("accountId")
        .or_else(|| params.get("account_id"))
        .map(String::as_str)
        .ok_or_else(|| fail("缺少 accountId 参数"))
}

async fn status(
    State(state): State<BridgeState>,
    Query(params): Query<HashMap<String, String>>,
) -> Json<Value> {
    let id = match account_id(&params) {
        Ok(id) => id,
        Err(error) => return error,
    };
    app_result(Ok(qq_farm_app::farm::panel_status_with_progress(&state.app, id)))
}

async fn lands(
    State(state): State<BridgeState>,
    Query(params): Query<HashMap<String, String>>,
) -> Json<Value> {
    let id = match account_id(&params) {
        Ok(id) => id,
        Err(error) => return error,
    };
    app_result(qq_farm_app::farm::lands(&state.app, id).await)
}

async fn friends(
    State(state): State<BridgeState>,
    Query(params): Query<HashMap<String, String>>,
) -> Json<Value> {
    let id = match account_id(&params) {
        Ok(id) => id,
        Err(error) => return error,
    };
    let force = params.get("force").is_some_and(|v| v == "1" || v.eq_ignore_ascii_case("true"));
    app_result(qq_farm_app::friend::list_friends(&state.app, id, force).await)
}

async fn logs(
    State(state): State<BridgeState>,
    Query(params): Query<HashMap<String, String>>,
) -> Json<Value> {
    let account = params
        .get("accountId")
        .map(String::as_str)
        .filter(|id| !id.is_empty() && *id != "all");
    let limit = params
        .get("limit")
        .and_then(|v| v.parse::<usize>().ok())
        .unwrap_or(200);
    let logs = qq_farm_app::farm::engine_global_logs(&state.app, account, limit);
    match serde_json::to_value(logs) {
        Ok(value) => ok(value),
        Err(error) => fail(error),
    }
}

async fn settings(
    State(state): State<BridgeState>,
    Query(params): Query<HashMap<String, String>>,
) -> Json<Value> {
    let id = match account_id(&params) {
        Ok(id) => id,
        Err(error) => return error,
    };
    ok(qq_farm_app::settings::settings_panel(id, &state.credentials.username))
}

#[tokio::main]
async fn main() -> anyhow::Result<()> {
    tracing_subscriber::fmt::init();

    let data_dir = qq_farm_core::config::get_data_dir();
    std::fs::create_dir_all(&data_dir)?;
    let _lease = EngineLease::acquire_for(&data_dir, "bridge")
        .context("无法获取的数据目录互斥锁，可能已有桌面端在运行")?;

    let credentials = load_or_create_credentials(&data_dir)?;
    let app = Arc::new(qq_farm_app::bootstrap::assemble_app_context(
        16,
        "https://game.qq.com",
    ));
    let web_dir = std::env::var_os("BRIDGE_WEB_DIR")
        .map(PathBuf::from)
        .unwrap_or_else(|| {
            PathBuf::from(env!("CARGO_MANIFEST_DIR")).join("../vendor/evolution/web/dist")
        });
    anyhow::ensure!(web_dir.join("index.html").exists(), "未找到面板构建产物：{}", web_dir.display());

    let state = BridgeState {
        app: app.clone(),
        credentials,
        token: uuid::Uuid::new_v4().simple().to_string(),
    };

    let (socket_layer, io) = SocketIo::new_layer();
    io.ns("/", async |socket: SocketRef| {
        let ready = json!({ "ok": true, "ts": std::time::SystemTime::now()
            .duration_since(std::time::UNIX_EPOCH)
            .map(|d| d.as_millis())
            .unwrap_or(0) });
        let _ = socket.emit("ready", &ready);
        socket.on("subscribe", async |socket: SocketRef| {
            let payload = json!({ "ok": true });
            let _ = socket.emit("subscribed", &payload);
        });
    });

    let mut receiver = app.subscribe_events();
    let broadcaster = io.clone();
    tokio::spawn(async move {
        loop {
            match receiver.recv().await {
                Ok(event) => {
                    for realtime in AppEvent::from(event).to_realtime() {
                        let _ = broadcaster.emit(realtime.event_type, &realtime.payload);
                    }
                }
                Err(RecvError::Lagged(_)) => continue,
                Err(RecvError::Closed) => break,
            }
        }
    });

    let index = web_dir.join("index.html");
    let app = Router::new()
        .route("/api/health", get(health))
        .route("/api/ping", get(ping))
        .route("/api/login", axum::routing::post(login))
        .route("/api/user/me", get(user_me))
        .route("/api/auth/validate", get(auth_validate))
        .route("/api/accounts", get(accounts))
        .route("/api/status", get(status))
        .route("/api/lands", get(lands))
        .route("/api/friends", get(friends))
        .route("/api/logs", get(logs))
        .route("/api/settings", get(settings))
        .fallback_service(ServeDir::new(&web_dir).fallback(ServeFile::new(index)))
        .with_state(state)
        .layer(socket_layer);

    let port = std::env::var("BRIDGE_PORT")
        .ok()
        .and_then(|v| v.parse::<u16>().ok())
        .unwrap_or(39109);
    let listener = tokio::net::TcpListener::bind(("127.0.0.1", port)).await?;
    println!("方案 B 兼容桥已启动: http://127.0.0.1:{port}");
    println!("数据目录: {}", data_dir.display());
    println!("面板目录: {}", web_dir.display());
    axum::serve(listener, app).await?;
    Ok(())
}
