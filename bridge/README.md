# 方案 B 兼容桥原型

Rust 引擎 + loopback HTTP/Socket.IO 兼容桥。目标：让 `qq-farm-evolution` 的 Vue 面板直接连到 `qq-farm-rust` 的 `AppContext`，不启动 Node sidecar。

## 当前能力

- 复用 `qq-farm-app::bootstrap::assemble_app_context` 启动真实 Rust 引擎
- `EngineLease` 与桌面端共用数据目录互斥锁，避免双开
- 只监听 `127.0.0.1`，端口由 `BRIDGE_PORT` 指定（默认 `39109`）
- 本地管理员凭据与路线 A 同格式：`admin-credentials.txt`
- 已实现：`/api/health`、`/api/ping`、`/api/login`、`/api/user/me`、`/api/auth/validate`、`/api/accounts`、`/api/status`、`/api/lands`、`/api/friends`、`/api/logs`、`/api/settings`
- Socket.IO：`ready` / `subscribe` / `subscribed`，并把 `AppEvent::to_realtime()` 的 `status:update` / `log:new` / `account-log:new` 广播给面板
- 静态面板：由 `BRIDGE_WEB_DIR` 指向 `web/dist`，未匹配的 API 之外路径回退 `index.html`

完整端点覆盖情况见 [`contracts/BRIDGE_MAPPING.md`](../contracts/BRIDGE_MAPPING.md)。

## 运行

```bash
# 先准备面板构建产物（可复用路线 A 的构建缓存）
export BRIDGE_WEB_DIR=/path/to/qq-farm-evolution/web/dist
export FARM_DATA_DIR=/path/to/bridge-data
export BRIDGE_PORT=39109

cd bridge
cargo run
```

浏览器打开 `http://127.0.0.1:39109`。首次启动会在 `FARM_DATA_DIR/admin-credentials.txt` 生成 `farm_admin` 和随机密码。

## 已知边界

这是原型，不是完整替代路线 A：

- 183 个 Web 端点中，80 个已有 Rust 门面可直接覆盖，31 个需薄适配，27 个业务增量缺失，45 个属于 Web 专有体系
- 好友牧场、以薯换福等缺失业务仍需按 `FEATURE_GAP.md` 移植
- 用户/权限、抓包、诊断、代理等 Web 基础设施只做占位，不接游戏网关
- 尚未做 GET/POST 参数结构逐端点回归，也未做真实账号实机验证
