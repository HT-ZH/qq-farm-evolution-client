# QQ 农场跨平台客户端整合计划

> 业务基准：[Xb-Fishing/qq-farm-evolution](https://github.com/Xb-Fishing/qq-farm-evolution)（v2.3.48）  
> 客户端底座：[it00021hot/qq-farm-rust](https://github.com/it00021hot/qq-farm-rust)（v0.3.13）  
> 快照时间：2026-12-03

## 一句话结论

**不是把两个仓库“覆盖合并”，而是分层整合：**

- `qq-farm-evolution` 负责**业务事实源**：功能最全、更新最快，但要装 Node/pnpm、跑服务、开浏览器；
- `qq-farm-rust` 负责**交付形态**：已经有 Tauri v2 / GPUI 桌面壳、Windows/macOS 打包和自动更新，但业务对齐停在 2026-10-25 左右；
- 本项目的目标是把“最新业务行为”搬到“可安装、可离线、多机器运行的客户端”里，同时不直接搬走上游源码。

## 两个上游项目画像

| 维度 | qq-farm-evolution | qq-farm-rust |
| --- | --- | --- |
| 定位 | 多账号 QQ 农场自动化 + Web 控制面板（RSI 实验项目） | 同一业务的 Rust 重写，专注桌面客户端 |
| 技术栈 | Node.js 20.19+ / pnpm 10 / Vue 3 / Vite / Docker Compose | Rust 1.98 / Tauri v2 / GPUI Kit / SoybeanAdmin / Wasmtime |
| 交付形态 | 本地服务 `localhost:3007`；源码部署或 Docker | Windows NSIS、macOS DMG、Linux 可构建；托盘 + 自动更新 |
| 数据目录 | `core/data/`（Docker 挂载上级 `data/`） | `FARM_DATA_DIR`；安装包用 OS 应用数据目录 `QQFarmRust` |
| 活跃度 | 112 stars / 34 forks；最后提交 2026-12-02 | 6 stars / 0 forks；`main` 最后提交 2026-10-26 |
| 许可证 | GitHub 元数据 `license: null`，README 声明仅供学习研究 | GitHub `license: null`；README 写“仅供学习使用”，但 `Cargo.toml` 写 `MIT OR Apache-2.0`——**口径冲突** |

## 为什么不能直接“覆盖”

1. **形态不同**：Web 版是 Node 后端 + Vue 面板；Rust 版是 IPC 门面 + 桌面壳，且已删除 HTTP/Socket 服务 crate。
2. **版本差约 5 周**：Web 版从 v2.3.13 一路到 v2.3.48，新增好友牧场、以薯换福等整块功能；Rust 版 SYNC 矩阵对齐到 2026-10-25。
3. **契约不同**：Web 版走 HTTP + Socket.IO；Rust 版走 Tauri IPC。前端组件也不能直接互换。
4. **协议资源不同**：两边各自维护 TSDK wasm、版本号、game_config，混用会掉线。
5. **法律风险**：两个仓库都没有清晰的再分发授权，复制源码进公开仓库不合适。

## 三条可选路线

| 路线 | 做法 | 优点 | 缺点 | 适合 |
| --- | --- | --- | --- | --- |
| A. Tauri + Node sidecar（最快） | 桌面壳内嵌 Node 运行 evolution 的 `core`，Vue 面板指向本地 `127.0.0.1` | 功能 100% 跟随基准，几乎不用移植业务 | 安装包大、带 Node 运行时、仍是“套壳网页” | 想立刻在多台机器上用 |
| B. Rust 引擎 + 兼容桥（推荐） | 保留 Rust `core`/`app`，加一层 loopback HTTP/WebSocket 适配，复用 evolution 的 Vue 面板 | 原生体积、单进程、可继续跟随 Rust 生态 | 需要移植 5 周业务增量 + 实现 API 兼容层 | 长期维护的客户端 |
| C. 全原生 GPUI 客户端 | 在 Rust GPUI 壳里补齐所有页面 | 最轻、最稳、无 WebView 依赖 | UI 工作量最大，功能补齐周期最长 | 追求极致原生体验 |

**建议：先用 A 做可验证的 MVP，同时按 B 的结构逐步替换；C 作为长期可选。**

## 当前进度

- [x] P0 分析与版本锚点（本仓库）
- [ ] P1 客户端骨架与 API 契约梳理
- [ ] P2 业务增量移植（登录稳定性 → 通信预算 → 好友牧场 → 以薯换福 → 售卖细分）
- [ ] P3 配置/数据可携带与脱敏导出
- [ ] P4 多平台发版与自动更新

详见 [docs/PORTING_PLAN.md](docs/PORTING_PLAN.md) 与 [docs/FEATURE_GAP.md](docs/FEATURE_GAP.md)。

## 快速开始

```bash
git clone https://github.com/HT-ZH/qq-farm-evolution-client.git
cd qq-farm-evolution-client

# 检查两个上游是否已前进（有漂移时退出码 10）
bash scripts/sync-check.sh
```

上游版本锚点记录在 [`config/upstreams.json`](config/upstreams.json)。本仓库已配置每周自动巡检，上游更新会自动开 Issue 提醒。

## 风险与边界

- **许可证**：上游没有明确开源授权。本仓库只放原创分析、脚本和配置，**不复制上游源码**。若要fork或打包分发，请先取得作者授权，或仅作为个人学习使用。
- **游戏条款**：自动化操作可能违反游戏服务条款，账号限制、数据损失等风险由使用者自行承担。
- **凭据安全**：登录 Code、Cookie、Wasm 配置、面板密码都属于敏感数据。默认只落本地应用数据目录；任何云同步都必须显式开启并加密，不要提交到 Git。
- **实机验证**：Rust 版上游仍有 L1–L8 真机清单待勾选，新增功能必须在自己的账号上逐项验证。

## 目录结构

```
.
├── README.md                  # 本文件
├── NOTICE.md                  # 来源与许可证声明
├── config/upstreams.json      # 上游版本锚点
├── scripts/sync-check.sh      # 上游漂移检查
├── .github/workflows/         # 每周巡检
└── docs/
    ├── ANALYSIS.md            # 深度分析：定位差距、为什么不能直接覆盖
    ├── FEATURE_GAP.md         # 2026-10-26 之后的业务增量清单
    └── PORTING_PLAN.md        # 分阶段落地计划与验收标准
```
