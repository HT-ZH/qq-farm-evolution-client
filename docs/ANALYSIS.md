# 深度分析：qq-farm-evolution × qq-farm-rust

## 1. 快照与来源

| 项目 | 数据 |
| --- | --- |
| 分析时间 | 2026-12-03 17:19 GMT+8 |
| 基准仓库 | `Xb-Fishing/qq-farm-evolution`，`main` @ `6ed8b1dbfa1319df02efc34c0bad49c102e49311`（2026-12-02），package.json version `2.3.48` |
| 底座仓库 | `it00021hot/qq-farm-rust`，`main` @ `f41d70a8496213334762cff788e3d9427f1cb1be`（2026-10-26），workspace version `0.3.13` |
| 对齐文档 | `qq-farm-rust/docs/SYNC.md`，最近对齐基准为 `qq-farm-bot@28a9614`（2026-10-25） |

> 说明：`qq-farm-evolution` 不是 `qq-farm-rust` 的 fork，两者是同源不同分支的独立仓库。Web 版 README 致谢上游 `qq-farm-bot`；Rust 版 SYNC.md 的对照对象也是 `qq-farm-bot`。这解释了为什么业务语义可以对齐、代码却不能机械覆盖。

## 2. 两个仓库到底是什么

### 2.1 qq-farm-evolution：功能最全的“本地服务 + Web 面板”

根目录是 pnpm workspace：

```
core/    Node.js 后端：网关连接、TSDK/WASM、自动化任务、活动、HTTP + Socket.IO API、数据持久化
web/     Vue 3 + Vite + UnoCSS 控制面板
docs/    变更日志、活动更新手册、TSDK 更新手册
Docker Compose / start.sh / start.bat
```

它的“本地网页运行”准确地说是：

- 后端监听 `localhost:3007`，前端构建后由后端托管；
- 可以用 Docker Compose 部署，也有手机抓包代理端口 `18000–18999`；
- 理论上可以反向代理到公网，但官方没有做远程访问的安全加固（面板密码是主要防线）；
- 安装门槛是 Node 20.19+ / pnpm 10 / Git，或者 Docker；对“每台机器都要装一遍”的场景不友好。

功能侧，v2.3.13 → v2.3.48 的高频迭代集中在：好友牧场整套系统、以薯换福活动、登录链路稳定性、通信预算与协议序号隔离、物品/图标识别。这些是 Rust 版尚未覆盖的部分。

### 2.2 qq-farm-rust：已经具备“客户端”形态

```
crates/qq-farm-core/     网关、登录、调度、活动、统计
crates/qq-farm-app/      UI 无关门面（LocalOwner，IPC 调用）
crates/qq-farm-desktop/  Tauri v2 桌面宿主
crates/qq-farm-gpui/     GPUI Kit 原生桌面宿主
desktop-ui/              SoybeanAdmin + NaiveUI 前端
proto/                   protobuf 定义
.github/workflows/       打 tag 自动构建 Windows NSIS / macOS DMG / latest.json
```

它已经解决了“随时在不同地方运行”的交付问题：

- Windows / macOS 安装包；
- 托盘、窗口隐藏、自动更新；
- 数据落在 OS 应用数据目录，`FARM_DATA_DIR` 可覆盖；
- 双桌面宿主共用 `qq-farm-app`，同一数据目录有互斥锁，避免多开互踢。

但它也主动砍掉了一些东西：HTTP/Socket 面板服务 crate `qq-farm-server` 已删除，旧活动中心全部过期，NapCat 设置页签移除，MeoW 推送不对齐。也就是说，**它不是一个“带 Web 面板的服务器”，而是一个纯桌面程序**。

## 3. 关键差距：约 5 周的业务增量

Rust 版 SYNC.md 明确写着“代码侧已知业务差已清”，但那是相对 `qq-farm-bot@28a9614`（2026-10-25）。Web 版在此之后继续迭代到 v2.3.48（2026-12-02），新增内容按影响面排序：

| 增量 | Web 版版本 | Rust 版状态 | 影响 |
| --- | --- | --- | --- |
| 好友牧场：动物/幼崽购买放养、补草、生产收获、任务领取 | v2.3.13–v2.3.30 | 未同步 | 整块业务缺失，涉及协议、UI、数据模型 |
| 好友牧场自动巡查/清理核对/污物容量 | v2.3.26–v2.3.33 | 未同步 | 自动化调度与好友筛选逻辑变化 |
| 智能补栏 / 智能供草 / 自动核账 | v2.3.19–v2.3.20 | 未同步 | 消耗预留、库存校验、补购策略 |
| 以薯换福：铺价、红薯种植收获、分红领取、好友比价、自动托管 | v2.3.36–v2.3.48 | 未同步 | 新活动链路 + 新物品识别 |
| 黄金果实 / 普通果实分开自动售卖、锁定堆栈跳过 | v2.3.43–v2.3.46 | 部分（Rust 有 sell 与条件售卖，细分规则待核验） | 售卖结果正确性 |
| 微信/QQ 登录切换、扫码后直接启动、旧连接隔离 | v2.3.35/v2.3.47/v2.3.48 | 部分（Rust 已有扫码与换码重连，新修复未同步） | 掉线重登稳定性 |
| 通信预算、协议序号隔离、请求超时保护 | v2.3.29/v2.3.32 | 部分（Rust 有 FIFO 互斥与帧序锁，预算模型未同步） | 高频操作被限流/治理 |
| 删除好友、好友列表字段与筛选 | v2.3.40/v2.3.41 | 部分（Rust 有删除好友与黑名单，字段/筛选待核验） | 面板一致性 |
| 节令奖励种子、图标、客户端版本更新 | v2.3.18/v2.3.44 | 资源版本不同 | 图标缺失、连接版本不匹配 |

完整条目见 [FEATURE_GAP.md](FEATURE_GAP.md)。

## 4. 为什么“覆盖合并”不可行

1. **语言与运行时不可覆盖**：Node 的 `core/src` 与 Rust 的 `crates/` 没有文件级对应关系；覆盖只会导致两边都跑不起来。
2. **IPC ≠ HTTP**：Rust 桌面端经 IPC 调 `qq-farm-app`，明确不走 HTTP；直接把 Vue 面板搬过来，所有请求都会失败。
3. **服务层已被删除**：Rust 版刻意移除 `qq-farm-server`，想把 Web 面板塞回去需要重新引入 axum/socketioxide 服务层（`Cargo.toml` 里依赖仍在，但 crate 不在 workspace）。
4. **协议资源版本绑定**：Web 版和 Rust 版各自维护 `tsdk.wasm` / `tsdk-wx.wasm`、客户端版本 `1.15.x`、game_config。混用会导致登录失败或掉线。
5. **数据模型不同**：账号、好友、活动、日志的字段名和持久化格式不同，迁移需要映射层，不能只换目录。
6. **许可证不清**：两仓库 GitHub 元数据均为 `license: null`。Web 版 README 写“仅供学习和研究”；Rust 版 README 写“仅供学习使用”，但 `Cargo.toml` 写 `MIT OR Apache-2.0`，且没有 LICENSE 文件。在授权口径统一前，不应把任一仓库源码复制到本仓库再分发。

## 5. 推荐架构

```mermaid
flowchart LR
  A[qq-farm-evolution 业务事实源<br/>功能/协议/配置/图标] -->|定期提取增量| B[移植清单与契约测试]
  B --> C[qq-farm-app 门面]
  C --> D[qq-farm-core + TSDK wasm]
  D --> E[Tauri v2 桌面壳<br/>Windows / macOS / Linux]
  F[qq-farm-rust 客户端底座<br/>打包/更新/托盘/互斥] --> E
  G[evolution Vue 面板] -->|兼容层：loopback HTTP/WebSocket| H[API Bridge]
  H --> C
  E -->|WebView 加载| G
  E --> I[本地数据目录<br/>FARM_DATA_DIR]
```

### 三条路线的取舍

| 判据 | A. Tauri + Node sidecar | B. Rust 引擎 + 兼容桥 | C. 全原生 GPUI |
| --- | --- | --- | --- |
| 首次可用时间 | 最短 | 中等 | 最长 |
| 功能对齐度 | 跟随 Web 版，几乎 100% | 取决于移植进度 | 取决于移植 + UI 重写 |
| 安装包体积 | 大（含 Node） | 中 | 小 |
| 多机器运行 | 支持 | 支持 | 支持 |
| 长期维护 | 两条业务实现并存，易漂移 | 单一业务实现，最稳 | 单一实现，但 UI 成本高 |
| 风险 | 仍是套壳，启动顺序/端口冲突 | 需要实现 API 兼容层 | 页面最多，工作量最大 |

**推荐组合**：短期用 A 拿到“能跑的客户端”，中期把 A 中的 Node 后端替换为 B 的 Rust 引擎 + 兼容桥，长期视需要演进到 C。这样用户尽快拿到可用性，同时不放弃单一业务实现的长期目标。

## 6. “随时可以不同地方运行”的准确含义

这里有两种需求，方案不同：

- **多台电脑各跑各的**：桌面客户端是正解。每台机器独立数据目录，不依赖常开服务器。Rust 版已具备托盘/更新/互斥；Web 版需要额外打包。
- **一个实例，到处用浏览器访问**：Web 版本身就是服务形态，但公网暴露 `3007` + 抓包代理端口风险高，需要 TLS、反向代理、IP 白名单、强密码；不建议作为默认方案。
- **配置跟着人走**：建议做显式开启的“脱敏配置导出/导入”，而不是默认云同步登录凭据。若必须云同步，先做端到端加密，密钥只存本地。

本项目默认按第一种理解推进。

## 7. 结论

- Web 版是**功能基准**，不能只当“参考 README”；它的 changelog 和 `core/src` 是移植规格。
- Rust 版是**客户端底座**，优势在交付与运行时，不在最新业务。
- 正确做法是“基准 → 差距 → 移植 → 契约测试 → 打包”，而不是文件覆盖。
- 在许可证澄清前，只引用上游、不复制上游源码；分发二进制前需自行确认授权。
