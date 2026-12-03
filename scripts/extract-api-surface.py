#!/usr/bin/env python3
"""从上游 evolution 源码提取 Web 面板 HTTP/Socket.IO 契约。

只读取 vendor/evolution，不修改或复制上游源码。输出：
  contracts/api-surface.json
  contracts/api-surface.md
"""

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
UPSTREAM = ROOT / "vendor" / "evolution"
CORE = UPSTREAM / "core" / "src"
WEB = UPSTREAM / "web" / "src"
OUT_DIR = ROOT / "contracts"

ROUTE_RE = re.compile(
    r"app\.(get|post|put|patch|delete)\(\s*([\"'`])([^\"'`]+)\2",
    re.IGNORECASE,
)
EMIT_RE = re.compile(
    r"(?:io|socket)(?:\.to\([^)]*\))?\.emit\(\s*([\"'`])([^\"'`]+)\1"
)
SOCKET_ON_RE = re.compile(r"(?:socket|io)\.on\(\s*([\"'`])([^\"'`]+)\1")
SERVER_ON_RE = SOCKET_ON_RE
AUTH_HINT_RE = re.compile(
    r"requireAdmin(Token|Role|StatusViewer)|requireDangerConfirmation|verifyAdminToken",
    re.IGNORECASE,
)


def normalize_path(raw: str) -> tuple[str, bool]:
    dynamic = "${" in raw or ":" in raw
    normalized = re.sub(r"\$\{[^}]+\}", ":param", raw)
    return normalized, dynamic


def scan_http() -> list[dict]:
    endpoints: list[dict] = []
    for file in sorted((CORE / "controllers").rglob("*.js")):
        text = file.read_text(encoding="utf-8", errors="replace")
        lines = text.splitlines()
        for match in ROUTE_RE.finditer(text):
            method, _, raw = match.groups()
            line_no = text.count("\n", 0, match.start()) + 1
            window = "\n".join(lines[max(0, line_no - 4) : line_no + 3])
            path, dynamic = normalize_path(raw.strip())
            endpoints.append(
                {
                    "method": method.upper(),
                    "path": path,
                    "raw_path": raw.strip(),
                    "dynamic": dynamic,
                    "auth_hint": bool(AUTH_HINT_RE.search(window)),
                    "source": str(file.relative_to(UPSTREAM)).replace("\\", "/"),
                    "line": line_no,
                }
            )
    endpoints.sort(key=lambda e: (e["path"], e["method"], e["source"]))
    return endpoints


def scan_socket() -> dict:
    server_events: dict[str, list[str]] = {}
    for file in sorted(CORE.rglob("*.js")):
        text = file.read_text(encoding="utf-8", errors="replace")
        for match in EMIT_RE.finditer(text):
            name = match.group(2).strip()
            if not name or name.startswith("/"):
                continue
            source = str(file.relative_to(UPSTREAM)).replace("\\", "/")
            server_events.setdefault(name, []).append(source)

    server_listens: dict[str, list[str]] = {}
    for file in sorted((CORE / "controllers").rglob("*.js")):
        text = file.read_text(encoding="utf-8", errors="replace")
        for match in SERVER_ON_RE.finditer(text):
            name = match.group(2).strip()
            if not name:
                continue
            source = str(file.relative_to(UPSTREAM)).replace("\\", "/")
            server_listens.setdefault(name, []).append(source)

    client_events: dict[str, list[str]] = {}
    for file in sorted(WEB.rglob("*.ts")) + sorted(WEB.rglob("*.vue")):
        text = file.read_text(encoding="utf-8", errors="replace")
        for match in SOCKET_ON_RE.finditer(text):
            name = match.group(2).strip()
            if not name:
                continue
            source = str(file.relative_to(UPSTREAM)).replace("\\", "/")
            client_events.setdefault(name, []).append(source)

    names = sorted(set(server_events) | set(server_listens) | set(client_events))
    events = [
        {
            "event": name,
            "server_emits": sorted(set(server_events.get(name, []))),
            "server_listens": sorted(set(server_listens.get(name, []))),
            "client_listens": sorted(set(client_events.get(name, []))),
        }
        for name in names
    ]
    return {"events": events}


def render_markdown(endpoints: list[dict], socket: dict) -> str:
    lines = [
        "# Web 面板 API 契约（自动提取）",
        "",
        "> 来源：`Xb-Fishing/qq-farm-evolution@6ed8b1d`。由 `scripts/extract-api-surface.py` 生成，请勿手改。",
        "",
        f"- HTTP 端点：{len(endpoints)}",
        f"- Socket.IO 事件：{len(socket['events'])}",
        "",
        "## HTTP 端点",
        "",
        "| 方法 | 路径 | 鉴权提示 | 来源 |",
        "| --- | --- | --- | --- |",
    ]
    for e in endpoints:
        auth = "是" if e["auth_hint"] else "未检测到"
        dynamic = "（动态）" if e["dynamic"] else ""
        source = f"{e['source']}:{e['line']}"
        lines.append(f"| {e['method']} | `{e['path']}`{dynamic} | {auth} | `{source}` |")

    lines += [
        "",
        "## Socket.IO 事件",
        "",
        "| 事件 | 服务端发出 | 服务端监听 | 前端监听 |",
        "| --- | --- | --- | --- |",
    ]
    for item in socket["events"]:
        server = ", ".join(f"`{s}`" for s in item["server_emits"]) or "—"
        listens = ", ".join(f"`{s}`" for s in item["server_listens"]) or "—"
        client = ", ".join(f"`{s}`" for s in item["client_listens"]) or "—"
        lines.append(f"| `{item['event']}` | {server} | {listens} | {client} |")

    lines += [
        "",
        "## 说明",
        "",
        "- `鉴权提示` 来自端点附近是否出现 `requireAdminToken` / `requireAdminRole` 等中间件；不等于完整权限矩阵。",
        "- 动态路径中的 `:param` 由模板字符串或 Express 参数自动归一化。",
        "- 该清单描述路线 B 兼容桥必须覆盖的表面，详细请求/响应结构需结合来源文件补齐。",
        "",
    ]
    return "\n".join(lines)


def main() -> None:
    if not CORE.exists() or not WEB.exists():
        raise SystemExit("上游 submodule 未初始化：请先运行 git submodule update --init --recursive")

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    endpoints = scan_http()
    socket = scan_socket()
    payload = {
        "baseline_commit": "6ed8b1dbfa1319df02efc34c0bad49c102e49311",
        "http_endpoints": endpoints,
        "socket": socket,
    }
    (OUT_DIR / "api-surface.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (OUT_DIR / "api-surface.md").write_text(
        render_markdown(endpoints, socket), encoding="utf-8"
    )
    print(f"http_endpoints={len(endpoints)} socket_events={len(socket['events'])}")
    print(f"json={OUT_DIR / 'api-surface.json'}")
    print(f"markdown={OUT_DIR / 'api-surface.md'}")


if __name__ == "__main__":
    main()
