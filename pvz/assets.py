"""程序化绘制：字体、大肥鱼、僵尸、阳光、割草机与草坪背景。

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


def draw_bubble(surf, x, y, t=0.0, snow=False):
    """发射物：普通泡泡或冰霜泡泡（绘制在豌豆实体的位置上）。"""
    if snow:
        edge, fill, shine = (110, 188, 232), (208, 242, 255), (252, 254, 255)
    else:
        edge, fill, shine = (77, 107, 254), (176, 200, 255), (246, 250, 255)
    r = 8
    pygame.draw.circle(surf, fill, (int(x), int(y)), r)
    pygame.draw.circle(surf, edge, (int(x), int(y)), r, 2)
    pygame.draw.circle(surf, shine, (int(x - 2), int(y - 2)), 3)
    for i in range(2):
        a = t * 5.0 + i * math.pi
        pygame.draw.circle(surf, fill,
                           (int(x - 9 + math.cos(a) * 2), int(y + 2 + math.sin(a) * 3)), 2 if i == 0 else 1)
    if snow:
        pygame.draw.line(surf, shine, (int(x), int(y) - 4), (int(x), int(y) + 4), 1)
        pygame.draw.line(surf, shine, (int(x) - 4, int(y)), (int(x) + 4, int(y)), 1)


# ---------------- 植物：DeepSeek 大肥鱼 ----------------
# 六种植物共用同一只蓝色大肥鱼的角色设定，通过不同姿势区分功能。
FISH_BLUE = (77, 107, 254)
FISH_BLUE_DARK = (44, 62, 178)
FISH_BLUE_LIGHT = (132, 156, 255)
FISH_BELLY = (238, 245, 255)
FISH_ICE = (180, 238, 255)
FISH_ICE_DARK = (92, 168, 212)
FISH_ICE_LIGHT = (232, 250, 255)
FISH_ICE_BELLY = (244, 251, 255)
FISH_RED = (236, 92, 82)
FISH_RED_DARK = (168, 46, 54)
FISH_RED_LIGHT = (255, 150, 128)
FISH_RED_BELLY = (255, 216, 200)
INK = (28, 36, 66)
BLUSH = (255, 164, 176)


def draw_plant(surf, kind: str, cx: float, cy: float, t: float = 0.0,
               hp_ratio: float = 1.0, flash: float = 0.0, shadow: bool = True):
    if shadow:
        _shadow(surf, cx, cy + 44, 29, 7)
    if kind == "sunflower":
        _draw_sunfish(surf, cx, cy, t, flash)
    elif kind == "peashooter":
        _draw_bubblefish(surf, cx, cy, t, flash)
    elif kind == "snowpea":
        _draw_bubblefish(surf, cx, cy, t, flash, snow=True)
    elif kind == "repeater":
        _draw_bubblefish(surf, cx, cy, t, flash, double=True)
    elif kind == "wallnut":
        _draw_puffyfish(surf, cx, cy, t, hp_ratio, flash)
    elif kind == "cherrybomb":
        _draw_pufferbomb(surf, cx, cy, t, flash)


def draw_fish_icon(surf, cx, cy, r: float = 10.0) -> None:
    """窗口图标用的简化鱼头。"""
    tail = [(cx - r * 0.7, cy), (cx - r * 1.45, cy - r * 0.7), (cx - r * 1.45, cy + r * 0.7)]
    pygame.draw.polygon(surf, FISH_BLUE_DARK, tail)
    pygame.draw.circle(surf, FISH_BLUE_DARK, (int(cx), int(cy)), int(r))
    pygame.draw.circle(surf, FISH_BLUE, (int(cx), int(cy)), int(r - 2))
    pygame.draw.circle(surf, FISH_BELLY, (int(cx + r * 0.18), int(cy + r * 0.38)), int(r * 0.5))
    pygame.draw.circle(surf, C.WHITE, (int(cx + r * 0.3), int(cy - r * 0.25)), max(2, int(r * 0.28)))
    pygame.draw.circle(surf, INK, (int(cx + r * 0.36), int(cy - r * 0.25)), max(1, int(r * 0.15)))


def _rot(pts, cx, cy, angle):
    if not angle:
        return pts
    ca, sa = math.cos(angle), math.sin(angle)
    out = []
    for x, y in pts:
        dx, dy = x - cx, y - cy
        out.append((cx + dx * ca - dy * sa, cy + dx * sa + dy * ca))
    return out


def _fish_tail(surf, x, y, t, color, dark, size=1.0, angle=0.0, phase=0.0):
    wobble = math.sin(t * 4.0 + phase) * 5.0 * size
    outer = [
        (x, y),
        (x - 20 * size, y - 15 * size + wobble),
        (x - 12 * size, y),
        (x - 20 * size, y + 15 * size + wobble),
    ]
    inner = [
        (x, y),
        (x - 15 * size, y - 10 * size + wobble),
        (x - 9 * size, y),
        (x - 15 * size, y + 10 * size + wobble),
    ]
    pygame.draw.polygon(surf, dark, _rot(outer, x, y, angle))
    pygame.draw.polygon(surf, color, _rot(inner, x, y, angle))


def _fish_fin(surf, x, y, angle, length, width, color, dark):
    nx, ny = -math.sin(angle), math.cos(angle)
    tip = (x + math.cos(angle) * length, y + math.sin(angle) * length)
    outer = [(x + nx * width, y + ny * width), tip, (x - nx * width, y - ny * width)]
    inner = [
        (x + nx * width * 0.55, y + ny * width * 0.55),
        (x + math.cos(angle) * length * 0.85, y + math.sin(angle) * length * 0.85),
        (x - nx * width * 0.55, y - ny * width * 0.55),
    ]
    pygame.draw.polygon(surf, dark, outer)
    pygame.draw.polygon(surf, color, inner)


def _fish_body(surf, cx, cy, rx, ry, body, belly, dark, light, flash, angle=0.0):
    body = _with_flash(body, flash)
    belly = _with_flash(belly, flash)
    dark = _with_flash(dark, flash)
    light = _with_flash(light, flash)
    pygame.draw.polygon(surf, dark, _ellipse_points(cx, cy, rx, ry, angle))
    pygame.draw.polygon(surf, body, _ellipse_points(cx, cy, rx - 2, ry - 2, angle))
    bx = cx - math.sin(angle) * ry * 0.20
    by = cy + math.cos(angle) * ry * 0.34
    pygame.draw.polygon(surf, belly, _ellipse_points(bx, by, rx * 0.70, ry * 0.55, angle))
    pygame.draw.circle(surf, light, (int(cx - rx * 0.36), int(cy - ry * 0.42)), max(3, int(rx * 0.18)))
    pygame.draw.circle(surf, C.WHITE,
                       (int(cx - rx * 0.42), int(cy - ry * 0.50)), max(1, int(rx * 0.09)))


def _fish_eye(surf, x, y, r=5.0, pupil=(1.5, 0.0), closed=False):
    if closed:
        pygame.draw.lines(surf, INK, False,
                          [(x - r, y), (x - r * 0.4, y + r * 0.45),
                           (x + r * 0.4, y + r * 0.45), (x + r, y)], 2)
        return
    pygame.draw.circle(surf, C.WHITE, (int(x), int(y)), int(r))
    pygame.draw.circle(surf, INK, (int(x + pupil[0]), int(y + pupil[1])), max(2, int(r * 0.55)))
    pygame.draw.circle(surf, C.WHITE,
                       (int(x + pupil[0] - r * 0.2), int(y + pupil[1] - r * 0.25)),
                       max(1, int(r * 0.2)))


def _fish_smile(surf, x, y, w=12, depth=3.5):
    pygame.draw.lines(surf, INK, False, [(x - w / 2, y), (x, y + depth), (x + w / 2, y)], 2)


def _fish_mouth(surf, x, y, r, dark, flash):
    pygame.draw.circle(surf, _with_flash(dark, flash), (int(x), int(y)), int(r))
    pygame.draw.circle(surf, _with_flash((24, 30, 58), flash), (int(x), int(y)), max(2, int(r * 0.62)))


def _bubble_ring(surf, x, y, r, edge, fill):
    pygame.draw.circle(surf, fill, (int(x), int(y)), int(r))
    pygame.draw.circle(surf, edge, (int(x), int(y)), int(r), 2)
    pygame.draw.circle(surf, C.WHITE,
                       (int(x - r * 0.35), int(y - r * 0.4)), max(1, int(r * 0.28)))


def _draw_sunfish(surf, cx, cy, t, flash):
    """向日葵姿势：立在尾巴上，头顶太阳。"""
    body = _with_flash(FISH_BLUE, flash)
    dark = _with_flash(FISH_BLUE_DARK, flash)
    bob = math.sin(t * 1.7) * 1.6
    by = cy + 6 + bob

    _fish_tail(surf, cx, by + 25, t, body, dark, size=0.95, angle=-math.pi / 2)
    _fish_fin(surf, cx - 22, by - 2, math.pi * 0.86, 13, 6, body, dark)
    _fish_fin(surf, cx + 22, by - 2, math.pi * 0.14, 13, 6, body, dark)
    _fish_body(surf, cx, by, 24, 29, FISH_BLUE, FISH_BELLY, FISH_BLUE_DARK,
               FISH_BLUE_LIGHT, flash)

    _fish_eye(surf, cx - 8, by - 8, 5, (-1.0, 0.5))
    _fish_eye(surf, cx + 8, by - 8, 5, (-1.0, 0.5))
    _fish_smile(surf, cx, by + 5, 12, 3)
    for side in (-1, 1):
        pygame.draw.circle(surf, _with_flash(BLUSH, flash),
                           (int(cx + side * 14), int(by + 1)), 4)

    sun_y = cy - 36 + bob * 0.4
    draw_sun_icon(surf, cx, sun_y, t * 0.8, 12)
    for i in range(3):
        a = t * 1.4 + i * 2.1
        sx = cx + math.cos(a) * 20
        sy = by - 30 + math.sin(a) * 6
        pygame.draw.circle(surf, (255, 236, 150), (int(sx), int(sy)), 2)


def _draw_bubblefish(surf, cx, cy, t, flash, snow=False, double=False):
    """射手姿势：横向悬浮，鼓起腮帮喷射泡泡。"""
    if snow:
        body, dark, light, belly = FISH_ICE, FISH_ICE_DARK, FISH_ICE_LIGHT, FISH_ICE_BELLY
    else:
        body, dark, light, belly = FISH_BLUE, FISH_BLUE_DARK, FISH_BLUE_LIGHT, FISH_BELLY
    body = _with_flash(body, flash)
    dark = _with_flash(dark, flash)
    light = _with_flash(light, flash)
    edge = FISH_ICE_DARK if snow else FISH_BLUE
    fill = FISH_ICE_LIGHT if snow else (176, 200, 255)

    bob = math.sin(t * (7.0 if snow else 1.9)) * (0.7 if snow else 1.3)
    bx, by = cx - 3, cy + 5 + bob

    _fish_tail(surf, bx - 25, by + 2, t, body, dark, size=0.85)
    _fish_fin(surf, bx - 6, by - 19, -math.pi / 2, 13, 6, body, dark)
    _fish_fin(surf, bx - 2, by + 20, math.pi / 2 + 0.25, 10, 5, body, dark)
    _fish_body(surf, bx, by, 27, 23, body, belly, dark, light, flash, angle=-0.07)

    _fish_eye(surf, bx + 8, by - 6, 5.5, (2.0, 0.0))
    pygame.draw.line(surf, INK, (bx + 3, by - 14), (bx + 13, by - 12), 2)

    if double:
        for my in (by - 1, by + 15):
            _fish_mouth(surf, bx + 22, my, 6, dark, flash)
            _bubble_ring(surf, bx + 30, my, 3.4 + math.sin(t * 6 + my) * 0.8, edge, fill)
    else:
        _fish_mouth(surf, bx + 22, by + 7, 7, dark, flash)
        _bubble_ring(surf, bx + 31, by + 7, 5.0 + 1.2 * math.sin(t * 5), edge, fill)

    if snow:
        for i, ox in enumerate((-6, 2, 10)):
            h = 9 if i == 1 else 5
            pygame.draw.polygon(surf, _with_flash((230, 250, 255), flash),
                                [(bx + ox - 3, by - 21), (bx + ox, by - 21 - h), (bx + ox + 3, by - 21)])
        for i in range(3):
            a = t * 2 + i * 2.1
            px = bx + 35 + math.cos(a) * 4
            py = by + 7 + math.sin(a) * 8
            pygame.draw.circle(surf, (238, 252, 255), (int(px), int(py)), 2)
    else:
        pygame.draw.circle(surf, (196, 216, 255),
                           (int(bx - 4 + math.sin(t * 2) * 3), int(by - 28)), 2)


def _draw_puffyfish(surf, cx, cy, t, hp_ratio, flash):
    """坚果墙姿势：把自己吹成圆球，鼓着腮帮挡在僵尸面前。"""
    body = _with_flash(FISH_BLUE, flash)
    dark = _with_flash(FISH_BLUE_DARK, flash)
    light = _with_flash(FISH_BLUE_LIGHT, flash)
    bob = math.sin(t * 1.5) * 1.0
    bx, by = cx, cy + 7 + bob

    _fish_tail(surf, bx - 31, by + 4, t, body, dark, size=0.7)
    for side in (-1, 1):
        _fish_fin(surf, bx + side * 26, by + 14, math.pi / 2 + side * 0.35,
                  9, 5, body, dark)
    _fish_body(surf, bx, by, 34, 32, FISH_BLUE, FISH_BELLY, FISH_BLUE_DARK,
               FISH_BLUE_LIGHT, flash)

    for side in (-1, 1):
        pygame.draw.circle(surf, _with_flash((214, 228, 255), flash),
                           (int(bx + side * 17), int(by + 12)), 9)
        pygame.draw.circle(surf, _with_flash(BLUSH, flash),
                           (int(bx + side * 17), int(by + 12)), 5)

    _fish_eye(surf, bx - 9, by - 7, 6, (0, 1.2))
    _fish_eye(surf, bx + 9, by - 7, 6, (0, 1.2))
    pygame.draw.lines(surf, INK, False, [(bx - 6, by + 5), (bx, by + 2), (bx + 6, by + 5)], 2)

    if hp_ratio < 0.66:
        pygame.draw.lines(surf, dark, False,
                          [(bx - 28, by - 17), (bx - 20, by - 4), (bx - 26, by + 9)], 2)
    if hp_ratio < 0.33:
        pygame.draw.lines(surf, dark, False,
                          [(bx + 22, by - 20), (bx + 27, by - 7), (bx + 20, by + 6)], 2)
        pygame.draw.lines(surf, dark, False,
                          [(bx - 6, by + 24), (bx + 2, by + 15), (bx + 9, by + 21)], 2)
        pygame.draw.circle(surf, light, (int(bx - 24), int(by - 13)), 2)


def _draw_pufferbomb(surf, cx, cy, t, flash):
    """樱桃炸弹姿势：气成河豚，引信滋滋作响。"""
    body = _with_flash(FISH_RED, flash)
    dark = _with_flash(FISH_RED_DARK, flash)
    pulse = 1.0 + 0.05 * math.sin(t * 11.0)
    bx, by = cx, cy + 7

    for i in range(12):
        a = i * math.pi / 6 + t * 0.25
        x0 = bx + math.cos(a) * 27 * pulse
        y0 = by + math.sin(a) * 27 * pulse
        x1 = bx + math.cos(a) * 37 * pulse
        y1 = by + math.sin(a) * 37 * pulse
        px, py = -math.sin(a) * 4, math.cos(a) * 4
        pygame.draw.polygon(surf, _with_flash((255, 168, 84), flash),
                            [(x0 + px, y0 + py), (x1, y1), (x0 - px, y0 - py)])

    _fish_tail(surf, bx - 26, by + 4, t, body, dark, size=0.7)
    _fish_body(surf, bx, by, 29 * pulse, 29 * pulse, FISH_RED, FISH_RED_BELLY,
               FISH_RED_DARK, FISH_RED_LIGHT, flash)

    _fish_eye(surf, bx - 10, by - 6, 6, (1.2, 0.5))
    _fish_eye(surf, bx + 10, by - 6, 6, (-1.2, 0.5))
    pygame.draw.line(surf, INK, (bx - 18, by - 15), (bx - 4, by - 11), 2)
    pygame.draw.line(surf, INK, (bx + 18, by - 15), (bx + 4, by - 11), 2)
    pygame.draw.circle(surf, dark, (int(bx), int(by + 9)), 5)
    pygame.draw.circle(surf, _with_flash((90, 20, 28), flash), (int(bx), int(by + 9)), 3)

    pygame.draw.lines(surf, (120, 96, 76), False,
                      [(bx + 2, by - 28), (bx + 9, by - 36), (bx + 5, by - 43)], 3)
    spark = 0.5 + 0.5 * math.sin(t * 14)
    pygame.draw.circle(surf, (255, 236, 140), (int(bx + 5), int(by - 45)), 4 + int(spark * 2))
    pygame.draw.circle(surf, (255, 148, 56), (int(bx + 5), int(by - 45)), 2)
    pygame.draw.circle(surf, (255, 120, 80), (int(bx), int(by)), int(34 * pulse), 1)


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
    """返回缩放后的大肥鱼贴图，用于卡片与半透明预览。"""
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
