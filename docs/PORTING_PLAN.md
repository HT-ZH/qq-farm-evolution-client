# 分阶段落地计划

## 总原则

- **单一事实源**：业务行为以 `qq-farm-evolution` 当前 `main` 为准；Rust 只作为实现载体。
- **不复制源码**：上游用 Git submodule 或构建期拉取引用；本仓库只保留原创适配层、契约、配置与文档。
- **先契约后实现**：每个增量先写行为契约（输入/输出/日志/边界），再改代码。
- **每个阶段都能产出可运行物**：不攒大爆炸合并。

## P0｜分析与锚点（已完成）

交付物：

- 本仓库 README / ANALYSIS / FEATURE_GAP / PORTING_PLAN；
- `config/upstreams.json` 锁定两个上游 commit；
- `scripts/sync-check.sh` + 每周巡检 workflow。

完成标准：任何人在新机器上 clone 后，能一眼看懂“基准是谁、底座是谁、差多少、下一步做什么”。

## P1｜客户端骨架 + API 契约（Windows 已完成，其余进行中）

目标：拿到一个能在 Windows/macOS/Linux 上启动的最小桌面壳，并确定 Web 面板如何接进来。

任务：

1. [x] 建立 `vendor/` 作为上游引用目录，用 submodule 指向：
   - `vendor/evolution` → `Xb-Fishing/qq-farm-evolution@6ed8b1d`
   - `vendor/rust` → `it00021hot/qq-farm-rust@f41d70a`（待添加，路线 B 再引入）
2. [x] 路线 A 验证：Tauri 壳 + Node sidecar 启动 evolution `core`，管理面板只监听 `127.0.0.1` 的随机空闲端口；已验证 `/api/health` 返回 200、面板首页可访问、退出时回收子进程、数据落在 OS 应用数据目录。
3. [x] 路线 B 契约：从 `vendor/evolution/core/src` 提取 HTTP 路由与 Socket.IO 事件清单，形成 `contracts/api-surface.md`；`contracts/BRIDGE_MAPPING.md` 已把 183 个端点标注为 covered/adapter/missing/web_only。
4. [x] 路线 B 原型：`bridge/` 用 axum + socketioxide 暴露 loopback 面板服务，复用 `AppContext` 与 `AppEvent::to_realtime()`；已验证健康、登录、面板、Socket.IO 握手与账号/日志读取。
5. [x] macOS / Linux 打包：`.github/workflows/build-desktop.yml` 用 matrix 在对应 runner 上构建 DMG（macOS arm64）与 deb + AppImage（Linux x64）；2026-12-04 首次触发三平台全部成功。Tauri 不支持跨 OS 产出安装包，因此本机只回归 Windows，另两个平台由 CI 产出。资源脚本按平台下载 Node 发行包，macOS 图标为 `icon.icns`。
6. [x] 数据目录约定：统一用 `FARM_DATA_DIR`；首启自动生成 `farm_admin` 随机强密码并写入应用数据目录，导出/导入脱敏留到 P3。

已产出：`desktop/src-tauri/target/release/bundle/nsis/QQ Farm Evolution Client_0.1.0_x64-setup.exe`（67.5 MiB，未提交到 Git）。

完成标准：

- [x] Windows 产出一个可安装/可运行的 MVP；
- [ ] 三平台各产出一个可安装/可运行的 MVP；
- [x] `contracts/api-surface.md` 覆盖面板实际调用的端点与事件；
- [x] 不修改上游工作树即可启动（构建期在临时目录 patch 监听地址）。

## P2｜业务增量移植

按 [FEATURE_GAP.md](FEATURE_GAP.md) 的优先级顺序推进，每批一个可回滚提交。

### 批次 1：登录与连接稳定性（P0）

- 微信扫码后本次码直接提交启动；
- QQ↔微信切换取消旧任务，迟到结果隔离；
- 连接切换后旧请求/回包不影响新连接；
- 请求准备超时不占用协议序号。

验收：断网、切平台、扫码重授权、重启四类场景各跑一轮，日志无状态污染。

### 批次 2：通信预算（P0）

- 账号总请求 / 好友请求 / 单接口三级预算；
- 每 100 好友增量预算；
- 解除本地限速需显式确认风险。

验收：500 好友账号跑满一轮好友任务，无治理拒绝、无心跳超时。

### 批次 3：售卖与资产安全（P1）

- 普通/黄金果实分开售卖；
- 锁定堆栈跳过；
- 结果待核对时结束本次发送，不重复下单。

验收：用锁定物品与部分失败回包做契约测试，确认不会重复提交。

### 批次 4：好友牧场（P2）

- 动物/幼崽、补草、生产、收获、任务；
- 智能补栏 / 智能供草 / 自动核账；
- 好友牧场巡查、清理回执核对、产物出售；
- 成长手册与牧歌初启。

验收：完整一轮牧场自动化 + 好友巡查，今日事件与实际变动一致。

### 批次 5：以薯换福（P2）

- 活动识别、铺价、种植收获、分红；
- 好友比价；
- 自动托管与每日预算。

验收：活动窗口内领取/兑换/售卖全流程，预算上限生效。

### 批次 6：资源一致性（P3）

- 客户端版本、TSDK wasm、game_config、图标按 Web 版对齐；
- 已删除活动不回填。

## P3｜数据可携带

- `FARM_DATA_DIR` 明确化，安装包升级不丢数据；
- 脱敏配置导出/导入（排除 Code/Cookie/密码，或显式加密）；
- 可选云同步默认关闭；如开启，端到端加密，密钥只存本地；
- 数据目录互斥锁保留，避免多开互踢。

完成标准：换机器后导入配置，账号列表与自动化设置可恢复，敏感凭据需重新授权。

## P4｜发版与更新

- GitHub Actions 矩阵：Windows NSIS、macOS Apple Silicon / Intel DMG、Linux AppImage/deb；
- `latest.json` + 签名，沿用 Rust 版 updater 机制；
- 发布前跑 `cargo test --workspace`、前端 typecheck、契约测试；
- Release Notes 明确标注对齐的 Web 版 commit 与 Rust 版 commit。

## 真机回归清单（扩展上游 L1–L8）

| 编号 | 场景 |
| --- | --- |
| L1 | 微信 / QQ 扫码登录并启动 worker |
| L2 | 本田完整务农一轮，含多格种植与连续成熟合并补种 |
| L3 | 好友帮助 + 偷菜 + 捣乱日限，含静默时段与额度跳过 |
| L4 | 自动/手动出售，含普通/黄金果实、锁定堆栈、不可售跳过 |
| L5 | 当前活动领取（以薯换福/节令/奶茶残留配置） |
| L6 | 商城、神秘商店购买与设施升级 |
| L7 | 掉线后重登提醒 / 重新扫码 / 平台切换隔离 |
| L8 | 面板状态与日志实时更新（IPC 或 loopback HTTP） |
| L9 | 好友牧场完整一轮：购买放养、补草、生产收获、任务 |
| L10 | 好友牧场巡查：清理回执核对、偷取、出售 |
| L11 | 以薯换福：铺价、比价、分红、自动托管预算 |
| L12 | 换机器导入配置 + 多开互斥 + 升级不丢数据 |

## 当前阻塞项

1. **授权口径**：两个上游都缺少明确开源许可证；在澄清前仓库只提交分析与适配层，不提交上游源码或安装包。路线 A 的本地安装包会在运行时包含上游 evolution 代码，公开发布 Release 前必须先取得授权。
2. **账号实机验证**：Rust 上游 L1–L8 仍未勾选，本项目的增量必须在真实账号上验证，无法仅靠单测替代。
3. **路线选择**：A/B/C 的取舍需要确认“优先快速可用”还是“优先长期单一实现”。当前按 A→B 渐进推进。
