"""程序化绘制：字体、植物、僵尸、阳光、割草机与草坪背景。

游戏不依赖任何外部美术资源，所有图形都由 pygame 图元实时绘制。
"""

from __future__ import annotations

import math
import os
import random

import pygame

from . import config as C

# ---------------- 字体 ----------------
_FONT_CANDIDATES = (
    "/System/Library/Fonts/Hiragino Sans GB.ttc",
    "/System/Library/Fonts/PingFang.ttc",
    "/System/Library/Fonts/STHeiti Medium.ttc",
    "/System/Library/Fonts/STHeiti Light.ttc",
    "/System/Library/Fonts/Supplemental/Songti.ttc",
    "/System/Library/Fonts/Supplemental/Arial Unicode.ttf",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
    "/usr/share/fonts/opentype/noto/NotoSansCJKsc-Regular.otf",
    "/usr/share/fonts/truetype/wqy/wqy-microhei.ttc",
    "C:/Windows/Fonts/msyhbd.ttc",
    "C:/Windows/Fonts/msyh.ttc",
    "C:/Windows/Fonts/simhei.ttf",
)

_font_path: str | None = None
_fonts: dict[tuple[int, bool], pygame.font.Font] = {}

LANG = "zh"


def init_fonts() -> None:
    """挑选一个可渲染中文的系统字体，找不到则退回英文界面。"""
    global _font_path, LANG
    for path in _FONT_CANDIDATES:
        if not os.path.exists(path):
            continue
        try:
            pygame.font.Font(path, 20)
        except (OSError, pygame.error):
            continue
        _font_path = path
        break
    LANG = "zh" if _font_path else "en"
    _fonts.clear()


def font(size: int, bold: bool = False) -> pygame.font.Font:
    key = (size, bold)
    f = _fonts.get(key)
    if f is None:
        f = pygame.font.Font(_font_path, size) if _font_path else pygame.font.Font(None, size)
        if bold:
            f.set_bold(True)
        _fonts[key] = f
    return f


def tr(key: str, **kwargs) -> str:
    """读取本地化文案。"""
    return C.text(key, LANG, **kwargs)


def plant_name(spec: C.PlantSpec) -> str:
    return spec.name if LANG == "zh" else spec.name_en


def plant_desc(spec: C.PlantSpec) -> str:
    return spec.desc if LANG == "zh" else spec.desc_en


def zombie_name(spec: C.ZombieSpec) -> str:
    return spec.name if LANG == "zh" else spec.name_en


def draw_text(
    surf: pygame.Surface,
    content: str,
    pos: tuple[float, float],
    size: int = 20,
    color=C.WHITE,
    anchor: str = "center",
    bold: bool = False,
    shadow: tuple[int, int, tuple[int, int, int]] | None = None,
) -> pygame.Rect:
    img = font(size, bold).render(content, True, color)
    rect = img.get_rect(**{anchor: (int(pos[0]), int(pos[1]))})
    if shadow is not None:
        dx, dy, scolor = shadow
        simg = font(size, bold).render(content, True, scolor)
        surf.blit(simg, rect.move(dx, dy))
    surf.blit(img, rect)
    return rect


# ---------------- 颜色工具 ----------------
def _mix(a, b, k: float):
    k = max(0.0, min(1.0, k))
    return (int(a[0] + (b[0] - a[0]) * k), int(a[1] + (b[1] - a[1]) * k), int(a[2] + (b[2] - a[2]) * k))


def _with_flash(color, flash: float):
    return _mix(color, C.WHITE, min(1.0, flash) * 0.5)


def _ellipse_points(cx: float, cy: float, rx: float, ry: float, angle: float = 0.0, n: int = 18):
    ca, sa = math.cos(angle), math.sin(angle)
    pts = []
    for i in range(n):
        th = 2 * math.pi * i / n
        x, y = rx * math.cos(th), ry * math.sin(th)
        pts.append((cx + x * ca - y * sa, cy + x * sa + y * ca))
    return pts


def _leaf(surf, x, y, angle, length, width, color, outline=None):
    cx = x + math.cos(angle) * length * 0.5
    cy = y + math.sin(angle) * length * 0.5
    pts = _ellipse_points(cx, cy, length * 0.55, width * 0.5, angle)
    pygame.draw.polygon(surf, color, pts)
    if outline:
        pygame.draw.polygon(surf, outline, pts, 2)


def _shadow(surf, cx, cy, rx=28, ry=8):
    pts = _ellipse_points(cx, cy, rx, ry)
    pygame.draw.polygon(surf, (74, 128, 50), pts)


# ---------------- 阳光 ----------------
def draw_sun_icon(surf, cx, cy, t=0.0, radius=22.0, scale=1.0):
    r = radius * scale
    for i in range(10):
        a = t * 0.7 + i * math.pi / 5
        x0, y0 = cx + math.cos(a) * r * 1.02, cy + math.sin(a) * r * 1.02
        x1, y1 = cx + math.cos(a) * r * 1.42, cy + math.sin(a) * r * 1.42
        pygame.draw.line(surf, (255, 214, 74), (x0, y0), (x1, y1), max(2, int(r * 0.15)))
    pygame.draw.circle(surf, C.SUN_YELLOW, (int(cx), int(cy)), int(r))
    pygame.draw.circle(surf, (255, 232, 120), (int(cx), int(cy)), int(r * 0.76))
    pygame.draw.circle(surf, (255, 250, 205), (int(cx - r * 0.26), int(cy - r * 0.28)), max(2, int(r * 0.3)))
    pygame.draw.circle(surf, (226, 168, 32), (int(cx), int(cy)), int(r), 2)


def draw_pea(surf, x, y, t=0.0, snow=False):
    if snow:
        body, light, edge = (176, 228, 246), (226, 246, 255), (110, 176, 208)
    else:
        body, light, edge = (120, 202, 74), (176, 232, 128), (72, 146, 46)
    pygame.draw.circle(surf, edge, (int(x), int(y)), 9)
    pygame.draw.circle(surf, body, (int(x), int(y)), 8)
    pygame.draw.circle(surf, light, (int(x - 2), int(y - 2)), 3)
    if snow:
        for i in range(3):
            a = t * 4 + i * math.pi / 3
            pygame.draw.circle(
                surf, (250, 253, 255),
                (int(x + math.cos(a) * 5), int(y + math.sin(a) * 5)), 1,
            )


# ---------------- 植物 ----------------
def draw_plant(surf, kind: str, cx: float, cy: float, t: float = 0.0,
               hp_ratio: float = 1.0, flash: float = 0.0, shadow: bool = True):
    if shadow:
        _shadow(surf, cx, cy + 44, 27, 7)
    if kind == "sunflower":
        _draw_sunflower(surf, cx, cy, t, flash)
    elif kind == "peashooter":
        _draw_shooter(surf, cx, cy, t, None, flash)
    elif kind == "snowpea":
        _draw_shooter(surf, cx, cy, t, None, flash, snow=True)
    elif kind == "repeater":
        _draw_shooter(surf, cx, cy, t, (92, 176, 64), flash, snouts=2)
    elif kind == "wallnut":
        _draw_wallnut(surf, cx, cy, t, hp_ratio, flash)
    elif kind == "cherrybomb":
        _draw_cherry(surf, cx, cy, t, flash)


def _draw_sunflower(surf, cx, cy, t, flash):
    stem = _with_flash((84, 152, 52), flash)
    head_dx = math.sin(t * 1.6) * 2.0

    pygame.draw.line(surf, stem, (cx, cy + 42), (cx + head_dx * 0.4, cy + 2), 8)
    _leaf(surf, cx, cy + 34, math.pi * 0.88, 30, 15, _with_flash((104, 176, 60), flash), (70, 132, 42))
    _leaf(surf, cx, cy + 34, math.pi * 0.12, 30, 15, _with_flash((104, 176, 60), flash), (70, 132, 42))

    hx, hy = cx + head_dx, cy - 10
    petal = _with_flash((250, 200, 62), flash)
    petal_edge = _with_flash((212, 148, 28), flash)
    spin = math.sin(t * 0.8) * 0.08
    for i in range(12):
        a = spin + i * math.pi / 6
        px = hx + math.cos(a) * 20
        py = hy + math.sin(a) * 20
        pts = _ellipse_points(px, py, 13, 7.5, a)
        pygame.draw.polygon(surf, petal, pts)
        pygame.draw.polygon(surf, petal_edge, pts, 2)

    pygame.draw.circle(surf, _with_flash((150, 95, 40), flash), (int(hx), int(hy)), 16)
    pygame.draw.circle(surf, _with_flash((172, 116, 56), flash), (int(hx), int(hy)), 12)
    for i in range(5):
        a = i * 1.257 + t * 0.2
        pygame.draw.circle(surf, (134, 84, 34), (int(hx + math.cos(a) * 7), int(hy + math.sin(a) * 7)), 1)
    # 表情
    pygame.draw.circle(surf, (44, 30, 18), (int(hx - 5), int(hy - 2)), 2)
    pygame.draw.circle(surf, (44, 30, 18), (int(hx + 5), int(hy - 2)), 2)
    pygame.draw.arc(surf, (44, 30, 18), (hx - 6, hy + 1, 12, 9), math.pi * 1.05, math.pi * 1.95, 2)


def _draw_shooter(surf, cx, cy, t, body, flash, snow=False, snouts=1):
    if snow:
        body = (152, 216, 240)
        dark = (100, 172, 206)
        mouth = (58, 106, 142)
    else:
        body = body or (108, 190, 72)
        dark = (72, 146, 46)
        mouth = (40, 74, 30)
    body = _with_flash(body, flash)
    dark = _with_flash(dark, flash)
    mouth = _with_flash(mouth, flash)

    head_dx = math.sin(t * 1.5) * 1.2
    pygame.draw.line(surf, _with_flash((86, 158, 54), flash), (cx - 2, cy + 42), (cx - 2, cy + 2), 8)
    _leaf(surf, cx - 2, cy + 34, math.pi * 0.9, 28, 14, _with_flash((100, 172, 58), flash), (70, 132, 42))
    _leaf(surf, cx - 2, cy + 34, math.pi * 0.14, 28, 14, _with_flash((100, 172, 58), flash), (70, 132, 42))

    hx, hy = cx - 3 + head_dx, cy - 8
    r = 23 if snouts == 2 else 22

    # 后方的炮口（双发）
    if snouts == 2:
        _snout(surf, hx + 10, hy - 12, body, dark, mouth)

    pygame.draw.circle(surf, dark, (int(hx), int(hy)), r)
    pygame.draw.circle(surf, body, (int(hx), int(hy)), r - 2)
    pygame.draw.circle(surf, _with_flash((140, 214, 100), flash) if not snow else (196, 236, 250),
                       (int(hx - 6), int(hy - 8)), r // 3, 0)

    _snout(surf, hx + 12, hy + (6 if snouts == 2 else 0), body, dark, mouth)

    # 眼睛
    ex, ey = hx + 3, hy - 7
    pygame.draw.circle(surf, C.WHITE, (int(ex), int(ey)), 5)
    pygame.draw.circle(surf, (36, 40, 32), (int(ex + 2), int(ey)), 2)
    if snow:
        for i, (sx, sy) in enumerate(((-1, -18), (14, -20), (18, 2))):
            pygame.draw.line(surf, (250, 253, 255), (hx + sx - 2, hy + sy), (hx + sx + 2, hy + sy), 1)
            pygame.draw.line(surf, (250, 253, 255), (hx + sx, hy + sy - 2), (hx + sx, hy + sy + 2), 1)


def _snout(surf, x, y, body, dark, mouth):
    pygame.draw.rect(surf, dark, (x, y - 10, 20, 20), border_radius=9)
    pygame.draw.rect(surf, body, (x + 1, y - 8, 17, 16), border_radius=8)
    pygame.draw.circle(surf, mouth, (int(x + 20), int(y)), 9)
    pygame.draw.circle(surf, dark, (int(x + 20), int(y)), 9, 2)


def _draw_wallnut(surf, cx, cy, t, hp_ratio, flash):
    body = _with_flash((182, 130, 78), flash)
    light = _with_flash((212, 164, 106), flash)
    dark = _with_flash((126, 84, 46), flash)
    pts = _ellipse_points(cx, cy + 6, 31, 35)
    pygame.draw.polygon(surf, dark, pts)
    inner = _ellipse_points(cx, cy + 6, 28, 32)
    pygame.draw.polygon(surf, body, inner)
    hi = _ellipse_points(cx - 8, cy - 8, 14, 12, -0.4)
    pygame.draw.polygon(surf, light, hi)

    # 表情
    pygame.draw.circle(surf, (44, 30, 18), (int(cx - 10), int(cy + 2)), 3)
    pygame.draw.circle(surf, (44, 30, 18), (int(cx + 10), int(cy + 2)), 3)
    pygame.draw.arc(surf, (44, 30, 18), (cx - 9, cy + 4, 18, 13), math.pi * 1.1, math.pi * 1.9, 2)

    # 裂纹（避开脸部）
    if hp_ratio < 0.66:
        pygame.draw.lines(surf, dark, False, [(cx - 27, cy - 20), (cx - 21, cy - 6), (cx - 26, cy + 8)], 2)
    if hp_ratio < 0.33:
        pygame.draw.lines(surf, dark, False, [(cx + 20, cy - 24), (cx + 25, cy - 8), (cx + 18, cy + 8)], 2)
        pygame.draw.lines(surf, dark, False, [(cx - 8, cy + 30), (cx - 1, cy + 20), (cx + 6, cy + 26)], 2)


def _draw_cherry(surf, cx, cy, t, flash):
    dark = _with_flash((150, 30, 34), flash)
    red = _with_flash((214, 52, 52), flash)
    light = _with_flash((244, 108, 96), flash)
    stem = _with_flash((86, 150, 54), flash)

    pygame.draw.line(surf, stem, (cx - 13, cy + 2), (cx - 3, cy - 26), 4)
    pygame.draw.line(surf, stem, (cx + 12, cy - 8), (cx - 3, cy - 26), 4)
    _leaf(surf, cx - 3, cy - 26, math.pi * 1.5, 22, 11, stem, (62, 116, 40))

    for (ox, oy, r) in ((-13, 10, 18), (12, 2, 17)):
        pygame.draw.circle(surf, dark, (int(cx + ox), int(cy + oy)), r)
        pygame.draw.circle(surf, red, (int(cx + ox), int(cy + oy - 1)), r - 2)
        pygame.draw.circle(surf, light, (int(cx + ox - 5), int(cy + oy - 7)), 5)

    # 生气的眼睛
    pygame.draw.line(surf, (60, 16, 16), (cx - 20, cy + 2), (cx - 8, cy + 6), 3)
    pygame.draw.line(surf, (60, 16, 16), (cx + 18, cy - 8), (cx + 7, cy - 3), 3)
    pygame.draw.circle(surf, (60, 16, 16), (int(cx - 13), int(cy + 7)), 2)
    pygame.draw.circle(surf, (60, 16, 16), (int(cx + 13), int(cy - 1)), 2)

    # 引信火花
    spark = 0.5 + 0.5 * math.sin(t * 12)
    pygame.draw.circle(surf, (255, 226, 120), (int(cx - 3), int(cy - 30)), 4 + int(spark * 2))
    pygame.draw.circle(surf, (255, 160, 60), (int(cx - 3), int(cy - 30)), 2)


# ---------------- 僵尸 ----------------
def draw_zombie(surf, x, y, kind, t=0.0, eating=False, slow=False, flash=0.0, hp_ratio=1.0):
    """(x, y) 为躯干中心，脚底在 y + 40。"""
    if slow:
        skin, skin_dark = (146, 186, 202), (104, 142, 162)
        shirt, shirt_dark = (104, 138, 160), (74, 102, 124)
    else:
        skin, skin_dark = (132, 158, 102), (96, 122, 72)
        shirt, shirt_dark = (96, 106, 126), (66, 76, 96)
    skin = _with_flash(skin, flash)
    skin_dark = _with_flash(skin_dark, flash)
    shirt = _with_flash(shirt, flash)
    shirt_dark = _with_flash(shirt_dark, flash)
    pants = _with_flash((58, 62, 80), flash)
    shoe = _with_flash((38, 40, 50), flash)

    speed = 9.0 if eating else 5.0
    swing = math.sin(t * speed)
    bob = math.sin(t * speed * 2) * 1.5

    feet_y = y + 40
    hip_x, hip_y = x, y + 16
    # 腿（两段式，带行走摆动）
    for sign in (-1, 1):
        phase = swing * sign
        knee = (x + sign * 6 + phase * 4, y + 27)
        foot = (x + sign * 11 + phase * 7, feet_y - 2)
        pygame.draw.line(surf, pants, (hip_x, hip_y), knee, 9)
        pygame.draw.line(surf, pants, knee, foot, 8)
        pygame.draw.ellipse(surf, shoe, (foot[0] - 10, foot[1] - 3, 21, 8))

    # 躯干
    body_rect = pygame.Rect(x - 16, y - 12 + bob, 32, 36)
    pygame.draw.rect(surf, shirt_dark, body_rect.inflate(4, 4), border_radius=10)
    pygame.draw.rect(surf, shirt, body_rect, border_radius=9)
    # 破布下摆
    hem = [
        (x - 14, y + 22 + bob), (x - 8, y + 30 + bob), (x - 2, y + 22 + bob),
        (x + 4, y + 31 + bob), (x + 10, y + 23 + bob), (x + 14, y + 28 + bob),
    ]
    pygame.draw.polygon(surf, shirt_dark, hem)

    # 手臂（伸向前方）
    reach = math.sin(t * speed * 2) * 3 if eating else 0
    for i, dy in enumerate((-2, 5)):
        sy = y - 8 + dy + bob
        hand = (x - 36 + i * 4, y + 1 + dy + reach * (1.0 if i == 0 else 0.6))
        pygame.draw.line(surf, skin_dark, (x - 12, sy), hand, 9)
        pygame.draw.circle(surf, skin, (int(hand[0]), int(hand[1])), 5)

    # 头
    hx, hy = x - 2, y - 30 + bob
    pygame.draw.circle(surf, skin_dark, (int(hx), int(hy)), 17)
    pygame.draw.circle(surf, skin, (int(hx), int(hy)), 15)
    pygame.draw.circle(surf, skin, (int(hx - 7), int(hy + 8)), 9)  # 下巴
    # 头发
    for i in range(3):
        pygame.draw.line(surf, skin_dark, (hx - 1 + i * 4, hy - 14), (hx - 3 + i * 5, hy - 21), 3)
    # 眼睛
    pygame.draw.circle(surf, (44, 46, 38), (int(hx - 6), int(hy - 3)), 3)
    pygame.draw.circle(surf, (44, 46, 38), (int(hx + 5), int(hy - 4)), 2)
    pygame.draw.circle(surf, C.WHITE, (int(hx - 7), int(hy - 4)), 1)
    # 嘴
    pygame.draw.rect(surf, (52, 40, 32), (hx - 12, hy + 6, 15, 5), border_radius=2)
    pygame.draw.rect(surf, (226, 226, 206), (hx - 10, hy + 6, 3, 3))
    pygame.draw.rect(surf, (226, 226, 206), (hx - 4, hy + 6, 3, 3))

    # 头饰
    if kind == "cone":
        cone = [(hx - 18, hy - 12), (hx + 16, hy - 12), (hx - 1, hy - 40)]
        pygame.draw.polygon(surf, _with_flash((214, 120, 48), flash), cone)
        pygame.draw.polygon(surf, (160, 82, 30), cone, 2)
        pygame.draw.line(surf, (176, 94, 34), (hx - 12, hy - 20), (hx + 10, hy - 20), 3)
        pygame.draw.rect(surf, (176, 94, 34), (hx - 19, hy - 15, 36, 5), border_radius=2)
    elif kind == "bucket":
        rect = pygame.Rect(hx - 17, hy - 34, 34, 24)
        pygame.draw.rect(surf, _with_flash((152, 154, 158), flash), rect, border_radius=4)
        pygame.draw.rect(surf, (108, 110, 116), rect, 2, border_radius=4)
        pygame.draw.ellipse(surf, (176, 178, 182), (hx - 17, hy - 38, 34, 10))
        pygame.draw.line(surf, (122, 124, 130), (hx - 12, hy - 30), (hx - 12, hy - 12), 2)
    elif kind == "flag":
        pygame.draw.line(surf, (150, 150, 150), (x - 34, y + 8), (x - 34, y - 50), 3)
        pygame.draw.polygon(surf, (206, 58, 52), [(x - 32, y - 50), (x - 2, y - 44), (x - 32, y - 30)])
        pygame.draw.polygon(surf, (160, 30, 28), [(x - 32, y - 50), (x - 2, y - 44), (x - 32, y - 30)], 2)

    # 血条
    if hp_ratio < 0.999:
        bar = pygame.Rect(x - 19, max(C.BOARD_Y + 2, y - 74), 38, 5)
        pygame.draw.rect(surf, (74, 38, 34), bar, border_radius=2)
        fill = bar.copy()
        fill.width = max(1, int(bar.width * max(0.0, hp_ratio)))
        color = C.HP_GREEN if hp_ratio > 0.5 else (C.GOLD if hp_ratio > 0.25 else C.HP_RED)
        pygame.draw.rect(surf, color, fill, border_radius=2)

    if slow:
        pygame.draw.circle(surf, (196, 236, 250), (int(x + 18), int(y - 58)), 4)
        pygame.draw.circle(surf, (120, 190, 226), (int(x + 18), int(y - 58)), 4, 1)


# ---------------- 割草机 ----------------
def draw_mower(surf, x, y, running=False, t=0.0):
    body = pygame.Rect(x - 20, y - 16, 40, 22)
    pygame.draw.rect(surf, (186, 46, 40), body, border_radius=6)
    pygame.draw.rect(surf, (140, 30, 26), body, 2, border_radius=6)
    pygame.draw.rect(surf, (220, 84, 70), (x - 16, y - 12, 32, 7), border_radius=3)
    # 轮子
    for wx in (x - 13, x + 13):
        pygame.draw.circle(surf, (46, 46, 52), (int(wx), int(y + 8)), 7)
        pygame.draw.circle(surf, (96, 96, 106), (int(wx), int(y + 8)), 3)
    # 刀刃
    spin = t * 24 if running else 0
    for i in range(3):
        a = spin + i * math.pi / 3
        pygame.draw.line(
            surf, (206, 208, 214),
            (x + 14, y + 2), (x + 14 + math.cos(a) * 12, y + 2 + math.sin(a) * 8), 3,
        )
    pygame.draw.circle(surf, (160, 162, 170), (int(x + 14), int(y + 2)), 3)


# ---------------- 背景 ----------------
def make_background() -> pygame.Surface:
    surf = pygame.Surface((C.SCREEN_W, C.SCREEN_H))
    surf.fill(C.GROUND_DARK)

    # 草坪外框
    frame = pygame.Rect(C.BOARD_X - 12, C.BOARD_Y - 12, C.BOARD_W + 24, C.BOARD_H + 24)
    pygame.draw.rect(surf, C.LAWN_EDGE, frame, border_radius=12)

    # 棋盘格草地
    for r in range(C.ROWS):
        for c in range(C.COLS):
            color = C.LAWN_LIGHT if (r + c) % 2 == 0 else C.LAWN_DARK
            rect = (C.BOARD_X + c * C.CELL_W, C.BOARD_Y + r * C.CELL_H, C.CELL_W, C.CELL_H)
            pygame.draw.rect(surf, color, rect)

    # 细网格线
    for c in range(C.COLS + 1):
        x = C.BOARD_X + c * C.CELL_W
        pygame.draw.line(surf, (92, 158, 58), (x, C.BOARD_Y), (x, C.BOARD_BOTTOM), 1)
    for r in range(C.ROWS + 1):
        y = C.BOARD_Y + r * C.CELL_H
        pygame.draw.line(surf, (92, 158, 58), (C.BOARD_X, y), (C.BOARD_RIGHT, y), 1)

    # 草丛装饰
    rnd = random.Random(11)
    for _ in range(180):
        gx = rnd.uniform(C.BOARD_X + 6, C.BOARD_RIGHT - 6)
        gy = rnd.uniform(C.BOARD_Y + 6, C.BOARD_BOTTOM - 4)
        color = (108, 178, 66) if rnd.random() < 0.5 else (98, 164, 58)
        for k in (-3, 0, 3):
            pygame.draw.line(surf, color, (gx + k, gy), (gx + k * 1.4, gy - rnd.uniform(4, 8)), 1)

    # 房屋
    _draw_house(surf)

    # 右侧场地
    pygame.draw.rect(surf, (60, 100, 50), (C.BOARD_RIGHT + 12, C.BOARD_Y - 12,
                                            C.SCREEN_W - C.BOARD_RIGHT - 12, C.BOARD_H + 24))
    for i in range(9):
        y = C.BOARD_Y + i * 70
        pygame.draw.line(surf, (66, 108, 54), (C.BOARD_RIGHT + 20, y),
                         (C.SCREEN_W, y + 24), 2)
    # 右侧栅栏
    for i in range(6):
        fx = C.SCREEN_W - 6 - i * 18
        pygame.draw.line(surf, (120, 100, 70), (fx, C.BOARD_Y - 6), (fx, C.BOARD_BOTTOM + 6), 5)

    # 上下边缘
    pygame.draw.rect(surf, (46, 80, 42), (0, C.BOARD_BOTTOM + 12, C.SCREEN_W, C.SCREEN_H - C.BOARD_BOTTOM - 12))
    pygame.draw.rect(surf, (46, 80, 42), (0, C.HUD_H, C.SCREEN_W, C.BOARD_Y - 12 - C.HUD_H))
    pygame.draw.line(surf, (72, 116, 58), (0, C.HUD_H), (C.SCREEN_W, C.HUD_H), 3)
    return surf


def _draw_house(surf):
    top = C.BOARD_Y - 12
    height = C.BOARD_H + 24
    pygame.draw.rect(surf, (224, 206, 172), (0, top, 148, height))
    # 屋檐
    pygame.draw.rect(surf, (156, 74, 54), (0, top, 148, 26))
    for i in range(0, 148, 24):
        pygame.draw.line(surf, (132, 58, 42), (i, top), (i + 12, top + 26), 2)
    pygame.draw.rect(surf, (120, 54, 40), (0, top + 26, 148, 5))

    # 窗户
    for row in (1, 3):
        wy = C.lane_center(row) - 26
        rect = pygame.Rect(94, wy, 44, 50)
        pygame.draw.rect(surf, (122, 88, 54), rect.inflate(8, 8), border_radius=4)
        pygame.draw.rect(surf, (246, 238, 212), rect, border_radius=3)
        pygame.draw.line(surf, (186, 170, 140), (rect.centerx, rect.top), (rect.centerx, rect.bottom), 2)
        pygame.draw.line(surf, (186, 170, 140), (rect.left, rect.centery), (rect.right, rect.centery), 2)
        pygame.draw.rect(surf, (150, 116, 74), rect, 2, border_radius=3)

    # 门
    door = pygame.Rect(18, C.BOARD_BOTTOM - 96, 66, 108)
    pygame.draw.rect(surf, (128, 82, 52), door, border_top_left_radius=30, border_top_right_radius=30)
    pygame.draw.rect(surf, (100, 62, 38), door, 3, border_top_left_radius=30, border_top_right_radius=30)
    pygame.draw.rect(surf, (168, 118, 78), door.inflate(-16, -22), border_top_left_radius=22,
                     border_top_right_radius=22)
    pygame.draw.circle(surf, (232, 196, 88), (72, door.centery + 12), 4)

    # 门前小路
    path = pygame.Rect(148, top, C.BOARD_X - 12 - 148, height)
    pygame.draw.rect(surf, (168, 162, 148), path)
    for i in range(9):
        y = top + i * 64
        pygame.draw.line(surf, (150, 144, 130), (path.left, y), (path.right, y + 12), 2)
    pygame.draw.rect(surf, (120, 116, 104), path, 2)


# ---------------- 预览图 ----------------
_previews: dict[tuple[str, float, bool], pygame.Surface] = {}


def plant_sprite(kind: str, scale: float = 0.62, shadow: bool = True) -> pygame.Surface:
    """返回缩放后的植物贴图，用于卡片与半透明预览。"""
    key = (kind, scale, shadow)
    img = _previews.get(key)
    if img is None:
        base = pygame.Surface((C.CELL_W, C.CELL_H), pygame.SRCALPHA)
        draw_plant(base, kind, C.CELL_W / 2, C.CELL_H / 2, t=0.0, shadow=shadow)
        img = pygame.transform.smoothscale(base, (int(C.CELL_W * scale), int(C.CELL_H * scale)))
        _previews[key] = img
    return img


def plant_preview(kind: str, scale: float = 0.62) -> pygame.Surface:
    return plant_sprite(kind, scale)
