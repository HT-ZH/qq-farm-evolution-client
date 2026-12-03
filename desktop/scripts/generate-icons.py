"""生成 Tauri 所需的极简图标（纯标准库，无第三方依赖）。"""
import os
import struct
import zlib

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src-tauri", "icons")


def chunk(tag: bytes, data: bytes) -> bytes:
    body = tag + data
    return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF)


def make_png(size: int) -> bytes:
    rows = []
    for y in range(size):
        row = bytearray([0])
        for x in range(size):
            dx = (x - size / 2) / (size / 2)
            dy = (y - size / 2) / (size / 2)
            if dx * dx + dy * dy < 0.88:
                row += bytes([74, 200, 108, 255])
            elif max(abs(dx), abs(dy)) < 0.94:
                row += bytes([21, 84, 46, 255])
            else:
                row += bytes([0, 0, 0, 0])
        rows.append(bytes(row))
    raw = b"".join(rows)
    ihdr = struct.pack(">IIBBBBB", size, size, 8, 6, 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b"")


def make_ico(png: bytes, size: int) -> bytes:
    header = struct.pack("<HHH", 0, 1, 1)
    count = 0 if size >= 256 else size
    entry = struct.pack("<BBBBHHII", count, count, 0, 0, 1, 32, len(png), 22)
    return header + entry + png


def make_icns(pngs: dict[int, bytes]) -> bytes:
    """生成 ICNS：使用 PNG 编码的图标条目（ic07/ic08/ic09）。"""
    types = {32: b"icp4", 128: b"ic07", 256: b"ic08", 512: b"ic09"}
    entries = b"".join(
        types[size] + struct.pack(">I", 8 + len(pngs[size])) + pngs[size]
        for size in sorted(pngs)
    )
    return b"icns" + struct.pack(">I", 8 + len(entries)) + entries


def main() -> None:
    os.makedirs(OUT, exist_ok=True)
    pngs: dict[int, bytes] = {}
    for size, name in [(32, "32x32.png"), (128, "128x128.png"), (256, "128x128@2x.png"), (512, "512x512.png")]:
        png = make_png(size)
        pngs[size] = png
        with open(os.path.join(OUT, name), "wb") as fh:
            fh.write(png)
        if size == 256:
            with open(os.path.join(OUT, "icon.ico"), "wb") as fh:
                fh.write(make_ico(png, size))
        print("generated", name)
    with open(os.path.join(OUT, "icon.icns"), "wb") as fh:
        fh.write(make_icns({32: pngs[32], 128: pngs[128], 256: pngs[256], 512: pngs[512]}))
    print("generated icon.icns")


if __name__ == "__main__":
    main()
