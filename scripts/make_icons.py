#!/usr/bin/env python3
"""生成写作台图标（纯标准库，无第三方依赖）。"""
import math
import struct
import zlib
import os

ACCENT = (217, 119, 87)
WHITE = (255, 255, 255)
SS = 4  # 超采样倍数


def png(path, size, rgba_rows):
    raw = b"".join(b"\x00" + bytes(row) for row in rgba_rows)

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", size, size, 8, 6, 0, 0, 0)
    with open(path, "wb") as fh:
        fh.write(b"\x89PNG\r\n\x1a\n")
        fh.write(chunk(b"IHDR", ihdr))
        fh.write(chunk(b"IDAT", zlib.compress(raw, 9)))
        fh.write(chunk(b"IEND", b""))


def ring(u, v, cx, cy, r, w):
    d = math.hypot(u - cx, v - cy)
    return abs(d - r) <= w / 2


def sample(u, v):
    """返回该点的 RGBA（u,v 在 0..1）。"""
    # 圆角方形底
    rad = 0.2
    inside = True
    if u < rad and v < rad:
        inside = math.hypot(rad - u, rad - v) <= rad
    elif u > 1 - rad and v < rad:
        inside = math.hypot(u - (1 - rad), rad - v) <= rad
    elif u < rad and v > 1 - rad:
        inside = math.hypot(rad - u, v - (1 - rad)) <= rad
    elif u > 1 - rad and v > 1 - rad:
        inside = math.hypot(u - (1 - rad), v - (1 - rad)) <= rad
    if not inside:
        return (0, 0, 0, 0)

    # 白色 "8"：两个圆环
    if ring(u, v, 0.5, 0.33, 0.115, 0.062) or ring(u, v, 0.5, 0.635, 0.15, 0.062):
        return (*WHITE, 255)
    return (*ACCENT, 255)


def build(path, size):
    rows = []
    for y in range(size):
        row = []
        for x in range(size):
            r = g = b = a = 0
            for sy in range(SS):
                for sx in range(SS):
                    u = (x + (sx + 0.5) / SS) / size
                    v = (y + (sy + 0.5) / SS) / size
                    pr, pg, pb, pa = sample(u, v)
                    r += pr * pa
                    g += pg * pa
                    b += pb * pa
                    a += pa
            n = SS * SS
            if a == 0:
                row += [0, 0, 0, 0]
            else:
                row += [round(r / a), round(g / a), round(b / a), round(a / n)]
        rows.append(row)
    png(path, size, rows)
    print("wrote", path, os.path.getsize(path), "bytes")


if __name__ == "__main__":
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "static", "write")
    for s in (180, 192, 512):
        build(os.path.join(out, f"icon-{s}.png"), s)
