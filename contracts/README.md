# API 契约目录

这里用于记录路线 B（Rust 引擎 + 兼容桥）所需的接口映射。

计划产物：

- `api-surface.md`：从 `qq-farm-evolution/core/src` 提取的 HTTP 路由与 Socket.IO 事件清单；
- `ipc-mapping.md`：每个端点/事件到 `qq-farm-app` 命令或事件的映射；
- `fixtures/`：脱敏的请求/回包样例，用于契约测试。

当前状态：待 P1 阶段生成。不要在此目录保存登录 Code、Cookie 或面板密码。
