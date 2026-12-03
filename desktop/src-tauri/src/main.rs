#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

use std::{
    io,
    net::TcpListener,
    path::Path,
    process::{Child, Command, Stdio},
    sync::Mutex,
    thread,
    time::Duration,
};

use tauri::{Manager, RunEvent};
use tauri_plugin_updater::UpdaterExt;

struct BackendProcess(Mutex<Option<Child>>);

#[derive(Clone, serde::Serialize)]
struct UpdateInfo {
    version: String,
    current_version: String,
    body: Option<String>,
}

#[tauri::command]
async fn check_update(app: tauri::AppHandle) -> Result<Option<UpdateInfo>, String> {
    let updater = app.updater_builder().build().map_err(|e| e.to_string())?;
    match updater.check().await.map_err(|e| e.to_string())? {
        Some(update) => Ok(Some(UpdateInfo {
            version: update.version.clone(),
            current_version: update.current_version.clone(),
            body: update.body.clone(),
        })),
        None => Ok(None),
    }
}

#[tauri::command]
async fn install_update(app: tauri::AppHandle) -> Result<(), String> {
    let updater = app.updater_builder().build().map_err(|e| e.to_string())?;
    if let Some(update) = updater.check().await.map_err(|e| e.to_string())? {
        update
            .download_and_install(|_, _| {}, || {})
            .await
            .map_err(|e| e.to_string())?;
    }
    Ok(())
}

fn find_free_port() -> io::Result<u16> {
    let listener = TcpListener::bind(("127.0.0.1", 0))?;
    Ok(listener.local_addr()?.port())
}

fn read_credentials(path: &Path) -> Option<(String, String)> {
    let text = std::fs::read_to_string(path).ok()?;
    let mut username = None;
    let mut password = None;
    for line in text.lines() {
        if let Some(value) = line.strip_prefix("username=") {
            username = Some(value.trim().to_string());
        } else if let Some(value) = line.strip_prefix("password=") {
            password = Some(value.trim().to_string());
        }
    }
    match (username, password) {
        (Some(u), Some(p)) if !u.is_empty() && !p.is_empty() => Some((u, p)),
        _ => None,
    }
}

fn generate_password(node_path: &Path) -> io::Result<String> {
    let script = "const c=require('crypto');process.stdout.write('Aa1_'+c.randomBytes(24).toString('base64url'))";
    let output = Command::new(node_path).arg("-e").arg(script).output()?;
    if !output.status.success() {
        return Err(io::Error::new(
            io::ErrorKind::Other,
            "生成管理员密码失败",
        ));
    }
    Ok(String::from_utf8_lossy(&output.stdout).trim().to_string())
}

fn ensure_admin_credentials(path: &Path, node_path: &Path) -> io::Result<(String, String)> {
    if path.exists() {
        return read_credentials(path).ok_or_else(|| {
            io::Error::new(
                io::ErrorKind::InvalidData,
                format!("管理员凭据文件格式错误：{}", path.display()),
            )
        });
    }

    let username = "farm_admin".to_string();
    let password = generate_password(node_path)?;
    let content = format!(
        "username={}\npassword={}\n# 首次启动自动生成，请妥善保管。\n# 在面板中修改密码后，此文件不会自动更新。\n",
        username, password
    );
    std::fs::write(path, content)?;
    Ok((username, password))
}

fn main() {
    let app = tauri::Builder::default()
        .plugin(tauri_plugin_updater::Builder::new().build())
        .invoke_handler(tauri::generate_handler![check_update, install_update])
        .setup(|app| -> Result<(), Box<dyn std::error::Error>> {
            let handle = app.handle().clone();
            let port = find_free_port()?;

            let mut resource_dir = app.path().resource_dir()?;
            if !resource_dir.join("node").exists() {
                resource_dir = std::path::PathBuf::from(env!("CARGO_MANIFEST_DIR"));
            }

            let node_name = if cfg!(windows) { "node.exe" } else { "node" };
            let node_path = resource_dir.join("node").join(node_name);
            let core_dir = resource_dir.join("evolution").join("core");
            let app_dir = app.path().app_data_dir()?;
            let data_dir = app_dir.join("data");
            std::fs::create_dir_all(&data_dir)?;

            let credential_path = app_dir.join("admin-credentials.txt");
            let first_run = !credential_path.exists();
            let (admin_user, admin_password) = ensure_admin_credentials(&credential_path, &node_path)?;

            let mut cmd = Command::new(&node_path);
            cmd.current_dir(&core_dir)
                .arg("client.js")
                .env("ADMIN_PORT", port.to_string())
                .env("FARM_DATA_DIR", &data_dir)
                .env("NODE_ENV", "production")
                .env("CAPTURE_ADVERTISE_IPS", "127.0.0.1")
                .env("FARM_ADMIN_USERNAME", &admin_user)
                .env("FARM_ADMIN_PASSWORD", &admin_password)
                .stdout(Stdio::null())
                .stderr(Stdio::null());

            #[cfg(windows)]
            {
                use std::os::windows::process::CommandExt;
                const CREATE_NO_WINDOW: u32 = 0x0800_0000;
                cmd.creation_flags(CREATE_NO_WINDOW);
            }

            let child = cmd.spawn().map_err(|e| {
                std::io::Error::new(
                    e.kind(),
                    format!("无法启动 Node 后端 {}：{}", node_path.display(), e),
                )
            })?;
            app.manage(BackendProcess(Mutex::new(Some(child))));

            let credential_path_for_ui = credential_path.clone();
            thread::spawn(move || {
                for _ in 0..120 {
                    if TcpListener::bind(("127.0.0.1", port)).is_err() {
                        if let Some(window) = handle.get_webview_window("main") {
                            let _ = window.eval(&format!(
                                "window.location.replace('http://127.0.0.1:{port}')"
                            ));
                            if first_run {
                                let path_js = format!("{:?}", credential_path_for_ui.display().to_string());
                                let _ = window.eval(&format!(
                                    "setTimeout(()=>{{const d=document.createElement('div');d.style.cssText='position:fixed;left:16px;bottom:16px;z-index:99999;max-width:70vw;padding:12px 16px;border-radius:8px;background:#fff3cd;color:#664d03;border:1px solid #ffecb5;font:14px sans-serif;box-shadow:0 4px 16px rgba(0,0,0,.15)';d.textContent='首次启动已生成管理员账号，请查看 '+{};document.body.appendChild(d);}},1200)",
                                    path_js
                                ));
                            }
                        }
                        return;
                    }
                    thread::sleep(Duration::from_millis(500));
                }
                if let Some(window) = handle.get_webview_window("main") {
                    let _ = window.eval(
                        "document.body.innerHTML='<div class=\"err\">后端启动超时，请检查 resources/runtime 是否完整</div>'",
                    );
                }
            });

            Ok(())
        })
        .build(tauri::generate_context!())
        .expect("Tauri 初始化失败");

    app.run(|app: &tauri::AppHandle, event| {
        if matches!(event, RunEvent::Exit) {
            if let Some(state) = app.try_state::<BackendProcess>() {
                if let Ok(mut guard) = state.0.lock() {
                    if let Some(child) = guard.as_mut() {
                        let _ = child.kill();
                        let _ = child.wait();
                    }
                }
            }
        }
    });
}
