#!/usr/bin/env python3
"""把 evolution 的 API 表面按路径前缀映射到 Rust app 门面能力。"""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONTRACTS = ROOT / "contracts"

# status: covered=已有直接门面；adapter=需写薄适配；missing=业务增量缺失；web_only=Web 基础设施不兼容
RULES: list[tuple[str, str, str, str]] = [
    ("/api/accounts", "covered", "qq-farm-app::accounts", "账号 CRUD 与运行状态"),
    ("/api/account/remark", "covered", "qq-farm-app::accounts::remark_account", "账号备注"),
    ("/api/status", "covered", "qq-farm-app::farm::panel_status_with_progress", "运行状态"),
    ("/api/lands", "covered", "qq-farm-app::farm::lands", "本人地块"),
    ("/api/bag", "covered", "qq-farm-app::farm::bag/bag_use/bag_sell", "仓库"),
    ("/api/daily-gifts", "covered", "qq-farm-app::farm::daily_gift_overview", "每日礼包"),
    ("/api/daily-events", "adapter", "qq-farm-app::farm::engine_global_logs", "事件日志需按 Web 结构投影"),
    ("/api/automation", "covered", "qq-farm-app::farm::set_automation", "自动化开关"),
    ("/api/fertilizer", "covered", "qq-farm-app::farm::fertilizer_*", "肥料购买"),
    ("/api/farm/operate", "covered", "qq-farm-app::farm::operate", "务农操作"),
    ("/api/land/", "adapter", "qq-farm-app::farm::operate", "单地块操作需补 op 映射"),
    ("/api/analytics", "covered", "qq-farm-app::farm::analytics", "收益分析"),
    ("/api/plant-blacklist", "covered", "qq-farm-app::farm::plant_blacklist*", "种植黑名单"),
    ("/api/logs", "covered", "qq-farm-app::farm::engine_global_logs", "全局日志"),
    ("/api/account-logs", "adapter", "core runtime AccountLog", "账号日志需投影为 Web 结构"),
    ("/api/settings", "covered", "qq-farm-app::settings", "设置面板"),
    ("/api/user/wx-login-reminder", "adapter", "qq-farm-app::settings::offline_reminder*", "提醒设置字段需对齐"),
    ("/api/wx-login-help", "covered", "qq-farm-app::wx_login", "微信登录帮助"),
    ("/api/qr/", "covered", "qq-farm-app::wx_login", "扫码登录"),
    ("/api/wx-login-qr-image/", "covered", "qq-farm-app::wx_login::qr_jpeg", "二维码图片"),
    ("/api/qq-login/", "adapter", "qq-farm-app::qq_bot_bind", "QQ 绑定登录需确认协议"),
    ("/api/friends", "covered", "qq-farm-app::friend::list_friends", "好友列表"),
    ("/api/friend/", "covered", "qq-farm-app::friend::friend_*", "好友操作"),
    ("/api/friend-blacklist", "covered", "qq-farm-app::friend::toggle_friend_blacklist", "好友黑名单"),
    ("/api/friend-watchlist", "adapter", "core friend_task_flag", "关注列表需补门面"),
    ("/api/friend-auto-bad", "adapter", "core friend_task_flag", "自动放虫需补门面"),
    ("/api/friend-known-gids", "adapter", "core models::friend", "已知 GID 需补门面"),
    ("/api/interact-records", "covered", "qq-farm-app::friend::interact_records", "互动记录"),
    ("/api/illustrated", "covered", "qq-farm-app::friend::illustrated_*", "图鉴"),
    ("/api/interact-items", "adapter", "qq-farm-app::friend::*_interaction_items*", "互动道具命名需对齐"),
    ("/api/shop/mall", "covered", "qq-farm-app::commerce::mall_catalog/purchase_mall", "普通商城"),
    ("/api/shop/mystery", "covered", "qq-farm-app::commerce::mystery_shop/purchase_mystery", "神秘商店"),
    ("/api/shop/seed", "covered", "qq-farm-app::friend::seed_purchase", "种子商店"),
    ("/api/shop/pet", "covered", "qq-farm-app::pets", "宠物商店"),
    ("/api/shop/decoration", "missing", "—", "装扮商城未见 Rust 门面"),
    ("/api/shop/buy", "adapter", "qq-farm-app::commerce::purchase_mall", "通用购买入口需分流"),
    ("/api/seeds", "covered", "qq-farm-app::farm::seeds_catalog", "种子目录"),
    ("/api/pets", "covered", "qq-farm-app::pets", "宠物"),
    ("/api/dog/", "covered", "qq-farm-app::pets", "宠物技能/喂食"),
    ("/api/career", "adapter", "core services::career", "生涯统计需补门面"),
    ("/api/activity/solar-calendar", "covered", "qq-farm-app::solar_calendar", "节令日历"),
    ("/api/activity/milk-tea", "covered", "qq-farm-app::milk_tea", "奶茶活动"),
    ("/api/activity/share-reward", "covered", "qq-farm-app::share_reward", "分享奖励"),
    ("/api/activity/pet-diary", "missing", "—", "宠物日记未见 Rust 门面"),
    ("/api/activity/sweet-potato", "missing", "—", "以薯换福业务增量缺失"),
    ("/api/activity/bear", "missing", "—", "熊活动未见 Rust 门面"),
    ("/api/activity/muge", "missing", "—", "牧歌活动未见 Rust 门面"),
    ("/api/activity/season-wish", "missing", "—", "节令祈愿未见 Rust 门面"),
    ("/api/activity/game-update", "missing", "—", "活动更新入口未见 Rust 门面"),
    ("/api/activity/official-announcements", "missing", "—", "官方公告未见 Rust 门面"),
    ("/api/activity/emails", "missing", "—", "邮件未见 Rust 门面"),
    ("/api/activity/", "missing", "—", "其他活动未见 Rust 门面"),
    ("/api/ranch/", "missing", "—", "好友牧场整套业务增量缺失"),
    ("/api/config/", "covered", "qq-farm-app::config", "游戏配置"),
    ("/api/game-config/", "covered", "qq-farm-app::config", "游戏配置"),
    ("/api/debug/item-config", "covered", "qq-farm-app::config::list_items", "物品配置调试"),
    ("/api/ping", "covered", "bridge health", "健康检查"),
    ("/api/health", "covered", "bridge health", "健康检查"),
    ("/api/game-version", "covered", "bridge static", "版本信息"),
    ("/api/changelog", "covered", "bridge static", "更新日志"),
    ("/api/scheduler", "adapter", "core runtime scheduler", "调度信息需补门面"),
    ("/api/user-count", "web_only", "—", "Web 用户体系，Rust 为 LocalOwner"),
    ("/api/auth/validate", "adapter", "bridge auth shim", "本地 token 校验"),
    ("/api/user/me", "adapter", "qq-farm-app::auth::local_owner_session", "本地 owner 会话"),
    ("/api/login", "adapter", "bridge auth shim", "本地凭据登录"),
    ("/api/user/change-password", "adapter", "bridge auth shim", "本地凭据修改"),
    ("/api/user/device-protocol", "web_only", "—", "Web 用户配置"),
    ("/api/user/wxlogin-config", "web_only", "—", "Web 用户配置"),
    ("/api/user/", "adapter", "bridge auth shim", "其余用户接口"),
    ("/api/admin/", "web_only", "—", "Web 管理员体系"),
    ("/api/capture", "web_only", "—", "抓包服务，客户端不需要"),
    ("/api/public/capture-", "web_only", "—", "抓包证书"),
    ("/api/diagnostics/", "web_only", "—", "诊断反馈"),
    ("/api/proxy", "web_only", "—", "代理转发"),
    ("/api/super-admin-announcement", "web_only", "—", "超级管理员体系"),
    ("/api/announcement", "web_only", "—", "公告体系"),
    ("/api/public/login-links", "web_only", "—", "Web 登录链接"),
    ("/api/anti-resale-config", "adapter", "core store anti_resale", "反倒卖配置需确认"),
    ("/api/auth/status", "web_only", "—", "外部认证网关"),
]


def classify(path: str) -> tuple[str, str, str]:
    for prefix, status, target, note in RULES:
        if path == prefix or path.startswith(prefix):
            return status, target, note
    return "web_only", "—", "未匹配规则，默认视为 Web 专有"


def main() -> None:
    source = CONTRACTS / "api-surface.json"
    if not source.exists():
        raise SystemExit("请先运行 scripts/extract-api-surface.py")

    payload = json.loads(source.read_text(encoding="utf-8"))
    mapped = []
    for endpoint in payload["http_endpoints"]:
        status, target, note = classify(endpoint["path"])
        mapped.append({**endpoint, "bridge_status": status, "rust_target": target, "note": note})

    counts = Counter(item["bridge_status"] for item in mapped)
    out = {
        "baseline_commit": payload["baseline_commit"],
        "substrate_commit": "f41d70a8496213334762cff788e3d9427f1cb1be",
        "summary": dict(counts),
        "endpoints": mapped,
    }
    (CONTRACTS / "bridge-mapping.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    lines = [
        "# 方案 B 兼容桥映射",
        "",
        "> 由 `scripts/generate-bridge-mapping.py` 基于 `api-surface.json` 生成。",
        "",
        f"- 总端点：{len(mapped)}",
        f"- 已有门面可直接覆盖（covered）：{counts['covered']}",
        f"- 需薄适配（adapter）：{counts['adapter']}",
        f"- 业务增量缺失（missing）：{counts['missing']}",
        f"- Web 专有/不兼容（web_only）：{counts['web_only']}",
        "",
        "## 分类原则",
        "",
        "- **covered**：Rust `qq-farm-app` 已有对应门面，兼容桥主要做参数/响应投影。",
        "- **adapter**：底层能力存在，但缺少 Web 同形门面或认证/结构适配。",
        "- **missing**：对齐 Web 版所需业务增量尚未移植，需按 FEATURE_GAP 补。",
        "- **web_only**：Web 用户体系、抓包、诊断、代理等桌面端不需要，可用本地占位响应。",
        "",
        "## 实施顺序",
        "",
        "1. 先做 covered + adapter 的覆盖面，让 Web 面板能启动并读取真实账号状态。",
        "2. 再做 Socket.IO 事件桥，复用 `AppEvent::to_realtime()` 的 `status:update` / `log:new` / `account-log:new`。",
        "3. missing 按 `FEATURE_GAP.md` 的优先级移植，每完成一个端点组就更新规则并重新生成。",
        "4. web_only 只返回安全占位，不接入游戏网关。",
        "",
        "## 明细",
        "",
        "| 状态 | 方法 | 路径 | Rust 目标 | 说明 |",
        "| --- | --- | --- | --- | --- |",
    ]
    for item in mapped:
        lines.append(
            f"| {item['bridge_status']} | {item['method']} | `{item['path']}` | "
            f"`{item['rust_target']}` | {item['note']} |"
        )
    lines.append("")
    (CONTRACTS / "BRIDGE_MAPPING.md").write_text("\n".join(lines), encoding="utf-8")
    print("summary:", dict(counts))
    print("json:", CONTRACTS / "bridge-mapping.json")
    print("markdown:", CONTRACTS / "BRIDGE_MAPPING.md")


if __name__ == "__main__":
    main()
