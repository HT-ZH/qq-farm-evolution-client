#!/usr/bin/env python3
"""从各平台构建产物生成 Tauri updater 的 latest.json。

用法:
    python scripts/generate-latest-json.py \
        --version 0.1.1 \
        --repo HT-ZH/qq-farm-evolution-client \
        --tag v0.1.1 \
        --artifacts-dir .artifacts \
        --output latest.json

每个平台产物目录中应有安装包与同名 `.sig` 文件。
平台 key 映射遵循 Tauri 2 updater 约定：
  windows-x86_64, darwin-aarch64, darwin-x86_64, linux-x86_64
"""
from __future__ import annotations

import argparse
import datetime
import json
from pathlib import Path

PLATFORMS = {
    "windows-x64": ("windows-x86_64", "*.exe"),
    "macos-arm64": ("darwin-aarch64", "*.app.tar.gz"),
    "macos-x64": ("darwin-x86_64", "*.app.tar.gz"),
    "linux-x64": ("linux-x86_64", "*.AppImage"),
}


def pick(artifacts_dir: Path, pattern: str) -> Path:
    matches = [p for p in artifacts_dir.glob(pattern) if not p.name.endswith(".sig")]
    if len(matches) != 1:
        raise SystemExit(f"期望 {artifacts_dir}/{pattern} 恰好一个文件，实际 {len(matches)} 个")
    return matches[0]


def read_sig(installer: Path) -> str:
    sig = Path(str(installer) + ".sig")
    if not sig.exists():
        raise SystemExit(f"缺少签名文件：{sig}（检查 CI 是否配置 TAURI_SIGNING_PRIVATE_KEY）")
    return sig.read_text(encoding="utf-8").strip()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--version", required=True)
    parser.add_argument("--repo", required=True)
    parser.add_argument("--tag", required=True)
    parser.add_argument("--artifacts-dir", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--notes", default="")
    args = parser.parse_args()

    artifacts = Path(args.artifacts_dir)
    platforms: dict[str, dict[str, str]] = {}
    base = f"https://github.com/{args.repo}/releases/download/{args.tag}"

    for artifact, (key, pattern) in PLATFORMS.items():
        installer = pick(artifacts / artifact, pattern)
        url = f"{base}/{installer.name.replace(' ', '%20')}"
        platforms[key] = {"signature": read_sig(installer), "url": url}

    manifest = {
        "version": args.version,
        "notes": args.notes,
        "pub_date": datetime.datetime.now(datetime.timezone.utc)
        .isoformat()
        .replace("+00:00", "Z"),
        "platforms": platforms,
    }
    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"已生成 {out}（{len(platforms)} 个平台）")


if __name__ == "__main__":
    main()
