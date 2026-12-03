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
- [x] P1-Windows：路线 A 的 Tauri MVP——内嵌 Node 后端 + Vue 面板，已生成 NSIS 安装包
- [x] P1-契约：`contracts/api-surface.md` 提取 183 个 HTTP 端点与 16 个 Socket.IO 事件
- [x] P1-B 原型：`bridge/` 已能启动 Rust 引擎并通过 loopback 提供面板、登录、账号/状态/好友/日志接口
- [x] P1-全平台：Windows NSIS、macOS arm64/x64 DMG、Linux deb + AppImage 全部构建成功
- [x] P1-自动更新：Tauri updater 签名、latest.json 生成、受控 Release 流程就绪（CI 全绿，Release 默认关闭）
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

# 拉取业务基准（锁定在 6ed8b1d）
git submodule update --init --recursive

# 构建 Windows 安装包
cd desktop
npm install
npm run build
```

产物：`desktop/src-tauri/target/release/bundle/nsis/QQ Farm Evolution Client_0.1.0_x64-setup.exe`。

## 管理员登录

上游**没有默认管理员或默认密码**。桌面壳会在首次启动时自动生成：

- 用户名：`farm_admin`
- 密码：随机强密码（36 位，含大小写字母、数字和符号）
- 保存位置：`%APPDATA%\com.htzh.qqfarm.evolution.client\admin-credentials.txt`，首次启动界面左下角也会提示该路径
- 在面板里修改密码后，凭据文件不会自动同步，请以新密码为准

已用全新数据目录实测：`/api/health` 返回 200，`POST /api/login` 返回 `ok: true` 且角色为 `admin`。

构建脚本会：复制锁定的上游源码 → 将管理面板监听改为 `127.0.0.1` → 构建 Vue 面板并裁剪开发依赖 → 下载 Node 22.23.4 → 生成扁平化生产依赖 → 交给 Tauri 打包。应用启动时会随机选一个空闲回环端口，数据写在 OS 应用数据目录，退出时结束 Node 子进程。

### 全平台安装包

Tauri 无法在单一操作系统上交叉产出其它平台的安装包，因此 Windows 在本机构建，macOS / Linux 交给 GitHub Actions：

| 平台 | 产物 | 构建方式 |
| --- | --- | --- |
| Windows x64 | NSIS `.exe` | 本机 `npm run build`，或 CI artifact `windows-x64` |
| macOS arm64 | `.dmg` | CI artifact `macos-arm64` |
| macOS x64 | `.dmg` | CI artifact `macos-x64` |
| Linux x64 | `.deb` + `.AppImage` | CI artifact `linux-x64` |

CI 由 `.github/workflows/build-desktop.yml` 定义，推送 `v*` 标签或在 Actions 页手动触发即可。四个 job 分别运行于 Windows、macOS arm64、macOS x64、Ubuntu runner，产物在对应 workflow run 页面下载。资源脚本会按平台下载对应 Node 22.23.4 发行包（win-x64 / darwin-x64 / darwin-arm64 / linux-x64），图标含 `icon.ico`、`icon.icns` 与多尺寸 PNG。

## 自动更新

Tauri updater 已集成：启动时调用 `check_update` 检查 GitHub Releases 的 `latest.json`，`install_update` 下载并校验签名后安装。

- **签名密钥**：公钥写入 `tauri.conf.json`，私钥只存于 GitHub Secret `TAURI_SIGNING_PRIVATE_KEY`，不入 Git。本地保留在 `desktop/.signing/`（已忽略）。
- **manifest**：每次构建由 `scripts/generate-latest-json.py` 汇总四平台安装包与 `.sig`，生成 `latest.json` 作为 CI artifact。
- **受控发布**：`release` job 默认关闭。只有手动触发 workflow 并勾选 `publish_release` 才创建公开 Release。这是为了避免在上游授权未明确前公开发布含上游代码的二进制。

若要用自己的分发渠道，改 `tauri.conf.json` 的 `plugins.updater.endpoints`，并用同一密钥重新签名即可。

macOS 的更新包是 `.app.tar.gz`（带架构后缀），DMG 仅供首次安装；Linux 更新包是 AppImage，deb 仅供首次安装。这是 Tauri 的限制：只有 app/appimage/deb/nsis 等 target 会生成 updater 签名，DMG 不会。

2026-12-04 已用 CI run `47202248874` 验证：四个构建 job + manifest job 全部成功，`latest.json` 包含四平台有效签名，release job 按预期跳过。

前置条件：对应 OS 的 WebView2 / WebKitGTK；构建机需 Node 20+、Rust 1.77+。本机已用 Rust 1.100.1 / Node 22 实测 Windows 安装包约 67.5 MiB。

> 注意：安装包运行时包含上游 evolution 的代码。当前上游许可证不明确，**公开分发 Release 前需先取得授权**；个人本地使用请自行评估风险。

## 路线 B 原型

`bridge/` 是路线 B 的最小可运行验证：Rust 引擎 + loopback HTTP/Socket.IO 兼容桥，直接复用 evolution 的 Vue 面板。

```bash
export BRIDGE_WEB_DIR=/path/to/qq-farm-evolution/web/dist
export FARM_DATA_DIR=/path/to/bridge-data
export BRIDGE_PORT=39109
cd bridge && cargo run
```

已实测：面板首页、健康检查、Socket.IO 握手、本地登录、账号/日志读取均可用。端点覆盖统计见 [`contracts/BRIDGE_MAPPING.md`](contracts/BRIDGE_MAPPING.md)，运行细节见 [`bridge/README.md`](bridge/README.md)。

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
├── desktop/                   # 路线 A：Tauri + Node sidecar
│   ├── scripts/prepare-runtime.mjs
│   ├── src-tauri/src/main.rs
│   └── ui/                    # 启动期占位页，实际面板由后端提供
├── bridge/                    # 路线 B：Rust 引擎 + loopback 兼容桥原型
├── vendor/evolution           # 业务基准 submodule
├── vendor/rust                # Rust 底座 submodule
├── contracts/                 # API 契约与兼容桥映射
├── .github/workflows/         # 每周巡检
└── docs/
    ├── ANALYSIS.md            # 深度分析：定位差距、为什么不能直接覆盖
    ├── FEATURE_GAP.md         # 2026-10-26 之后的业务增量清单
    └── PORTING_PLAN.md        # 分阶段落地计划与验收标准
```
