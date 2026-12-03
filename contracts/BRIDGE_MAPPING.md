# 方案 B 兼容桥映射

> 由 `scripts/generate-bridge-mapping.py` 基于 `api-surface.json` 生成。

- 总端点：183
- 已有门面可直接覆盖（covered）：80
- 需薄适配（adapter）：31
- 业务增量缺失（missing）：27
- Web 专有/不兼容（web_only）：45

## 分类原则

- **covered**：Rust `qq-farm-app` 已有对应门面，兼容桥主要做参数/响应投影。
- **adapter**：底层能力存在，但缺少 Web 同形门面或认证/结构适配。
- **missing**：对齐 Web 版所需业务增量尚未移植，需按 FEATURE_GAP 补。
- **web_only**：Web 用户体系、抓包、诊断、代理等桌面端不需要，可用本地占位响应。

## 实施顺序

1. 先做 covered + adapter 的覆盖面，让 Web 面板能启动并读取真实账号状态。
2. 再做 Socket.IO 事件桥，复用 `AppEvent::to_realtime()` 的 `status:update` / `log:new` / `account-log:new`。
3. missing 按 `FEATURE_GAP.md` 的优先级移植，每完成一个端点组就更新规则并重新生成。
4. web_only 只返回安全占位，不接入游戏网关。

## 明细

| 状态 | 方法 | 路径 | Rust 目标 | 说明 |
| --- | --- | --- | --- | --- |
| web_only | GET | `*` | `—` | 未匹配规则，默认视为 Web 专有 |
| web_only | GET | `/` | `—` | 未匹配规则，默认视为 Web 专有 |
| adapter | GET | `/api/account-logs` | `core runtime AccountLog` | 账号日志需投影为 Web 结构 |
| covered | POST | `/api/account/remark` | `qq-farm-app::accounts::remark_account` | 账号备注 |
| covered | GET | `/api/accounts` | `qq-farm-app::accounts` | 账号 CRUD 与运行状态 |
| covered | POST | `/api/accounts` | `qq-farm-app::accounts` | 账号 CRUD 与运行状态 |
| covered | DELETE | `/api/accounts/:id` | `qq-farm-app::accounts` | 账号 CRUD 与运行状态 |
| covered | POST | `/api/accounts/:id/hold-offline` | `qq-farm-app::accounts` | 账号 CRUD 与运行状态 |
| covered | POST | `/api/accounts/:id/relogin` | `qq-farm-app::accounts` | 账号 CRUD 与运行状态 |
| covered | POST | `/api/accounts/:id/restart` | `qq-farm-app::accounts` | 账号 CRUD 与运行状态 |
| covered | POST | `/api/accounts/:id/start` | `qq-farm-app::accounts` | 账号 CRUD 与运行状态 |
| covered | POST | `/api/accounts/:id/stop` | `qq-farm-app::accounts` | 账号 CRUD 与运行状态 |
| covered | POST | `/api/accounts/refresh-wx-codes` | `qq-farm-app::accounts` | 账号 CRUD 与运行状态 |
| missing | GET | `/api/activity/:param` | `—` | 其他活动未见 Rust 门面 |
| missing | GET | `/api/activity/bear` | `—` | 熊活动未见 Rust 门面 |
| missing | GET | `/api/activity/emails` | `—` | 邮件未见 Rust 门面 |
| missing | GET | `/api/activity/game-update-catalog` | `—` | 活动更新入口未见 Rust 门面 |
| missing | GET | `/api/activity/game-update-evidence` | `—` | 活动更新入口未见 Rust 门面 |
| missing | GET | `/api/activity/muge` | `—` | 牧歌活动未见 Rust 门面 |
| missing | POST | `/api/activity/muge/operate` | `—` | 牧歌活动未见 Rust 门面 |
| missing | GET | `/api/activity/official-announcements` | `—` | 官方公告未见 Rust 门面 |
| missing | POST | `/api/activity/pet-diary/operate` | `—` | 宠物日记未见 Rust 门面 |
| missing | POST | `/api/activity/season-wish/operate` | `—` | 节令祈愿未见 Rust 门面 |
| missing | GET | `/api/activity/sweet-potato` | `—` | 以薯换福业务增量缺失 |
| missing | GET | `/api/activity/sweet-potato/trade/:action` | `—` | 以薯换福业务增量缺失 |
| missing | POST | `/api/activity/sweet-potato/trade/:action` | `—` | 以薯换福业务增量缺失 |
| missing | POST | `/api/activity/update/scan` | `—` | 其他活动未见 Rust 门面 |
| missing | GET | `/api/activity/update/status` | `—` | 其他活动未见 Rust 门面 |
| web_only | POST | `/api/admin/announcement` | `—` | Web 管理员体系 |
| web_only | GET | `/api/admin/capture-config` | `—` | Web 管理员体系 |
| web_only | POST | `/api/admin/capture-config` | `—` | Web 管理员体系 |
| web_only | POST | `/api/admin/capture-config/test` | `—` | Web 管理员体系 |
| web_only | GET | `/api/admin/login-links` | `—` | Web 管理员体系 |
| web_only | POST | `/api/admin/login-links` | `—` | Web 管理员体系 |
| web_only | POST | `/api/admin/login-links/reset` | `—` | Web 管理员体系 |
| web_only | POST | `/api/admin/login-logo` | `—` | Web 管理员体系 |
| web_only | DELETE | `/api/admin/login-logs` | `—` | Web 管理员体系 |
| web_only | GET | `/api/admin/login-logs` | `—` | Web 管理员体系 |
| web_only | GET | `/api/admin/system-config` | `—` | Web 管理员体系 |
| web_only | POST | `/api/admin/system-config` | `—` | Web 管理员体系 |
| web_only | POST | `/api/admin/system-config/reset` | `—` | Web 管理员体系 |
| web_only | GET | `/api/admin/wx-config` | `—` | Web 管理员体系 |
| web_only | POST | `/api/admin/wx-config` | `—` | Web 管理员体系 |
| covered | GET | `/api/analytics` | `qq-farm-app::farm::analytics` | 收益分析 |
| web_only | GET | `/api/announcement` | `—` | 公告体系 |
| web_only | POST | `/api/announcement/read` | `—` | 公告体系 |
| adapter | GET | `/api/anti-resale-config` | `core store anti_resale` | 反倒卖配置需确认 |
| web_only | GET | `/api/auth/status` | `—` | 外部认证网关 |
| adapter | GET | `/api/auth/validate` | `bridge auth shim` | 本地 token 校验 |
| covered | POST | `/api/automation` | `qq-farm-app::farm::set_automation` | 自动化开关 |
| covered | GET | `/api/bag` | `qq-farm-app::farm::bag/bag_use/bag_sell` | 仓库 |
| covered | GET | `/api/bag/seeds` | `qq-farm-app::farm::bag/bag_use/bag_sell` | 仓库 |
| covered | POST | `/api/bag/sell` | `qq-farm-app::farm::bag/bag_use/bag_sell` | 仓库 |
| covered | POST | `/api/bag/use` | `qq-farm-app::farm::bag/bag_use/bag_sell` | 仓库 |
| web_only | POST | `/api/breaker/clear` | `—` | 未匹配规则，默认视为 Web 专有 |
| web_only | GET | `/api/capture/config` | `—` | 抓包服务，客户端不需要 |
| web_only | POST | `/api/capture/sessions` | `—` | 抓包服务，客户端不需要 |
| web_only | DELETE | `/api/capture/sessions/:flowId` | `—` | 抓包服务，客户端不需要 |
| web_only | GET | `/api/capture/sessions/:flowId` | `—` | 抓包服务，客户端不需要 |
| web_only | POST | `/api/capture/sessions/:flowId/complete` | `—` | 抓包服务，客户端不需要 |
| adapter | GET | `/api/career` | `core services::career` | 生涯统计需补门面 |
| covered | GET | `/api/changelog` | `bridge static` | 更新日志 |
| adapter | GET | `/api/daily-events` | `qq-farm-app::farm::engine_global_logs` | 事件日志需按 Web 结构投影 |
| adapter | GET | `/api/daily-events/download` | `qq-farm-app::farm::engine_global_logs` | 事件日志需按 Web 结构投影 |
| adapter | GET | `/api/daily-events/steal-download` | `qq-farm-app::farm::engine_global_logs` | 事件日志需按 Web 结构投影 |
| covered | GET | `/api/daily-gifts` | `qq-farm-app::farm::daily_gift_overview` | 每日礼包 |
| covered | GET | `/api/debug/item-config` | `qq-farm-app::config::list_items` | 物品配置调试 |
| web_only | POST | `/api/diagnostics/feedback` | `—` | 诊断反馈 |
| covered | POST | `/api/dog/feed` | `qq-farm-app::pets` | 宠物技能/喂食 |
| covered | GET | `/api/dog/skill-gifts` | `qq-farm-app::pets` | 宠物技能/喂食 |
| covered | POST | `/api/dog/skill-gifts/claim` | `qq-farm-app::pets` | 宠物技能/喂食 |
| covered | POST | `/api/farm/operate` | `qq-farm-app::farm::operate` | 务农操作 |
| covered | POST | `/api/fertilizer/buy` | `qq-farm-app::farm::fertilizer_*` | 肥料购买 |
| covered | POST | `/api/fertilizer/check-and-buy` | `qq-farm-app::farm::fertilizer_*` | 肥料购买 |
| adapter | GET | `/api/friend-auto-bad` | `core friend_task_flag` | 自动放虫需补门面 |
| adapter | POST | `/api/friend-auto-bad/toggle` | `core friend_task_flag` | 自动放虫需补门面 |
| covered | GET | `/api/friend-blacklist` | `qq-farm-app::friend::toggle_friend_blacklist` | 好友黑名单 |
| covered | POST | `/api/friend-blacklist/toggle` | `qq-farm-app::friend::toggle_friend_blacklist` | 好友黑名单 |
| adapter | GET | `/api/friend-known-gids` | `core models::friend` | 已知 GID 需补门面 |
| adapter | POST | `/api/friend-known-gids` | `core models::friend` | 已知 GID 需补门面 |
| adapter | POST | `/api/friend-known-gids/batch-add` | `core models::friend` | 已知 GID 需补门面 |
| adapter | POST | `/api/friend-known-gids/batch-remove` | `core models::friend` | 已知 GID 需补门面 |
| adapter | POST | `/api/friend-known-gids/remove` | `core models::friend` | 已知 GID 需补门面 |
| adapter | GET | `/api/friend-watchlist` | `core friend_task_flag` | 关注列表需补门面 |
| adapter | POST | `/api/friend-watchlist/remove` | `core friend_task_flag` | 关注列表需补门面 |
| adapter | POST | `/api/friend-watchlist/resume` | `core friend_task_flag` | 关注列表需补门面 |
| adapter | POST | `/api/friend-watchlist/toggle` | `core friend_task_flag` | 关注列表需补门面 |
| covered | POST | `/api/friend/:gid/delete` | `qq-farm-app::friend::friend_*` | 好友操作 |
| covered | GET | `/api/friend/:gid/dog` | `qq-farm-app::friend::friend_*` | 好友操作 |
| covered | GET | `/api/friend/:gid/lands` | `qq-farm-app::friend::friend_*` | 好友操作 |
| covered | POST | `/api/friend/:gid/op` | `qq-farm-app::friend::friend_*` | 好友操作 |
| covered | GET | `/api/friends` | `qq-farm-app::friend::list_friends` | 好友列表 |
| covered | POST | `/api/friends/clear-cache` | `qq-farm-app::friend::list_friends` | 好友列表 |
| covered | POST | `/api/friends/fetch-dog-info` | `qq-farm-app::friend::list_friends` | 好友列表 |
| covered | GET | `/api/friends/summary-drift-probe` | `qq-farm-app::friend::list_friends` | 好友列表 |
| covered | GET | `/api/game-version` | `bridge static` | 版本信息 |
| covered | GET | `/api/health` | `bridge health` | 健康检查 |
| covered | GET | `/api/illustrated` | `qq-farm-app::friend::illustrated_*` | 图鉴 |
| covered | POST | `/api/illustrated/buy` | `qq-farm-app::friend::illustrated_*` | 图鉴 |
| covered | POST | `/api/illustrated/buy-all` | `qq-farm-app::friend::illustrated_*` | 图鉴 |
| covered | GET | `/api/interact-records` | `qq-farm-app::friend::interact_records` | 互动记录 |
| adapter | POST | `/api/land/fertilize` | `qq-farm-app::farm::operate` | 单地块操作需补 op 映射 |
| adapter | POST | `/api/land/remove` | `qq-farm-app::farm::operate` | 单地块操作需补 op 映射 |
| adapter | POST | `/api/land/remove-all` | `qq-farm-app::farm::operate` | 单地块操作需补 op 映射 |
| covered | GET | `/api/lands` | `qq-farm-app::farm::lands` | 本人地块 |
| adapter | POST | `/api/login` | `bridge auth shim` | 本地凭据登录 |
| web_only | POST | `/api/logout` | `—` | 未匹配规则，默认视为 Web 专有 |
| covered | DELETE | `/api/logs` | `qq-farm-app::farm::engine_global_logs` | 全局日志 |
| covered | GET | `/api/logs` | `qq-farm-app::farm::engine_global_logs` | 全局日志 |
| covered | GET | `/api/ping` | `bridge health` | 健康检查 |
| covered | DELETE | `/api/plant-blacklist` | `qq-farm-app::farm::plant_blacklist*` | 种植黑名单 |
| covered | GET | `/api/plant-blacklist` | `qq-farm-app::farm::plant_blacklist*` | 种植黑名单 |
| covered | POST | `/api/plant-blacklist` | `qq-farm-app::farm::plant_blacklist*` | 种植黑名单 |
| covered | DELETE | `/api/plant-blacklist/:seedId` | `qq-farm-app::farm::plant_blacklist*` | 种植黑名单 |
| covered | POST | `/api/plant-blacklist/batch` | `qq-farm-app::farm::plant_blacklist*` | 种植黑名单 |
| web_only | POST | `/api/proxy` | `—` | 代理转发 |
| web_only | GET | `/api/public/capture-certificate/:flowId/:token` | `—` | 抓包证书 |
| web_only | GET | `/api/public/login-links` | `—` | Web 登录链接 |
| adapter | POST | `/api/qq-login/:param` | `qq-farm-app::qq_bot_bind` | QQ 绑定登录需确认协议 |
| adapter | GET | `/api/qq-login/config` | `qq-farm-app::qq_bot_bind` | QQ 绑定登录需确认协议 |
| covered | POST | `/api/qr/check` | `qq-farm-app::wx_login` | 扫码登录 |
| covered | POST | `/api/qr/create` | `qq-farm-app::wx_login` | 扫码登录 |
| missing | POST | `/api/ranch/acknowledge` | `—` | 好友牧场整套业务增量缺失 |
| missing | GET | `/api/ranch/automation` | `—` | 好友牧场整套业务增量缺失 |
| missing | POST | `/api/ranch/automation` | `—` | 好友牧场整套业务增量缺失 |
| missing | POST | `/api/ranch/cancel` | `—` | 好友牧场整套业务增量缺失 |
| missing | GET | `/api/ranch/clean-operation` | `—` | 好友牧场整套业务增量缺失 |
| missing | GET | `/api/ranch/friend` | `—` | 好友牧场整套业务增量缺失 |
| missing | POST | `/api/ranch/friend-panel/open` | `—` | 好友牧场整套业务增量缺失 |
| missing | POST | `/api/ranch/operate` | `—` | 好友牧场整套业务增量缺失 |
| missing | POST | `/api/ranch/prepare` | `—` | 好友牧场整套业务增量缺失 |
| missing | POST | `/api/ranch/reconcile-feed` | `—` | 好友牧场整套业务增量缺失 |
| missing | GET | `/api/ranch/state` | `—` | 好友牧场整套业务增量缺失 |
| adapter | GET | `/api/scheduler` | `core runtime scheduler` | 调度信息需补门面 |
| covered | GET | `/api/seeds` | `qq-farm-app::farm::seeds_catalog` | 种子目录 |
| covered | GET | `/api/settings` | `qq-farm-app::settings` | 设置面板 |
| covered | POST | `/api/settings/auto-code-refresh` | `qq-farm-app::settings` | 设置面板 |
| covered | POST | `/api/settings/auto-code-refresh/run` | `qq-farm-app::settings` | 设置面板 |
| covered | GET | `/api/settings/default` | `qq-farm-app::settings` | 设置面板 |
| covered | GET | `/api/settings/default-plan` | `qq-farm-app::settings` | 设置面板 |
| covered | PUT | `/api/settings/default-plan` | `qq-farm-app::settings` | 设置面板 |
| covered | POST | `/api/settings/default-plan/apply` | `qq-farm-app::settings` | 设置面板 |
| covered | POST | `/api/settings/default-plan/import` | `qq-farm-app::settings` | 设置面板 |
| covered | POST | `/api/settings/default-plan/reset` | `qq-farm-app::settings` | 设置面板 |
| covered | POST | `/api/settings/offline-reminder` | `qq-farm-app::settings` | 设置面板 |
| covered | POST | `/api/settings/offline-reminder/test` | `qq-farm-app::settings` | 设置面板 |
| covered | POST | `/api/settings/save` | `qq-farm-app::settings` | 设置面板 |
| covered | POST | `/api/settings/theme` | `qq-farm-app::settings` | 设置面板 |
| adapter | POST | `/api/shop/buy` | `qq-farm-app::commerce::purchase_mall` | 通用购买入口需分流 |
| missing | GET | `/api/shop/decoration` | `—` | 装扮商城未见 Rust 门面 |
| covered | GET | `/api/shop/mall` | `qq-farm-app::commerce::mall_catalog/purchase_mall` | 普通商城 |
| covered | POST | `/api/shop/mall/buy` | `qq-farm-app::commerce::mall_catalog/purchase_mall` | 普通商城 |
| covered | GET | `/api/shop/mall/monthcard` | `qq-farm-app::commerce::mall_catalog/purchase_mall` | 普通商城 |
| covered | GET | `/api/shop/mall/recharge` | `qq-farm-app::commerce::mall_catalog/purchase_mall` | 普通商城 |
| covered | GET | `/api/shop/mystery` | `qq-farm-app::commerce::mystery_shop/purchase_mystery` | 神秘商店 |
| covered | POST | `/api/shop/mystery/abandon` | `qq-farm-app::commerce::mystery_shop/purchase_mystery` | 神秘商店 |
| covered | POST | `/api/shop/mystery/buy` | `qq-farm-app::commerce::mystery_shop/purchase_mystery` | 神秘商店 |
| covered | GET | `/api/shop/pet` | `qq-farm-app::pets` | 宠物商店 |
| covered | GET | `/api/shop/seed` | `qq-farm-app::friend::seed_purchase` | 种子商店 |
| covered | GET | `/api/status` | `qq-farm-app::farm::panel_status_with_progress` | 运行状态 |
| web_only | GET | `/api/super-admin-announcement` | `—` | 超级管理员体系 |
| web_only | POST | `/api/super-admin-announcement/verify` | `—` | 超级管理员体系 |
| web_only | POST | `/api/super-admin/announcement` | `—` | 未匹配规则，默认视为 Web 专有 |
| web_only | GET | `/api/super-admin/anti-resale-config` | `—` | 未匹配规则，默认视为 Web 专有 |
| web_only | POST | `/api/super-admin/anti-resale-config` | `—` | 未匹配规则，默认视为 Web 专有 |
| web_only | POST | `/api/super-admin/check-account-limit` | `—` | 未匹配规则，默认视为 Web 专有 |
| web_only | POST | `/api/super-admin/clear-data` | `—` | 未匹配规则，默认视为 Web 专有 |
| web_only | GET | `/api/user-count` | `—` | Web 用户体系，Rust 为 LocalOwner |
| adapter | POST | `/api/user/change-password` | `bridge auth shim` | 本地凭据修改 |
| web_only | GET | `/api/user/device-protocol` | `—` | Web 用户配置 |
| web_only | POST | `/api/user/device-protocol` | `—` | Web 用户配置 |
| adapter | GET | `/api/user/me` | `qq-farm-app::auth::local_owner_session` | 本地 owner 会话 |
| adapter | GET | `/api/user/wx-login-reminder/config` | `qq-farm-app::settings::offline_reminder*` | 提醒设置字段需对齐 |
| adapter | POST | `/api/user/wx-login-reminder/config` | `qq-farm-app::settings::offline_reminder*` | 提醒设置字段需对齐 |
| adapter | POST | `/api/user/wx-login-reminder/test` | `qq-farm-app::settings::offline_reminder*` | 提醒设置字段需对齐 |
| web_only | GET | `/api/user/wxlogin-config` | `—` | Web 用户配置 |
| web_only | POST | `/api/user/wxlogin-config` | `—` | Web 用户配置 |
| covered | POST | `/api/wx-login-help/retry-login` | `qq-farm-app::wx_login` | 微信登录帮助 |
| covered | POST | `/api/wx-login-help/send-qr` | `qq-farm-app::wx_login` | 微信登录帮助 |
| covered | GET | `/api/wx-login-help/status` | `qq-farm-app::wx_login` | 微信登录帮助 |
| covered | GET | `/api/wx-login-qr-image/:token` | `qq-farm-app::wx_login::qr_jpeg` | 二维码图片 |
| web_only | POST | `:param/check` | `—` | 未匹配规则，默认视为 Web 专有 |
| web_only | POST | `:param/install` | `—` | 未匹配规则，默认视为 Web 专有 |
