#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
生成 PWA 所需的图标尺寸。

为什么要自己写：
    环境里没有 Pillow，而 PWA manifest 要求 192x192 / 512x512 两种尺寸，
    且部分安装横幅不接受 SVG 图标 —— 必须是真的 PNG。

依赖：
    只用标准库 zlib + struct 手写 PNG 编解码，
    支持 8bit / 颜色类型 6(RGBA) / 非隔行 —— 正好覆盖 assets/image/logo.png。

用法：
    python scripts/make_pwa_icons.py
"""
import os
import struct
import zlib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IMG_DIR = os.path.join(ROOT, 'assets', 'image')

SRC = os.path.join(IMG_DIR, 'logo.png')
TARGETS = [
    (192, 'pwa-192x192.png'),
    (512, 'pwa-512x512.png'),
]


# ==========================================================
# PNG 解码
# ==========================================================
def read_png(path):
    """读 PNG -> (width, height, rgba_bytes)"""
    data = open(path, 'rb').read()
    if data[:8] != b'\x89PNG\r\n\x1a\n':
        raise ValueError('不是 PNG 文件：%s' % path)

    off = 8
    idat = []
    w = h = depth = ctype = interlace = None
    palette = None
    trns = None

    while off < len(data):
        ln = struct.unpack('>I', data[off:off + 4])[0]
        typ = data[off + 4:off + 8]
        body = data[off + 8:off + 8 + ln]
        off += 12 + ln

        if typ == b'IHDR':
            w, h, depth, ctype, comp, filt, interlace = struct.unpack('>IIBBBBB', body)
        elif typ == b'PLTE':
            palette = body
        elif typ == b'tRNS':
            trns = body
        elif typ == b'IDAT':
            idat.append(body)
        elif typ == b'IEND':
            break

    if depth != 8:
        raise ValueError('只支持 8bit 位深，当前是 %s' % depth)
    if interlace != 0:
        raise ValueError('不支持隔行 PNG')

    channels = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}[ctype]
    raw = zlib.decompress(b''.join(idat))

    # 反滤波
    stride = w * channels
    out = bytearray(h * stride)
    prev = bytearray(stride)
    pos = 0
    for y in range(h):
        ft = raw[pos]
        pos += 1
        line = bytearray(raw[pos:pos + stride])
        pos += stride
        if ft == 0:
            pass
        elif ft == 1:                                   # Sub
            for i in range(channels, stride):
                line[i] = (line[i] + line[i - channels]) & 0xFF
        elif ft == 2:                                   # Up
            for i in range(stride):
                line[i] = (line[i] + prev[i]) & 0xFF
        elif ft == 3:                                   # Average
            for i in range(stride):
                left = line[i - channels] if i >= channels else 0
                line[i] = (line[i] + ((left + prev[i]) >> 1)) & 0xFF
        elif ft == 4:                                   # Paeth
            for i in range(stride):
                a = line[i - channels] if i >= channels else 0
                b = prev[i]
                c = prev[i - channels] if i >= channels else 0
                p = a + b - c
                pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                if pa <= pb and pa <= pc:
                    pr = a
                elif pb <= pc:
                    pr = b
                else:
                    pr = c
                line[i] = (line[i] + pr) & 0xFF
        else:
            raise ValueError('未知的滤波类型 %d' % ft)
        out[y * stride:(y + 1) * stride] = line
        prev = line

    # 统一转成 RGBA
    rgba = bytearray(w * h * 4)
    if ctype == 6:
        rgba = out
    elif ctype == 2:                                   # RGB
        for i in range(w * h):
            rgba[i * 4:i * 4 + 3] = out[i * 3:i * 3 + 3]
            rgba[i * 4 + 3] = 255
    elif ctype == 0:                                   # 灰度
        for i in range(w * h):
            v = out[i]
            rgba[i * 4] = rgba[i * 4 + 1] = rgba[i * 4 + 2] = v
            rgba[i * 4 + 3] = 255
    elif ctype == 4:                                   # 灰度+Alpha
        for i in range(w * h):
            rgba[i * 4:i * 4 + 2] = out[i * 2:i * 2 + 2]
    elif ctype == 3:                                   # 调色板
        for i in range(w * h):
            idx = out[i]
            rgba[i * 4:i * 4 + 3] = palette[idx * 3:idx * 3 + 3]
            rgba[i * 4 + 3] = trns[idx] if (trns and idx < len(trns)) else 255
    else:
        raise ValueError('不支持的颜色类型 %d' % ctype)

    return w, h, bytes(rgba)


# ==========================================================
# PNG 编码
# ==========================================================
def write_png(path, w, h, rgba):
    """写 RGBA -> PNG（颜色类型 6，无滤波）"""
    raw = bytearray()
    stride = w * 4
    for y in range(h):
        raw.append(0)                                  # filter type 0
        raw += rgba[y * stride:(y + 1) * stride]

    def chunk(typ, body):
        c = struct.pack('>I', len(body)) + typ + body
        return c + struct.pack('>I', zlib.crc32(typ + body) & 0xFFFFFFFF)

    ihdr = struct.pack('>IIBBBBB', w, h, 8, 6, 0, 0, 0)
    out = b'\x89PNG\r\n\x1a\n'
    out += chunk(b'IHDR', ihdr)
    out += chunk(b'IDAT', zlib.compress(bytes(raw), 9))
    out += chunk(b'IEND', b'')
    open(path, 'wb').write(out)


# ==========================================================
# 缩放
# ==========================================================
def resize_bilinear(w, h, rgba, nw, nh):
    """双线性缩放 RGBA。源图与目标图接近等比时质量足够（PWA 图标是纯色/简单图形）。"""
    out = bytearray(nw * nh * 4)
    for y in range(nh):
        sy = (y + 0.5) * h / nh - 0.5
        y0 = int(sy)
        if y0 < 0:
            y0 = 0
        if y0 > h - 1:
            y0 = h - 1
        y1 = y0 + 1
        if y1 > h - 1:
            y1 = h - 1
        fy = sy - y0
        if fy < 0:
            fy = 0.0
        if fy > 1:
            fy = 1.0

        row0 = y0 * w * 4
        row1 = y1 * w * 4
        obase = y * nw * 4

        for x in range(nw):
            sx = (x + 0.5) * w / nw - 0.5
            x0 = int(sx)
            if x0 < 0:
                x0 = 0
            if x0 > w - 1:
                x0 = w - 1
            x1 = x0 + 1
            if x1 > w - 1:
                x1 = w - 1
            fx = sx - x0
            if fx < 0:
                fx = 0.0
            if fx > 1:
                fx = 1.0

            i00 = row0 + x0 * 4
            i01 = row0 + x1 * 4
            i10 = row1 + x0 * 4
            i11 = row1 + x1 * 4
            o = obase + x * 4

            for c in range(4):
                v00 = rgba[i00 + c]
                v01 = rgba[i01 + c]
                v10 = rgba[i10 + c]
                v11 = rgba[i11 + c]
                top = v00 + (v01 - v00) * fx
                bot = v10 + (v11 - v10) * fx
                out[o + c] = int(top + (bot - top) * fy + 0.5)

    return bytes(out)


def main():
    if not os.path.isfile(SRC):
        print('✗ 找不到源图标：%s' % SRC)
        return 1

    w, h, rgba = read_png(SRC)
    print('源图标 %dx%d' % (w, h))

    for size, name in TARGETS:
        dst = os.path.join(IMG_DIR, name)
        nw = nh = size
        # 源图非正方形时先按短边居中裁成正方形，避免拉伸变形
        if w != h:
            side = min(w, h)
            ox, oy = (w - side) // 2, (h - side) // 2
            cropped = bytearray(side * side * 4)
            for y in range(side):
                src_off = ((oy + y) * w + ox) * 4
                cropped[y * side * 4:(y + 1) * side * 4] = rgba[src_off:src_off + side * 4]
            rgba = bytes(cropped)
            w = h = side

        scaled = resize_bilinear(w, h, rgba, nw, nh)
        write_png(dst, nw, nh, scaled)
        print('✓ %-20s %dx%d  %.1f KB' % (name, nw, nh, os.path.getsize(dst) / 1024))

    return 0


if __name__ == '__main__':
    raise SystemExit(main())
