"""程序化 2.5D 绘制：字体、原版经典植物、西装僵尸、阳光、能量豆、割草机与前院庭院场景。

游戏不依赖任何外部美术资源，所有图形都由 pygame 多层光影图元与 2x 超采样实时/缓存绘制。
"""

from __future__ import annotations

from collections import OrderedDict
from functools import lru_cache
import math
import os
import random

import pygame

from . import config as C


# ---------------- 抗锯齿绘制层 ----------------
class _Draw:
    """`pygame.draw` 的超采样薄封装。

    平时原样转发；在 `_ssaa` 里把所有坐标与线宽放大到高分辨率缓冲上绘制，
    再通过 `smoothscale` 双线性缩小回目标画布，获得柔和抗锯齿边缘与细腻体积光影。
    """

    def __init__(self) -> None:
        self.active = False
        self.s = 1.0
        self.ox = 0.0
        self.oy = 0.0

    def begin(self, s: float, ox: float, oy: float) -> None:
        self.active, self.s, self.ox, self.oy = True, s, ox, oy

    def end(self) -> None:
        self.active, self.s, self.ox, self.oy = False, 1.0, 0.0, 0.0

    def _pt(self, p):
        return ((p[0] - self.ox) * self.s, (p[1] - self.oy) * self.s)

    def _w(self, w):
        return max(1, int(round(w * self.s))) if w else 0

    def _rect(self, r):
        x, y, w, h = r
        return ((x - self.ox) * self.s, (y - self.oy) * self.s, w * self.s, h * self.s)

    def _kw(self, kw):
        return {k: (int(round(v * self.s)) if v > 0 else v) for k, v in kw.items()}

    def circle(self, surf, color, center, radius, width=0, **kw):
        if not self.active:
            return pygame.draw.circle(surf, color, center, max(1, radius), width, **kw)
        return pygame.draw.circle(surf, color, self._pt(center), max(1, radius * self.s),
                                  self._w(width), **self._kw(kw))

    def polygon(self, surf, color, points, width=0):
        if not self.active:
            return pygame.draw.polygon(surf, color, points, width)
        return pygame.draw.polygon(surf, color, [self._pt(p) for p in points], self._w(width))

    def line(self, surf, color, a, b, width=1):
        if not self.active:
            return pygame.draw.line(surf, color, a, b, width)
        return pygame.draw.line(surf, color, self._pt(a), self._pt(b), self._w(width))

    def lines(self, surf, color, closed, points, width=1):
        if not self.active:
            return pygame.draw.lines(surf, color, closed, points, width)
        return pygame.draw.lines(surf, color, closed, [self._pt(p) for p in points], self._w(width))

    def rect(self, surf, color, rect, width=0, **kw):
        if not self.active:
            return pygame.draw.rect(surf, color, rect, width, **kw)
        return pygame.draw.rect(surf, color, self._rect(rect), self._w(width), **self._kw(kw))

    def ellipse(self, surf, color, rect, width=0):
        if not self.active:
            return pygame.draw.ellipse(surf, color, rect, width)
        return pygame.draw.ellipse(surf, color, self._rect(rect), self._w(width))


_pd = _Draw()
SSAA = 2
_frame_cache: OrderedDict[tuple, pygame.Surface] = OrderedDict()


def _ssaa(surf, ax, ay, left, right, up, down, fn, *args, size=1.0, bg=(56, 92, 40),
          cache_key=None, **kw):
    """把 `fn(tmp, *args)` 以 2x 超采样绘制后缩小贴到 `surf`，支持量化帧缓存。"""
    if _pd.active:
        return fn(surf, *args, **kw)
    dest = (int(round(ax - left * size)), int(round(ay - up * size)))
    if cache_key is not None:
        cached = _frame_cache.get(cache_key)
        if cached is not None:
            _frame_cache.move_to_end(cache_key)
            surf.blit(cached, dest)
            return
    out_w = max(1, int((left + right) * size))
    out_h = max(1, int((up + down) * size))
    s = SSAA * size
    tmp = pygame.Surface((int(out_w * SSAA), int(out_h * SSAA)), pygame.SRCALPHA)
    tmp.fill((*bg, 0))
    _pd.begin(s, ax - left, ay - up)
    try:
        fn(tmp, *args, **kw)
    finally:
        _pd.end()
    small = pygame.transform.smoothscale(tmp, (out_w, out_h))
    if cache_key is not None:
        if len(_frame_cache) >= 1200:
            _frame_cache.popitem(last=False)
        _frame_cache[cache_key] = small
    surf.blit(small, dest)


# ---------------- 字体 ----------------
_FONT_CANDIDATES = (
    "/System/Library/Fonts/PingFang.ttc",
    "/System/Library/Fonts/STHeiti Medium.ttc",
    "/System/Library/Fonts/Hiragino Sans GB.ttc",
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
    outline: tuple[int, tuple[int, int, int]] | None = None,
) -> pygame.Rect:
    f = font(size, bold)
    img = f.render(content, True, color)
    rect = img.get_rect(**{anchor: (int(pos[0]), int(pos[1]))})
    if shadow is not None:
        dx, dy, scolor = shadow
        simg = f.render(content, True, scolor)
        surf.blit(simg, rect.move(dx, dy))
    if outline is not None:
        ow, ocolor = outline
        oimg = f.render(content, True, ocolor)
        for ox in (-ow, 0, ow):
            for oy in (-ow, 0, ow):
                if ox or oy:
                    surf.blit(oimg, rect.move(ox, oy))
    surf.blit(img, rect)
    return rect


# ---------------- 2.5D 颜色与立体着色原语 ----------------
def _mix(a, b, k: float):
    k = max(0.0, min(1.0, k))
    return (
        int(a[0] + (b[0] - a[0]) * k),
        int(a[1] + (b[1] - a[1]) * k),
        int(a[2] + (b[2] - a[2]) * k),
    )


def _with_flash(color, flash: float):
    if flash <= 0:
        return color
    return _mix(color[:3], C.WHITE, min(1.0, flash) * 0.52)


def _rot(pts, cx: float, cy: float, angle: float):
    if not angle:
        return pts
    ca, sa = math.cos(angle), math.sin(angle)
    out = []
    for x, y in pts:
        dx, dy = x - cx, y - cy
        out.append((cx + dx * ca - dy * sa, cy + dx * sa + dy * ca))
    return out


def _ellipse_points(cx: float, cy: float, rx: float, ry: float, angle: float = 0.0, n: int = 22):
    ca, sa = math.cos(angle), math.sin(angle)
    pts = []
    for i in range(n):
        th = 2 * math.pi * i / n
        x, y = rx * math.cos(th), ry * math.sin(th)
        pts.append((cx + x * ca - y * sa, cy + x * sa + y * ca))
    return pts


def _vgrad(surf: pygame.Surface, rect, top_c, bot_c):
    """快速平滑纵向渐变填充。"""
    x, y, w, h = rect
    if w <= 0 or h <= 0:
        return
    g = pygame.Surface((2, 2))
    g.set_at((0, 0), top_c)
    g.set_at((1, 0), top_c)
    g.set_at((0, 1), bot_c)
    g.set_at((1, 1), bot_c)
    surf.blit(pygame.transform.smoothscale(g, (int(w), int(h))), (int(x), int(y)))


def _hgrad(surf: pygame.Surface, rect, left_c, right_c):
    x, y, w, h = rect
    if w <= 0 or h <= 0:
        return
    g = pygame.Surface((2, 2))
    g.set_at((0, 0), left_c)
    g.set_at((0, 1), left_c)
    g.set_at((1, 0), right_c)
    g.set_at((1, 1), right_c)
    surf.blit(pygame.transform.smoothscale(g, (int(w), int(h))), (int(x), int(y)))


def _ground_shadow(surf, cx: float, cy: float, rx: float = 28.0, ry: float = 8.5):
    # Large soft cast shadow and a darker contact patch under the feet.
    for i in range(9):
        scale = 1.32 - i * 0.105
        _pd.ellipse(surf, (15, 24, 38, 9 + i * 13),
                    (cx + scale * 5 - rx * scale, cy - ry * scale, 2 * rx * scale, 2 * ry * scale))


@lru_cache(maxsize=768)
def _oval_texture(rx, ry, base, dark, light, outline, border, angle, spec):
    """Render a local material once. The highlight stays at upper left as the part turns."""
    w, h = rx + border, ry + border
    img = pygame.Surface((2 * w, 2 * h), pygame.SRCALPHA)
    if border:
        pygame.draw.ellipse(img, outline, img.get_rect())
    ca, sa = math.cos(angle), math.sin(angle)
    ux, uy = -0.34 * ca - 0.41 * sa, 0.34 * sa - 0.41 * ca
    # Bounce light along the silhouette, then shadow, midtone and the key light.
    rim = _mix(dark, light, 0.35)
    deep = _mix(dark, (38, 21, 74), 0.09)
    stops = ((0, rim), (0.1, deep), (0.36, base), (0.85, light), (1, light))
    steps = min(36, max(8, max(rx, ry)))
    index = 1
    for i in range(steps):
        k = i / steps
        if k > stops[index][0]:
            index += 1
        a, c0 = stops[index - 1]
        b, c1 = stops[index]
        dx, dy = max(1, round(rx * (1-k))), max(1, round(ry * (1-k)))
        x = w + round(rx * ux * k)
        y = h + round(ry * uy * k)
        pygame.draw.ellipse(img, _mix(c0, c1, (k-a)/(b-a)), (x-dx, y-dy, 2*dx, 2*dy))
    if spec:
        glare = _mix(light, C.WHITE, 0.83)
        gx, gy = w + ux * rx, h + uy * ry
        pygame.draw.ellipse(img, glare, (gx - rx*.2, gy - ry*.12, rx*.4, ry*.24))
        if min(rx, ry) >= 24:
            pygame.draw.circle(img, glare, (gx + rx*.26, gy + ry*.13), min(rx, ry)*.065)
    return pygame.transform.rotate(img, -math.degrees(angle)) if angle else img


def _shaded_oval(surf, cx: float, cy: float, rx: float, ry: float,
                 base, dark, light, outline, angle: float = 0.0,
                 flash: float = 0.0, spec: bool = True, outline_w: float = 2.1):
    s = _pd.s
    colors = [_with_flash(c, flash) for c in (base, dark, light, outline)]
    img = _oval_texture(max(1, round(rx*s)), max(1, round(ry*s)), *colors,
                        round(outline_w*s), round(angle*64)/64, spec and min(rx, ry) >= 6)
    x, y = _pd._pt((cx, cy))
    surf.blit(img, (round(x) - img.get_width()//2, round(y) - img.get_height()//2))


def _shaded_capsule(surf, p0, p1, r0: float, r1: float, base, dark, light, outline, flash: float = 0.0):
    """两端圆润、左上受光的锥形立体圆柱段（用于植物茎秆、僵尸四肢、木棒）。"""
    base = _with_flash(base, flash)
    dark = _with_flash(dark, flash)
    light = _with_flash(light, flash)
    outline = _with_flash(outline, flash)

    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    dist = math.hypot(dx, dy)
    if dist < 0.5:
        _shaded_oval(surf, p0[0], p0[1], r0, r0, base, dark, light, outline, flash=flash, spec=False)
        return
    ux, uy = dx / dist, dy / dist
    nx, ny = -uy, ux
    # 让法线指向左上方受光侧
    if nx * (-0.55) + ny * (-0.83) < 0:
        nx, ny = -nx, -ny

    def _tube(off_n: float, s0: float, s1: float):
        a0 = (p0[0] + nx * (off_n + s0), p0[1] + ny * (off_n + s0))
        b0 = (p0[0] + nx * (off_n - s0), p0[1] + ny * (off_n - s0))
        a1 = (p1[0] + nx * (off_n + s1), p1[1] + ny * (off_n + s1))
        b1 = (p1[0] + nx * (off_n - s1), p1[1] + ny * (off_n - s1))
        return [a0, a1, b1, b0]

    ow = 1.9
    _pd.circle(surf, outline, p0, r0 + ow)
    _pd.circle(surf, outline, p1, r1 + ow)
    _pd.polygon(surf, outline, _tube(0, r0 + ow, r1 + ow))

    _pd.circle(surf, dark, p0, r0)
    _pd.circle(surf, dark, p1, r1)
    _pd.polygon(surf, dark, _tube(0, r0, r1))

    _pd.circle(surf, base, (p0[0] + nx * r0 * 0.14, p0[1] + ny * r0 * 0.14), r0 * 0.84)
    _pd.circle(surf, base, (p1[0] + nx * r1 * 0.14, p1[1] + ny * r1 * 0.14), r1 * 0.84)
    _pd.polygon(surf, base, _tube(r0 * 0.14, r0 * 0.82, r1 * 0.82))

    _pd.polygon(surf, light, _tube(r0 * 0.40, max(1.0, r0 * 0.30), max(0.8, r1 * 0.30)))


def _plump_leaf(surf, x: float, y: float, angle: float, length: float, width: float,
                base=(84, 178, 42), dark=(42, 112, 20), light=(156, 228, 84),
                outline=(22, 62, 12), flash: float = 0.0, curl: float = 0.16):
    """原版 PvZ 饱满尖叶：上下双色叶片 + 叶脉高光 + 深绿描边。"""
    base = _with_flash(base, flash)
    dark = _with_flash(dark, flash)
    light = _with_flash(light, flash)
    outline = _with_flash(outline, flash)

    ca, sa = math.cos(angle), math.sin(angle)
    nx, ny = -sa, ca
    steps = 10
    upper, lower, spine = [], [], []
    for i in range(steps + 1):
        u = i / steps
        bend = math.sin(u * math.pi) * curl * width + (u ** 2) * curl * width * 0.8
        prof = math.sin(math.pi * (u ** 0.72)) * (1.0 - 0.05 * u)
        hw = width * 0.5 * prof
        px = x + ca * (length * u) + nx * bend
        py = y + sa * (length * u) + ny * bend
        spine.append((px, py))
        upper.append((px - nx * hw, py - ny * hw))
        lower.append((px + nx * hw, py + ny * hw))

    full = upper + list(reversed(lower))
    _pd.polygon(surf, outline, full)
    _pd.polygon(surf, outline, full, 3)
    # 上半叶亮，下半叶暗，形成立体折面感
    _pd.polygon(surf, dark, spine + list(reversed(lower)))
    _pd.polygon(surf, base, upper + list(reversed(spine)))
    # 叶面高光带 + 中央叶脉
    hi_band = [
        (_mix_pt(upper[i], spine[i], 0.45)) for i in range(1, steps - 1)
    ] + [spine[i] for i in range(steps - 2, 0, -1)]
    if len(hi_band) >= 3:
        _pd.polygon(surf, _mix(base, light, 0.55), hi_band)
    _pd.lines(surf, light, False, spine[:-1], 2)


def _mix_pt(a, b, k: float):
    return (a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k)


def _leaf_rosette(surf, cx: float, cy: float, scale: float = 1.0, flash: float = 0.0,
                  base=(84, 178, 42), dark=(42, 112, 20), light=(160, 232, 86),
                  outline=(22, 62, 12)):
    """植物底部的经典四片托叶莲座。"""
    # 后排两片略深
    b_base = _mix(base, dark, 0.28)
    b_light = _mix(light, base, 0.35)
    _plump_leaf(surf, cx - 2 * scale, cy - 1 * scale, -2.48, 33 * scale, 18 * scale,
                b_base, dark, b_light, outline, flash, curl=-0.12)
    _plump_leaf(surf, cx + 2 * scale, cy - 1 * scale, -0.66, 33 * scale, 18 * scale,
                b_base, dark, b_light, outline, flash, curl=0.12)
    # 前排两片舒展鲜亮
    _plump_leaf(surf, cx - 3 * scale, cy + 2 * scale, 3.01, 32 * scale, 19.5 * scale,
                base, dark, light, outline, flash, curl=0.15)
    _plump_leaf(surf, cx + 3 * scale, cy + 2 * scale, 0.13, 32 * scale, 19.5 * scale,
                base, dark, light, outline, flash, curl=-0.15)


def _cartoon_eye(surf, x: float, y: float, rx: float, ry: float,
                 px: float = 1.0, py: float = 0.0,
                 sclera=(255, 255, 252), pupil=(20, 24, 18),
                 outline=(28, 32, 22), flash: float = 0.0):
    sclera = _with_flash(sclera, flash)
    outline = _with_flash(outline, flash)
    _pd.polygon(surf, outline, _ellipse_points(x, y, rx + 1.5, ry + 1.5, n=16))
    _pd.polygon(surf, _mix(sclera, (186, 198, 210), 0.35), _ellipse_points(x, y, rx, ry, n=16))
    _pd.polygon(surf, sclera, _ellipse_points(x - rx * 0.06, y - ry * 0.08, rx * 0.90, ry * 0.88, n=16))
    prx, pry = max(1.6, rx * 0.54), max(1.8, ry * 0.58)
    _pd.polygon(surf, pupil, _ellipse_points(x + px, y + py, prx, pry, n=14))
    _pd.circle(surf, C.WHITE, (x + px - prx * 0.32, y + py - pry * 0.34), max(1.1, prx * 0.36))
    if prx > 2.6:
        _pd.circle(surf, (230, 240, 255), (x + px + prx * 0.26, y + py + pry * 0.30), max(0.8, prx * 0.18))


# ---------------- 阳光与豌豆发射物 ----------------
def draw_sun_icon(surf, cx, cy, t=0.0, radius=22.0, scale=1.0):
    r = radius * scale
    ext = r * 1.9 + 4
    tq = int((t % 6.283) * 14)
    _ssaa(surf, cx, cy, ext, ext, ext, ext, _sun_body, cx, cy, tq / 14.0, r,
          bg=(255, 208, 56), cache_key=("sun", round(r, 1), tq))


def _sun_body(surf, cx, cy, t, r):
    # 柔和金色外辉光
    for m, alpha in ((1.72, 18), (1.42, 36)):
        _pd.circle(surf, (255, 224, 92, alpha), (cx, cy), r * m)

    # 原版双层花瓣状日冕（外层琥珀橙 + 内层明黄波浪瓣）
    pts_outer = []
    n = 12
    for i in range(n * 2):
        a = t * 0.55 + i * math.pi / n
        rad = r * (1.44 if i % 2 == 0 else 1.06)
        pts_outer.append((cx + math.cos(a) * rad, cy + math.sin(a) * rad))
    _pd.polygon(surf, (196, 108, 12), pts_outer)
    _pd.polygon(surf, (255, 168, 24), [(cx + (px - cx) * 0.93, cy + (py - cy) * 0.93) for px, py in pts_outer])

    pts_inner = []
    for i in range(n * 2):
        a = -t * 0.35 + (i + 0.5) * math.pi / n
        rad = r * (1.24 if i % 2 == 0 else 0.96)
        pts_inner.append((cx + math.cos(a) * rad, cy + math.sin(a) * rad))
    _pd.polygon(surf, (255, 212, 48), pts_inner)

    # 立体球面日核
    _shaded_oval(surf, cx, cy, r * 0.88, r * 0.88,
                 base=(255, 222, 58), dark=(236, 162, 20),
                 light=(255, 248, 168), outline=(188, 108, 14), outline_w=1.6)


def draw_bubble(surf, x, y, t=0.0, snow=False, source=None):
    """发射物绘制：原版饱满豌豆弹 / 寒冰晶刺豌豆（保留函数名兼容旧接口）。"""
    if source == "repeater":
        for dy in (-4, 4):
            pygame.draw.line(surf, (255, 239, 116), (x - 29, y + dy), (x - 5, y + dy), 2)
    elif source == "threepeater":
        for sign in (-1, 1):
            pygame.draw.polygon(surf, (160, 247, 213),
                                [(x - 4, y), (x - 22, y + sign * 11), (x - 15, y)])
    tq = int((t % 6.283) * 16)
    _ssaa(surf, x, y, 22, 16, 16, 16, _pea_body, x, y, tq / 16.0, snow,
          bg=(96, 196, 240) if snow else (106, 202, 44), cache_key=("pea", snow, tq))


draw_pea = draw_bubble


def _pea_body(surf, x, y, t, snow):
    if snow:
        # 冰晶拖尾与寒冰豌豆
        for i in range(3):
            ox = x - 11 - i * 4.5
            oy = y + math.sin(t * 9 + i * 1.8) * 2.2
            s = 3.6 - i * 0.8
            _pd.polygon(surf, (196, 242, 255, 190 - i * 45),
                        [(ox - s, oy), (ox, oy - s * 0.8), (ox + s, oy), (ox, oy + s * 0.8)])
        _shaded_oval(surf, x, y, 9.2, 8.8,
                     base=(98, 204, 248), dark=(38, 124, 186),
                     light=(224, 250, 255), outline=(22, 74, 122), outline_w=1.8)
        # 冰棱尖角
        for a in (2.6, -2.6, 3.14):
            _pd.polygon(surf, (226, 250, 255),
                        [(x + math.cos(a) * 6, y + math.sin(a) * 5 - 2),
                         (x + math.cos(a) * 12, y + math.sin(a) * 7),
                         (x + math.cos(a) * 6, y + math.sin(a) * 5 + 2)])
    else:
        # 飞行气流残影 + 饱满立体绿豌豆
        _pd.ellipse(surf, (162, 238, 92, 110), (x - 18, y - 4, 14, 8))
        _shaded_oval(surf, x, y, 9.2, 8.8,
                     base=(114, 210, 46), dark=(52, 132, 20),
                     light=(204, 252, 118), outline=(24, 70, 12), outline_w=1.8)


# ---------------- 十种原版经典植物 ----------------
def draw_plant(surf, kind: str, cx: float, cy: float, t: float = 0.0,
               hp_ratio: float = 1.0, flash: float = 0.0, shadow: bool = True,
               aux: float = 0.0, kick: float = 0.0, size: float = 1.0):
    """aux：土豆地雷=破土装填进度(0~1)，大嘴花=咀嚼中(>0)。"""
    ck = None
    if flash <= 0.01 and not kick:
        if kind in C.GARDEN_COLORS:
            # All garden parts repeat after 1/3 turn, including symmetric blades.
            tq = round(t * 108 / math.tau) % 36
            t = tq * math.tau / 108
        else:
            tq = int((t % math.tau) * 18)
            t = tq / 18.0
        hp_tier = 3 if hp_ratio > 1 else (2 if hp_ratio >= 0.66 else int(hp_ratio >= 0.33))
        aux_tier = 10 if aux >= 1.0 else int(aux * 8)
        ck = ("plant", kind, tq, hp_tier, shadow, aux_tier, size)
    _ssaa(surf, cx, cy, 58, 60, 68, 62, _plant_body, kind, cx, cy, t, hp_ratio, flash,
          shadow, aux, kick, size=size, bg=(64, 128, 36), cache_key=ck)


def _plant_body(surf, kind, cx, cy, t, hp_ratio, flash, shadow, aux, kick):
    if shadow and kind not in C.WATER_PLANTS:
        rx = 31 if kind in ("wallnut", "cherrybomb", "threepeater") else 27
        _ground_shadow(surf, cx, cy + 39, rx, 8.5)
    if kind in ("briar", "quake", "moss", "watchvine", "anchor", "shellroot", "chomper"):
        cx += 6 * kick
    elif kind not in ("peashooter", "repeater", "threepeater", "snowpea"):
        cy -= 5 * kick
    if kind in C.GARDEN or kind in C.NIGHT_PLANTS:
        return _draw_garden(surf, kind, cx, cy, t, flash)
    elif kind == "lilypad":
        _draw_lilypad(surf, cx, cy, t, flash)
    elif kind in ("sparkreed", "shellroot"):
        _draw_aquatic(surf, kind, cx, cy, t, flash)
    elif kind == "sunflower":
        _draw_sunflower(surf, cx, cy, t, flash)
    elif kind == "peashooter":
        _draw_peashooter(surf, cx, cy, t, flash, "pea", kick)
    elif kind == "snowpea":
        _draw_peashooter(surf, cx, cy, t, flash, "snow", kick)
    elif kind == "repeater":
        _draw_peashooter(surf, cx, cy, t, flash, "repeater", kick)
    elif kind == "threepeater":
        _draw_threepeater(surf, cx, cy, t, flash, kick)
    elif kind == "wallnut":
        _draw_wallnut(surf, cx, cy, t, hp_ratio, flash)
    elif kind == "cherrybomb":
        _draw_cherrybomb(surf, cx, cy, t, flash)
    elif kind == "mine":
        _draw_potatomine(surf, cx, cy, t, flash, aux)
    elif kind == "chomper":
        _draw_chomper(surf, cx, cy, t, flash, aux)
    elif kind == "jalapeno":
        _draw_jalapeno(surf, cx, cy, t, flash)
    _plant_details(surf, cx, cy, kind, t, hp_ratio, aux)


def _pin(surf, x, y, radius, tint):
    _pd.circle(surf, tint, (x, y), radius)


def _stroke(surf, x1, y1, x2, y2, tint, width):
    _pd.line(surf, tint, (x1, y1), (x2, y2), width)


def _plant_details(surf, x, y, kind, t, hp, aux):
    ice = (172, 242, 255)
    gold = (255, 207, 63)
    ink = (41, 30, 55)
    if kind == "wallnut":
        cy = y+7+math.sin(t*1.7)
        for s in (-1, 1):
            _stroke(surf, x+14*s, cy-25, x+18*s, cy-19, (249, 188, 93), 2)
            _stroke(surf, x+18*s, cy+20, x+13*s, cy+24, (105, 58, 26), 1.5)
        if hp > 1:
            _stroke(surf, x-25, cy-17, x+24, cy-17, ink, 12)
            _stroke(surf, x-24, cy-17, x+23, cy-17, (134, 194, 219), 9)
            _stroke(surf, x-24, cy-20, x+23, cy-20, ice, 2)
            for i in range(-2, 3):
                _pin(surf, x+10*i, cy-17, 2.6, ink)
                _pin(surf, x+10*i, cy-17, 1.5, gold)
        elif hp < 0.33:
            _stroke(surf, x+10, cy-29, x+14, cy-18, (255, 216, 150), 5)
            _stroke(surf, x+14, cy-18, x+21, cy-14, (255, 216, 150), 5)
            _pin(surf, x-20, cy-6, 3, ice)
    elif kind in ("cherrybomb", "jalapeno"):
        fx = x+2 if kind == "cherrybomb" else x+11
        fy = y-32 if kind == "cherrybomb" else y-42
        for i in range(7):
            a = i*math.tau/7 + t*3
            r = 11+4*math.sin(13*t+i)
            _stroke(surf, fx, fy, fx+r*math.sin(a), fy+r*math.cos(a), (255, 135, 23), 3)
            _stroke(surf, fx, fy, fx+r*0.7*math.sin(a), fy+r*0.7*math.cos(a), gold, 2)
        _pin(surf, fx, fy, 3.6, (255, 253, 213))
    elif kind == "lilypad":
        for i in range(3):
            px = x-22+14*i
            py = y+24+8*math.sin(1.9*t+i)
            _pin(surf, px, py, 3.6, (25, 109, 89))
            _pin(surf, px, py-1, 2.7, (120, 238, 197))
            _pin(surf, px-1, py-2, 1.3, (236, 255, 232))
    elif kind == "sparkreed":
        for s in (-1, 1):
            k = s*math.sin(6*t)
            _stroke(surf, x+12*s, y+11, x+30*s, y-11, ink, 6)
            _stroke(surf, x+12*s, y+11, x+30*s, y-11, (34, 186, 162), 3)
            _pin(surf, x+30*s, y-11, 6, ink)
            _pin(surf, x+30*s, y-11, 4.3, gold)
            _stroke(surf, x+30*s, y-16, x+24*s, y-25+k, ice, 2)
            _stroke(surf, x+24*s, y-25+k, x+31*s, y-32, ice, 2)
    elif kind == "shellroot":
        for i in range(-2, 3):
            px = x+i*13
            py = y-19+5*i*i
            _pin(surf, px, py, 4, (93, 52, 125))
            metal = gold if hp > 1 else ice
            _pin(surf, px-0.5, py-0.5, 3, metal)
        _stroke(surf, x-5, y+16, x+5, y+16, ink, 2)
    elif kind == "mine" and aux >= 1:
        for s in (-1, 1):
            _stroke(surf, x+s*12, y-21, x+s*18, y-16, gold, 3)
            _stroke(surf, x+s*12, y-30, x+s*17, y-34, gold, 3)
    elif kind == "chomper":
        dy = 0 if aux > 0 else -5
        for i in range(3):
            _pin(surf, x-4+i*7, y-21+dy-2*i, 3-i*0.4, (254, 179, 214))


def draw_window_icon(surf, cx, cy, r: float = 11.0) -> None:
    """窗口/程序栏小向日葵图标。"""
    _ssaa(surf, cx, cy, r * 1.6, r * 1.6, r * 1.6, r * 1.6, _icon_sunflower, cx, cy, r, bg=(120, 74, 24))


draw_fish_icon = draw_window_icon


def _icon_sunflower(surf, cx, cy, r):
    for i in range(10):
        a = i * math.pi / 5
        px, py = cx + math.cos(a) * r * 0.95, cy + math.sin(a) * r * 0.95
        _shaded_oval(surf, px, py, r * 0.36, r * 0.24, (255, 208, 36), (224, 140, 16),
                     (255, 244, 136), (120, 62, 10), angle=a, spec=False, outline_w=1.2)
    _shaded_oval(surf, cx, cy, r * 0.68, r * 0.64, (144, 80, 34), (96, 48, 18),
                 (192, 120, 56), (58, 28, 10), spec=False, outline_w=1.3)
    _pd.circle(surf, (20, 18, 14), (cx - r * 0.22, cy - r * 0.1), max(1.2, r * 0.12))
    _pd.circle(surf, (20, 18, 14), (cx + r * 0.22, cy - r * 0.1), max(1.2, r * 0.12))
    _pd.lines(surf, (46, 22, 10), False,
              [(cx - r * 0.24, cy + r * 0.18), (cx, cy + r * 0.30), (cx + r * 0.24, cy + r * 0.18)], 2)


def _draw_sunflower(surf, cx, cy, t, flash):
    """原版向日葵：四叶托座 + 摇曳绿茎 + 双层立体金黄花瓣 + 暖棕笑脸花盘。"""
    sway = math.sin(t * 2.3) * 3.6
    bob = math.cos(t * 4.6) * 1.3
    _leaf_rosette(surf, cx, cy + 32, 0.94, flash)

    hx, hy = cx + sway, cy - 11 + bob
    mid = (cx - 3 + sway * 0.35, cy + 16)
    # 茎与茎上小叶
    _plump_leaf(surf, mid[0] - 1, mid[1] + 3, -2.55, 19, 9.5, flash=flash, curl=-0.15)
    _plump_leaf(surf, mid[0] + 2, mid[1] + 1, -0.55, 19, 9.5, flash=flash, curl=0.15)
    _shaded_capsule(surf, (cx, cy + 34), mid, 5.2, 4.6,
                    (78, 170, 38), (38, 104, 18), (152, 224, 80), (22, 60, 12), flash)
    _shaded_capsule(surf, mid, (hx, hy + 14), 4.6, 4.2,
                    (86, 180, 42), (42, 110, 20), (160, 232, 86), (22, 60, 12), flash)

    # 后层琥珀橙花瓣 + 前层金黄立体花瓣
    n_petals = 12
    for layer in (0, 1):
        for i in range(n_petals):
            a = (i + (0.5 if layer == 0 else 0.0)) * 2 * math.pi / n_petals + sway * 0.015
            dist = 24.5 if layer == 0 else 25.0
            px = hx + math.cos(a) * dist
            py = hy + math.sin(a) * dist * 0.95
            if layer == 0:
                _shaded_oval(surf, px, py, 12.4, 6.8,
                             base=(240, 148, 22), dark=(196, 104, 12),
                             light=(255, 196, 68), outline=(112, 54, 8),
                             angle=a, flash=flash, spec=False, outline_w=1.6)
            else:
                _shaded_oval(surf, px, py, 12.7, 7.4,
                             base=(255, 208, 34), dark=(228, 146, 16),
                             light=(255, 246, 142), outline=(124, 62, 10),
                             angle=a, flash=flash, spec=False, outline_w=1.6)

    # 花盘外圈籽粒压边 + 暖褐巧克力立体花盘
    _shaded_oval(surf, hx, hy, 20.5, 19.2,
                 base=(188, 101, 31), dark=(124, 59, 22),
                 light=(248, 182, 83), outline=(58, 28, 10),
                 flash=flash, spec=False, outline_w=2.0)
    # 花盘边缘细微环纹点
    for i in range(12):
        a = i * math.pi / 6
        sx = hx + math.cos(a) * 15.8
        sy = hy + math.sin(a) * 14.6
        _pd.circle(surf, _with_flash((106, 54, 20), flash), (sx, sy), 1.3)

    # 大眼睛、暖橙腮红与标志性弯弯大笑脸
    for side in (-1, 1):
        ex = hx + side * 7.2
        ey = hy - 2.6
        _pd.polygon(surf, _with_flash((228, 122, 54), flash),
                    _ellipse_points(hx + side * 11.5, hy + 3.6, 3.8, 2.5, n=12))
        _pd.polygon(surf, (22, 18, 14), _ellipse_points(ex, ey, 3.4, 4.3, n=14))
        _pd.circle(surf, C.WHITE, (ex - 1.1, ey - 1.4), 1.4)
        _pd.circle(surf, (240, 224, 196), (ex + 0.9, ey + 1.3), 0.7)

    smile = [
        (hx - 9.5, hy + 4.8), (hx - 6.0, hy + 8.6), (hx, hy + 10.2),
        (hx + 6.0, hy + 8.6), (hx + 9.5, hy + 4.8),
    ]
    _pd.lines(surf, _with_flash((48, 22, 10), flash), False, smile, 2.4)
    _pd.line(surf, _with_flash((48, 22, 10), flash), (hx - 10.8, hy + 3.8), (hx - 8.4, hy + 5.6), 2)
    _pd.line(surf, _with_flash((48, 22, 10), flash), (hx + 10.8, hy + 3.8), (hx + 8.4, hy + 5.6), 2)


def _peashooter_head(surf, hx: float, hy: float, scale: float, t: float, flash: float,
                     variant: str = "pea", tilt: float = 0.0):
    """复用型立体豌豆射手头部（普通 / 寒冰 / 双发 / 三线子头）。"""
    if variant == "snow":
        base, dark, light, out = (98, 202, 246), (42, 126, 184), (212, 248, 255), (22, 72, 114)
        bore = (18, 56, 88)
    elif variant == "repeater":
        base, dark, light, out = (88, 188, 38), (40, 114, 18), (182, 242, 98), (20, 62, 10)
        bore = (18, 46, 10)
    else:
        base, dark, light, out = (108, 206, 44), (48, 128, 20), (196, 248, 108), (24, 68, 12)
        bore = (20, 50, 12)

    ca, sa = math.cos(tilt), math.sin(tilt)

    def _tr_pt(dx: float, dy: float):
        return (hx + (dx * ca - dy * sa) * scale, hy + (dx * sa + dy * ca) * scale)

    # 后脑装饰：寒冰晶簇 / 双发双层怒叶 / 普通卷叶
    if variant == "snow":
        crystals = [
            [(-14, -8), (-33, -20), (-29, -8), (-18, -1)],
            [(-15, -2), (-36, -5), (-30, 5), (-16, 5)],
            [(-12, -13), (-25, -29), (-17, -25), (-9, -14)],
        ]
        for poly in crystals:
            pts = [_tr_pt(px, py) for px, py in poly]
            _pd.polygon(surf, _with_flash(out, flash), pts)
            _pd.polygon(surf, _with_flash((168, 234, 255), flash), pts)
            _pd.lines(surf, C.WHITE, False, [pts[0], pts[1], pts[2]], 1.5)
            _pd.polygon(surf, _with_flash(out, flash), pts, 2)
    elif variant == "repeater":
        _plump_leaf(surf, *_tr_pt(-14, -10), -2.52 + tilt, 24 * scale, 12 * scale,
                    (66, 158, 30), (32, 92, 14), (144, 218, 76), out, flash, curl=-0.22)
        _plump_leaf(surf, *_tr_pt(-16, -2), -2.98 + tilt, 25 * scale, 12 * scale,
                    base, dark, light, out, flash, curl=-0.18)
    else:
        _plump_leaf(surf, *_tr_pt(-15, -7), -2.68 + tilt, 23 * scale, 11.5 * scale,
                    base, dark, light, out, flash, curl=-0.24)

    # 颈部小托叶
    _plump_leaf(surf, *_tr_pt(-2, 16), 2.35 + tilt, 14 * scale, 8 * scale,
                base, dark, light, out, flash, curl=0.1)

    # 炮筒与主球头无缝融合：先统一画外轮廓，再铺立体明暗层，消除脸颊接缝黑线
    puff = math.sin(t * 4.2) * 1.2
    snout_base = _tr_pt(11, 1.0)
    snout_tip = _tr_pt(30.5 + puff, 2.0)
    lip_x, lip_y = _tr_pt(32.5 + puff, 2.2)

    out_c = _with_flash(out, flash)
    _pd.polygon(surf, out_c, _ellipse_points(hx, hy, (20.5 + 2.1) * scale, (19.2 + 2.1) * scale, tilt))
    _shaded_capsule(surf, snout_base, snout_tip, 10.2 * scale, 8.8 * scale,
                    base, dark, light, out, flash)
    _shaded_oval(surf, hx, hy, 20.5 * scale, 19.2 * scale,
                 base, dark, light, out, angle=tilt, flash=flash, outline_w=2.0)
    # 无缝过渡桥接块（无外框，盖掉球头右侧黑边）
    bridge = _tr_pt(17.5, 1.4)
    _pd.polygon(surf, _with_flash(dark, flash),
                _ellipse_points(bridge[0], bridge[1], 8.5 * scale, 8.6 * scale, tilt, n=16))
    _pd.polygon(surf, _with_flash(base, flash),
                _ellipse_points(bridge[0] - 0.6 * scale, bridge[1] - 0.8 * scale, 7.8 * scale, 7.4 * scale, tilt, n=16))
    _pd.polygon(surf, _with_flash(_mix(base, light, 0.45), flash),
                _ellipse_points(bridge[0] - 1.0 * scale, bridge[1] - 3.2 * scale, 6.2 * scale, 3.2 * scale, tilt, n=14))

    _shaded_oval(surf, lip_x, lip_y, 8.3 * scale, 13.6 * scale,
                 base, dark, light, out, angle=tilt, flash=flash, spec=True, outline_w=1.9)
    _pd.polygon(surf, _with_flash(bore, flash),
                _ellipse_points(lip_x + 1.2 * scale, lip_y, 4.6 * scale, 8.7 * scale, tilt, n=16))

    # 3/4 侧面双目
    e1 = _tr_pt(2.6, -5.8)
    e2 = _tr_pt(13.2, -5.4)
    _cartoon_eye(surf, e2[0], e2[1], 3.8 * scale, 5.2 * scale, 0.9 * scale, 0.0, outline=out, flash=flash)
    _cartoon_eye(surf, e1[0], e1[1], 4.9 * scale, 6.1 * scale, 1.2 * scale, 0.0, outline=out, flash=flash)

    if variant == "repeater":
        # 双发射手标志性的粗怒叶眉脊
        b0, b1, b2 = _tr_pt(-1, -12.5), _tr_pt(10.5, -8.2), _tr_pt(17.5, -11.8)
        _pd.lines(surf, _with_flash(out, flash), False, [b0, b1, b2], 5)
        _pd.lines(surf, _with_flash((58, 148, 26), flash), False, [b0, b1, b2], 2.6)
    elif variant == "snow":
        for i in range(3):
            a = t * 2.4 + i * 2.1
            fx, fy = lip_x + (8 + math.cos(a) * 4) * scale, lip_y + math.sin(a) * 8 * scale
            _pd.circle(surf, (232, 252, 255), (fx, fy), 1.8 * scale)


def _draw_peashooter(surf, cx, cy, t, flash, variant, kick):
    sway = math.sin(t * 2.6) * 2.8
    bob = math.cos(t * 5.2) * 1.4
    if variant == "snow":
        s_base, s_dark, s_light, s_out = (72, 168, 192), (34, 102, 132), (164, 232, 246), (20, 62, 86)
    else:
        s_base, s_dark, s_light, s_out = (80, 174, 38), (38, 106, 18), (154, 226, 82), (22, 60, 12)

    _leaf_rosette(surf, cx - 2, cy + 37, 1.02, flash, s_base, s_dark, s_light, s_out)
    hx, hy = cx - 5 + sway - 6*kick, cy - 12 + bob - 2*kick
    knee = (cx - 10 + sway * 0.4, cy + 16)
    _shaded_capsule(surf, (cx - 2, cy + 34), knee, 5.6, 5.0, s_base, s_dark, s_light, s_out, flash)
    _shaded_capsule(surf, knee, (hx - 2, hy + 15), 5.0, 4.6, s_base, s_dark, s_light, s_out, flash)
    _peashooter_head(surf, hx, hy, 1.0, t, flash, variant=variant)


def _draw_threepeater(surf, cx, cy, t, flash, kick):
    """原版三线射手：共享繁茂叶座，三根弯曲茎秆托起上中下三颗豌豆头。"""
    _leaf_rosette(surf, cx - 4, cy + 36, 1.04, flash)
    s_base, s_dark, s_light, s_out = (80, 174, 38), (38, 106, 18), (154, 226, 82), (22, 60, 12)

    recoil = 5 * kick
    heads = (
        (cx - 5 - recoil + math.sin(t * 2.5 + 1.1) * 2.4, cy - 28 + math.cos(t * 4.2) * 1.1, 0.72, -0.14),
        (cx + 6 - recoil + math.sin(t * 2.7) * 2.6, cy - 6 + math.cos(t * 4.8) * 1.2, 0.82, 0.0),
        (cx - 4 - recoil + math.sin(t * 2.4 + 2.3) * 2.4, cy + 16 + math.cos(t * 4.5 + 1.0) * 1.1, 0.74, 0.12),
    )
    root = (cx - 4, cy + 34)
    for idx, (hx, hy, sc, tilt) in enumerate(heads):
        ctrl = (cx - 14 + idx * 3, root[1] + (hy - root[1]) * 0.54)
        _shaded_capsule(surf, root, ctrl, 5.0, 4.2, s_base, s_dark, s_light, s_out, flash)
        _shaded_capsule(surf, ctrl, (hx - 3, hy + 12 * sc), 4.2, 3.8 * sc, s_base, s_dark, s_light, s_out, flash)
    for idx, (hx, hy, sc, tilt) in enumerate(heads):
        _peashooter_head(surf, hx, hy, sc, t + idx * 0.6, flash, variant="pea", tilt=tilt)


def _draw_wallnut(surf, cx, cy, t, hp_ratio, flash):
    """原版坚果墙：上窄下宽凹凸胡桃壳 + 大小不对称呆萌白眼 + 三阶段破损啃痕。"""
    bob = math.sin(t * 1.7) * 1.0
    bx, by = cx, cy + 7 + bob

    base = _with_flash((178, 120, 56), flash)
    dark = _with_flash((118, 72, 28), flash)
    light = _with_flash((228, 178, 108), flash)
    out = _with_flash((58, 32, 12), flash)

    def _nut_contour(rx: float, ry: float, ox: float = 0.0, oy: float = 0.0):
        pts = []
        n = 28
        for i in range(n):
            a = 2 * math.pi * i / n
            ca, sa = math.cos(a), math.sin(a)
            # 上窄下宽 + 胡桃自然微凸起伏
            taper = 0.87 if sa < 0 else (1.0 + 0.09 * sa)
            bump = 1.0 + 0.03 * math.cos(3 * a) + 0.02 * math.sin(5 * a)
            x = bx + ox + ca * rx * taper * bump
            y = by + oy + sa * ry * bump
            # 低血量时右上角被啃出缺口
            if hp_ratio < 0.33 and math.tau - 1.05 < a < math.tau - 0.25:
                x -= 6.5
                y += 4.5
            pts.append((x, y))
        return pts

    _pd.polygon(surf, out, _nut_contour(31.5, 36.5))
    _pd.polygon(surf, dark, _nut_contour(29.2, 34.2))
    _pd.polygon(surf, base, _nut_contour(26.8, 31.5, -1.6, -1.8))
    _pd.polygon(surf, _mix(base, light, 0.5), _nut_contour(19.5, 22.8, -4.8, -6.2))
    _pd.polygon(surf, light, _nut_contour(11.5, 13.0, -8.5, -12.5))

    # 胡桃纵向浅纹与果壳麻点
    _pd.lines(surf, dark, False, [(bx - 16, by - 22), (bx - 20, by - 4), (bx - 17, by + 18)], 1.6)
    _pd.lines(surf, dark, False, [(bx + 17, by - 19), (bx + 20, by - 2), (bx + 16, by + 19)], 1.6)
    for dx, dy in ((-18, 8), (19, 10), (-11, 24), (12, 23), (-6, -24)):
        _pd.circle(surf, dark, (bx + dx, by + dy), 1.5)

    # 受创裂纹与啃伤缺口内瓤
    if hp_ratio < 0.66:
        _pd.lines(surf, out, False, [(bx - 23, by - 16), (bx - 14, by - 8), (bx - 19, by + 3)], 2.2)
        _pd.lines(surf, light, False, [(bx - 22, by - 14), (bx - 13, by - 7)], 1.2)
    if hp_ratio < 0.33:
        bite = [(bx + 9, by - 31), (bx + 17, by - 23), (bx + 25, by - 18)]
        _pd.polygon(surf, _with_flash((232, 198, 140), flash),
                    [(bx + 8, by - 30), (bx + 15, by - 25), (bx + 24, by - 19), (bx + 18, by - 15)])
        _pd.lines(surf, out, False, bite, 2.4)
        _pd.lines(surf, out, False, [(bx + 14, by - 15), (bx + 9, by - 4), (bx + 15, by + 8)], 2.2)
        _pd.lines(surf, out, False, [(bx - 8, by + 28), (bx - 2, by + 18), (bx + 5, by + 23)], 2.0)

    # 原版标志性一大一小呆萌圆眼睛
    _cartoon_eye(surf, bx - 8.5, by - 5.0, 7.2, 8.2, 1.4, 0.4, outline=out, flash=flash)
    _cartoon_eye(surf, bx + 8.8, by - 4.0, 5.6, 6.6, 0.8, 0.4, outline=out, flash=flash)

    if hp_ratio >= 0.66:
        _pd.lines(surf, out, False, [(bx - 7, by + 11), (bx - 2, by + 14.5),
                                     (bx + 3, by + 14.5), (bx + 8, by + 11)], 2.3)
    elif hp_ratio >= 0.33:
        _pd.lines(surf, out, False, [(bx - 7, by + 13), (bx + 7, by + 12)], 2.3)
    else:
        _pd.lines(surf, out, False, [(bx - 8, by + 15), (bx - 3, by + 12),
                                     (bx + 2, by + 15), (bx + 7, by + 12.5)], 2.3)
        # 一滴坚强的冷汗
        _pd.polygon(surf, (168, 228, 255), [(bx - 21, by - 12), (bx - 24, by - 4), (bx - 18, by - 4)])


def _draw_cherrybomb(surf, cx, cy, t, flash):
    """原版樱桃炸弹：绿柄双分叉连着两颗表情暴躁抓狂的深红光泽大樱桃。"""
    pulse = 1.0 + 0.06 * math.sin(t * 14.0)
    lx, ly = cx - 16, cy + 15
    rx, ry = cx + 17, cy + 18
    top = (cx + 1, cy - 30)

    # 双分叉翠绿果梗 + 顶部小叶
    _plump_leaf(surf, top[0] + 1, top[1] + 2, -0.35, 22, 10.5, flash=flash, curl=0.18)
    _shaded_capsule(surf, (lx + 2, ly - 17 * pulse), top, 3.2, 3.6,
                    (86, 178, 40), (38, 104, 18), (156, 228, 82), (22, 58, 10), flash)
    _shaded_capsule(surf, (rx - 2, ry - 15 * pulse), top, 3.0, 3.4,
                    (86, 178, 40), (38, 104, 18), (156, 228, 82), (22, 58, 10), flash)

    # 右侧略小樱桃（狂暴瞪眼呲牙）
    r2 = 19.2 * pulse
    _shaded_oval(surf, rx, ry, r2, r2 * 0.96,
                 base=(216, 30, 38), dark=(132, 14, 22),
                 light=(255, 98, 98), outline=(68, 8, 14), flash=flash, outline_w=2.1)
    _cartoon_eye(surf, rx - 5.5, ry - 3.5, 4.6, 5.2, -0.6, 0.2,
                 sclera=(255, 246, 186), outline=(64, 10, 14), flash=flash)
    _cartoon_eye(surf, rx + 5.8, ry - 3.0, 3.4, 3.8, -0.4, 0.2,
                 sclera=(255, 246, 186), outline=(64, 10, 14), flash=flash)
    _pd.line(surf, (58, 8, 12), (rx - 10, ry - 10), (rx - 1, ry - 6), 2.5)
    _pd.line(surf, (58, 8, 12), (rx + 10, ry - 9), (rx + 2, ry - 6), 2.5)
    _pd.polygon(surf, (58, 8, 12), [(rx - 8, ry + 5), (rx + 8, ry + 4), (rx + 6, ry + 11), (rx - 6, ry + 11)])
    for gx in (-4, 0, 4):
        _pd.rect(surf, C.WHITE, (rx + gx - 1.5, ry + 5.5, 2.8, 4.2))

    # 左侧主樱桃（压在前面，凶狠怒目咬牙）
    r1 = 22.0 * pulse
    _shaded_oval(surf, lx, ly, r1, r1 * 0.96,
                 base=(226, 36, 44), dark=(140, 16, 24),
                 light=(255, 106, 102), outline=(68, 8, 14), flash=flash, outline_w=2.2)
    _cartoon_eye(surf, lx - 6.5, ly - 3.5, 4.4, 4.8, 1.0, 0.4,
                 sclera=(255, 246, 186), outline=(64, 10, 14), flash=flash)
    _cartoon_eye(surf, lx + 6.5, ly - 3.5, 4.8, 5.2, -0.6, 0.4,
                 sclera=(255, 246, 186), outline=(64, 10, 14), flash=flash)
    _pd.line(surf, (54, 8, 12), (lx - 13, ly - 11), (lx - 2, ly - 6), 3.0)
    _pd.line(surf, (54, 8, 12), (lx + 13, ly - 11), (lx + 2, ly - 6), 3.0)
    mouth = [(lx - 10, ly + 6), (lx + 10, ly + 5), (lx + 8, ly + 13), (lx - 8, ly + 13)]
    _pd.polygon(surf, (58, 8, 12), mouth)
    for gx in (-6, -2, 2, 6):
        _pd.rect(surf, C.WHITE, (lx + gx - 1.5, ly + 6.5, 2.8, 5.2))


def _draw_dirt_mound(surf, cx: float, cy: float, scale: float = 1.0, flash: float = 0.0):
    """土豆地雷脚下立体翻土堆。"""
    clods = ((-19, 3, 13, 8), (18, 3, 13, 8), (-9, 0, 14, 9.5), (9, 0, 14, 9.5), (0, 4, 16, 9))
    for dx, dy, rx, ry in clods:
        _shaded_oval(surf, cx + dx * scale, cy + dy * scale, rx * scale, ry * scale,
                     base=(134, 90, 48), dark=(84, 52, 26),
                     light=(178, 130, 78), outline=(48, 28, 14),
                     flash=flash, spec=False, outline_w=1.6)


def _draw_potatomine(surf, cx, cy, t, flash, arm):
    """原版土豆地雷：未装填时只露泥土与小天线，装填完毕蹦出龅牙麻点土豆与闪烁红灯。"""
    if arm < 1.0:
        _draw_dirt_mound(surf, cx, cy + 32, 1.06, flash)
        top_y = cy + 12 - arm * 8
        _shaded_capsule(surf, (cx, cy + 28), (cx, top_y), 2.8, 2.2,
                        (142, 148, 156), (78, 84, 92), (218, 224, 232), (38, 40, 46), flash)
        pulse = 0.5 + 0.5 * math.sin(t * (3.0 + arm * 8.0))
        bulb_c = _mix((138, 46, 38), (255, 164, 72), pulse)
        _shaded_oval(surf, cx, top_y - 3, 5.2, 5.2, bulb_c, (96, 26, 22),
                     (255, 224, 150), (48, 16, 14), flash=flash, outline_w=1.5)
        return

    bob = math.sin(t * 3.4) * 1.1
    px, py = cx, cy + 15 + bob
    # 天线 + 频闪红警报灯
    ant_top = (px, py - 37)
    _shaded_capsule(surf, (px, py - 18), ant_top, 2.8, 2.2,
                    (150, 156, 164), (82, 86, 94), (224, 228, 236), (38, 42, 48), flash)
    blink = math.sin(t * 10.0) > -0.15
    if blink:
        _pd.circle(surf, (255, 64, 54, 95), (ant_top[0], ant_top[1] - 4), 13)
    _shaded_oval(surf, ant_top[0], ant_top[1] - 4, 6.4, 6.4,
                 base=(250, 52, 42) if blink else (150, 32, 30),
                 dark=(136, 18, 20), light=(255, 196, 180),
                 outline=(58, 12, 14), flash=flash, outline_w=1.6)

    # 饱满立体麻点土豆身
    _shaded_oval(surf, px, py, 26.5, 21.5,
                 base=(196, 146, 84), dark=(132, 90, 44),
                 light=(238, 198, 134), outline=(62, 38, 16), flash=flash, outline_w=2.1)
    for sx, sy, sr in ((-16, -4, 2.2), (17, -2, 2.0), (-12, 8, 1.8), (15, 7, 2.3)):
        _pd.circle(surf, _with_flash((146, 100, 50), flash), (px + sx, py + sy), sr)

    # 宽距呆狠小眼 + 标志性两颗大门牙
    _cartoon_eye(surf, px - 9.5, py - 3.5, 4.8, 5.2, 1.0, 0.3, outline=(56, 34, 14), flash=flash)
    _cartoon_eye(surf, px + 9.5, py - 3.5, 4.8, 5.2, -1.0, 0.3, outline=(56, 34, 14), flash=flash)
    _pd.line(surf, (56, 34, 14), (px - 15, py - 10), (px - 4, py - 7), 2.5)
    _pd.line(surf, (56, 34, 14), (px + 15, py - 10), (px + 4, py - 7), 2.5)

    _pd.lines(surf, (56, 34, 14), False, [(px - 9, py + 6), (px, py + 4.5), (px + 9, py + 6)], 2.2)
    for tx in (-3.6, 3.2):
        tooth = pygame.Rect(px + tx - 2.8, py + 5.2, 5.6, 7.2)
        _pd.rect(surf, C.WHITE, tooth, border_radius=2)
        _pd.rect(surf, (56, 34, 14), tooth, 1.6, border_radius=2)

    # 前排翻土掩住土豆下半截
    _draw_dirt_mound(surf, cx, cy + 40, 1.04, flash)


def _draw_chomper(surf, cx, cy, t, flash, chew):
    """原版大嘴花：尖叶底座 + 弯曲粗绿茎 + 绿色萼片领 + 无眼紫斑食人花巨颚与白森森獠牙。"""
    _leaf_rosette(surf, cx - 5, cy + 35, 1.05, flash,
                  base=(66, 158, 34), dark=(30, 92, 16), light=(142, 218, 72), outline=(18, 52, 10))
    sway = math.sin(t * (2.2 if chew > 0 else 3.0)) * 2.2
    # S 形粗壮茎秆
    p0 = (cx - 6, cy + 34)
    p1 = (cx - 19, cy + 16)
    p2 = (cx - 7, cy - 6 + sway)
    _shaded_capsule(surf, p0, p1, 6.5, 5.8, (72, 166, 36), (34, 98, 16), (148, 222, 76), (20, 56, 10), flash)
    _shaded_capsule(surf, p1, p2, 5.8, 5.6, (78, 172, 40), (36, 102, 18), (154, 226, 80), (20, 56, 10), flash)

    hx, hy = p2[0] + 5, p2[1] - 4
    # 后脑深紫刺冠与绿色颚托萼片
    for sa_off in (-2.5, -2.95, 2.75):
        tip = (hx + math.cos(sa_off) * 28, hy + math.sin(sa_off) * 24)
        _pd.polygon(surf, (38, 14, 62),
                    [(hx - 8, hy - 8), tip, (hx - 8, hy + 6)])
        _pd.polygon(surf, _with_flash((96, 38, 146), flash),
                    [(hx - 8, hy - 6), (tip[0] + 2, tip[1] + 1), (hx - 8, hy + 4)])
    for la in (-2.3, 2.35, 3.05):
        _plump_leaf(surf, hx - 8, hy + 2, la, 19, 9.5,
                    (74, 168, 38), (34, 98, 16), (150, 224, 78), (20, 56, 10), flash)

    p_base, p_dark, p_light, p_out = (138, 62, 202), (82, 30, 132), (198, 134, 248), (40, 14, 66)
    open_ang = (0.05 + 0.05 * abs(math.sin(t * 7.8))) if chew > 0 else (0.52 + 0.09 * math.sin(t * 3.1))

    # 口腔深红内壁与卷曲粉舌
    up_tip = (hx + math.cos(-open_ang - 0.15) * 32, hy + math.sin(-open_ang - 0.15) * 30)
    lo_tip = (hx + math.cos(open_ang + 0.10) * 31, hy + math.sin(open_ang + 0.10) * 29)
    if chew <= 0:
        _pd.polygon(surf, _with_flash((104, 16, 38), flash), [(hx - 2, hy), up_tip, lo_tip])
        _pd.polygon(surf, _with_flash((168, 34, 64), flash),
                    [(hx + 2, hy), (up_tip[0] - 5, up_tip[1] + 4), (lo_tip[0] - 5, lo_tip[1] - 4)])
        # 灵动粉红长舌头
        tw = math.sin(t * 5.0) * 3.0
        tongue = [(hx + 3, hy + 2), (hx + 16, hy + 3 + tw * 0.5), (hx + 27, hy + tw)]
        _pd.lines(surf, (112, 22, 46), False, tongue, 7)
        _pd.lines(surf, _with_flash((238, 106, 138), flash), False, tongue, 4)

    # 下颚、上颚与后脑：先统一铺外描边，再铺立体紫球层，消除头内接缝黑线
    lo_cx, lo_cy, lo_ang = hx + 8, hy + 6 + open_ang * 10, open_ang * 0.75
    up_cx, up_cy, up_ang = hx + 7, hy - 6 - open_ang * 10, -open_ang * 0.85
    out_p = _with_flash(p_out, flash)
    _pd.polygon(surf, out_p, _ellipse_points(lo_cx, lo_cy, 24.2, 15.7, lo_ang))
    _pd.polygon(surf, out_p, _ellipse_points(up_cx, up_cy, 25.7, 17.2, up_ang))
    _pd.polygon(surf, out_p, _ellipse_points(hx - 3, hy, 18.7, 19.7))

    _shaded_oval(surf, lo_cx, lo_cy, 22, 13.5,
                 p_base, p_dark, p_light, p_out, angle=lo_ang, flash=flash, outline_w=0.0)
    _shaded_oval(surf, up_cx, up_cy, 23.5, 15.0,
                 p_base, p_dark, p_light, p_out, angle=up_ang, flash=flash, outline_w=0.0)
    _shaded_oval(surf, hx - 3, hy, 16.5, 17.5,
                 p_base, p_dark, p_light, p_out, flash=flash, spec=False, outline_w=0.0)
    for sx, sy, sr in ((-7, -6, 3.3), (3, -12 - open_ang * 7, 2.8), (-5, 7, 2.7), (7, 10 + open_ang * 6, 2.5)):
        _pd.circle(surf, _with_flash((76, 24, 120), flash), (hx + sx, hy + sy), sr)

    # 交错森白尖獠牙
    for i in range(4):
        k = (i + 0.7) / 4.4
        ux = hx + 2 + k * 25
        uy = hy - 2 - open_ang * (6 + k * 15)
        tooth_u = [(ux - 3.2, uy), (ux + 3.2, uy - 1), (ux + 0.6, uy + 7.5)]
        _pd.polygon(surf, C.WHITE, tooth_u)
        _pd.polygon(surf, p_out, tooth_u, 1.5)

        lx = hx + 4 + k * 23
        ly = hy + 2 + open_ang * (6 + k * 14)
        tooth_l = [(lx - 3.0, ly), (lx + 3.0, ly + 1), (lx + 0.5, ly - 7.0)]
        _pd.polygon(surf, C.WHITE, tooth_l)
        _pd.polygon(surf, p_out, tooth_l, 1.5)


def _draw_jalapeno(surf, cx, cy, t, flash):
    """原版火爆辣椒：上宽下尖弯钩红辣椒 + 翠绿五爪蒂帽与弯梗 + 暴怒充血巨眼咆哮。"""
    pulse = 1.0 + 0.05 * math.sin(t * 16.0)
    bx, by = cx + 2, cy + 4

    out = _with_flash((68, 10, 12), flash)
    dark = _with_flash((144, 16, 18), flash)
    base = _with_flash((224, 32, 24), flash)
    light = _with_flash((255, 116, 66), flash)

    # 用连续平滑曲线生成无缝锥形弯辣椒轮廓（宽肩 -> 收腰 -> 左弯尖椒尾）
    def _chili_poly(inset: float = 0.0, ox: float = 0.0, oy: float = 0.0, u_max: float = 1.0):
        left_pts, right_pts = [], []
        steps = 18
        for i in range(steps + 1):
            u = (i / steps) * u_max
            # 中心脊线：上半段挺拔，下半段向左自然弯钩
            sx = bx + 2 - (u ** 2.3) * 23 + ox
            sy = by - 25 * pulse + u * 64 * pulse + oy
            # 半径包络：顶部圆润饱满，向尖端平滑收尖
            if u < 0.16:
                rad = (0.55 + 0.45 * math.sin((u / 0.16) * math.pi * 0.5)) * 19.8 * pulse
            else:
                rad = ((1.0 - (u - 0.16) / 0.88) ** 0.85) * 19.8 * pulse
            rad = max(0.8, rad - inset)
            ang = 0.55 * (u ** 1.5)
            nx, ny = -math.cos(ang), -math.sin(ang)
            left_pts.append((sx + nx * rad, sy + ny * rad))
            right_pts.append((sx - nx * rad, sy - ny * rad))
        top_cap = (bx + 2 + ox, by - 28.5 * pulse + inset * 0.7 + oy)
        return [top_cap] + right_pts + list(reversed(left_pts))

    _pd.polygon(surf, out, _chili_poly(-2.2))
    _pd.polygon(surf, dark, _chili_poly(0.0))
    _pd.polygon(surf, base, _chili_poly(1.8, -1.2, -0.8))
    _pd.polygon(surf, _mix(base, light, 0.48), _chili_poly(6.8, -3.5, -2.0, u_max=0.82))
    _pd.lines(surf, _mix(light, C.WHITE, 0.62), False,
              [(bx - 10, by - 17), (bx - 11, by - 2), (bx - 13, by + 13), (bx - 17, by + 25)], 3.2)

    # 顶部五爪翠绿辣椒蒂帽与弯柄
    cap_y = by - 31 * pulse
    _shaded_capsule(surf, (bx + 1, cap_y), (bx + 9, cap_y - 14), 3.8, 2.8,
                    (82, 174, 38), (36, 102, 16), (154, 226, 80), (20, 56, 10), flash)
    for dx, ang in ((-12, 2.35), (-5, 1.85), (2, 1.55), (9, 1.25), (14, 0.80)):
        _plump_leaf(surf, bx + 1, cap_y + 2, ang, 13, 6.8, flash=flash, curl=0.05)

    # 暴走充血大小眼 + 怒吼喷火大嘴
    _cartoon_eye(surf, bx - 7.5, by - 11, 6.2, 6.8, 1.0, 0.4,
                 sclera=(255, 246, 190), pupil=(24, 14, 12), outline=out, flash=flash)
    _cartoon_eye(surf, bx + 7.5, by - 10.5, 5.0, 5.6, -0.8, 0.4,
                 sclera=(255, 246, 190), pupil=(24, 14, 12), outline=out, flash=flash)
    _pd.line(surf, out, (bx - 15, by - 19), (bx - 2, by - 14), 3.2)
    _pd.line(surf, out, (bx + 14, by - 18), (bx + 2, by - 14), 3.2)

    mouth = [(bx - 11, by + 2), (bx + 11, by + 1), (bx + 8, by + 14), (bx - 9, by + 14)]
    _pd.polygon(surf, out, mouth)
    _pd.polygon(surf, (255, 164, 34), [(bx - 8, by + 4), (bx + 8, by + 4), (bx + 6, by + 12), (bx - 6, by + 12)])
    for tx in (-6, -1, 4):
        _pd.polygon(surf, C.WHITE, [(bx + tx - 2, by + 2.5), (bx + tx + 2, by + 2.5), (bx + tx, by + 7)])


# ---------------- 攻击特效 ----------------
def beam(surf, x1, y1, x2, y2, tint, width):
    pygame.draw.line(surf, tint, (x1, y1), (x2, y2), width)


def ring(surf, x, y, w, h, tint, width):
    pygame.draw.ellipse(surf, tint, (x-w, y-h, 2*w, 2*h), width)


def orb(surf, x, y, r, tint):
    pygame.draw.circle(surf, (31, 43, 65), (x, y), r+1)
    pygame.draw.circle(surf, tint, (x, y), r)
    if r >= 5:
        pygame.draw.circle(surf, C.WHITE, (x-r*0.28, y-r*0.32), r*0.27)


def spark(surf, x, y, r, angle, tint):
    points = []
    for i in range(10):
        size = r if i % 2 == 0 else r*0.45
        a = angle + math.pi*i/5
        points.append((x + size*math.cos(a), y + size*math.sin(a)))
    pygame.draw.polygon(surf, tint, points)
    pygame.draw.polygon(surf, (38, 42, 77), points, 1)


def draw_flight(surf, kind, start, end, t):
    color = C.GARDEN_COLORS[kind]
    gold, ink = (255, 209, 93), (40, 31, 71)
    x = start[0] + (end[0]-start[0])*t
    y = start[1] + (end[1]-start[1])*t
    angle = math.atan2(end[1]-start[1], end[0]-start[0])
    if kind == "starfall":
        # Fixed impact warning, then a falling star.
        ring(surf, end[0], end[1]+24, 60, 13, color, 2)
        ring(surf, end[0], end[1]+24, 58*(1-t)+2, 8, C.WHITE, 1)
        x = end[0]+34*(1-t*t)
        y = end[1]-132*(1-t*t)
        beam(surf, x+7, y-35, x, y, color, 8)
        spark(surf, x, y, 13, 4*t, gold)
        return
    if kind == "eclipse":
        # A dark core and three pulses travelling back from the victim.
        ring(surf, end[0], end[1], 30-12*t, 34-14*t, color, 3)
        beam(surf, start[0], start[1], end[0], end[1], ink, 6)
        beam(surf, start[0], start[1], end[0], end[1], color, 2)
        orb(surf, start[0]+end[0]-x, start[1]+end[1]-y, 7, color)
        return
    if kind in ("pearl", "ember", "hammer", "comet", "medic", "acid"):
        y -= 4*t*(1-t)*min(90, 24+abs(end[0]-start[0])*0.13)
    if kind in ("firefly", "hive", "stardust", "twin"):
        y -= 17*math.sin(math.pi*t)
    if kind == "firefly" or kind == "hive":
        for s in (-1, 1):
            orb(surf, x-3, y+s*(6+3*math.sin(t*25)), 5, C.WHITE)
        orb(surf, x, y, 8, color)
        orb(surf, x+3, y-1, 3, ink)
        beam(surf, x-8, y, x-16, y+4, gold, 3)
    elif kind in ("stardust", "frostbell", "velvet"):
        spark(surf, x, y, 11, t*10, color)
        spark(surf, x, y, 6, t*10+0.5, C.WHITE)
    elif kind in ("needle", "coral", "fan"):
        dx = math.cos(angle)
        dy = math.sin(angle)
        beam(surf, x-22*dx, y-22*dy, x, y, ink, 7)
        beam(surf, x-21*dx, y-21*dy, x, y, color, 4)
        for s in (-1, 1):
            beam(surf, x-8*dx-s*6*dy, y-8*dy+s*6*dx, x, y, C.WHITE, 3)
    elif kind == "hammer":
        a = t*8
        beam(surf, x, y, x+18*math.sin(a), y+18*math.cos(a), ink, 6)
        beam(surf, x+11*math.cos(a), y-11*math.sin(a), x-11*math.cos(a), y+11*math.sin(a), gold, 13)
        orb(surf, x, y, 5, color)
    elif kind == "bubble" or kind == "pearl":
        ring(surf, x, y, 13, 13, color, 3)
        orb(surf, x-5, y-5, 3, C.WHITE)
        if kind == "pearl":
            orb(surf, x, y, 9, (249, 221, 255))
        else:
            ring(surf, x-14, y+9, 5, 5, color, 2)
    elif kind == "ember" or kind == "comet":
        for i in (3, 2, 1):
            orb(surf, x-i*8, y-i*3, 10-i*2, color)
        orb(surf, x, y, 11, gold)
    elif kind == "twin":
        orb(surf, x, y, 11, color)
        orb(surf, x+4, y-3, 8, ink)
    else:
        orb(surf, x, y, 8, color)
        if kind == "medic":
            beam(surf, x-5, y, x+5, y, ink, 3)
            beam(surf, x, y-5, x, y+5, ink, 3)
        elif kind == "acid":
            orb(surf, x-7, y-10, 4, color)
        else:
            spark(surf, x-7, y-6, 5, t*8, gold)


def draw_cast(surf, kind, start, ends, t, returning, boosted):
    color = C.GARDEN_COLORS[kind]
    gold, ink = (255, 209, 93), (40, 31, 71)
    x = start[0]
    y = start[1]
    tx = ends[0][0]
    ty = ends[0][1]
    if kind == "duskfern":
        reach = C.SCREEN_W-x-12 if boosted else min(C.SCREEN_W-x-12, C.CELL_W*4)
        for i in range(13):
            u = x-32+(reach+6)*(i+t)/13
            v = y+29+9*math.sin(3*i+6*t)
            ring(surf, u, v, 17+12*t, 7+t*5, color, 2)
            orb(surf, u+6, v-15-13*t, 2, C.WHITE)
        return
    if kind in ("glowlamp", "quake", "dreambell", "drum"):
        if kind == "glowlamp" or kind == "quake":
            tx = x
            ty = y
        r = 14+109*t
        ring(surf, tx, ty+8, r, r*0.84, color, 4)
        ring(surf, tx, ty+8, r*0.72, r*0.6, C.WHITE, 2)
        if kind == "dreambell":
            for i in range(3):
                spark(surf, tx+23*i-20, ty-17-28*t, 7, t+i, color)
        elif kind == "glowlamp":
            for i in range(8):
                a = i*math.pi/4
                beam(surf, x+r*math.cos(a), y+r*math.sin(a), x+0.48*r*math.cos(a), y+0.48*r*math.sin(a), gold, 3)
        return
    if kind == "prism":
        for s in (-1, 0, 1):
            beam(surf, x, y, C.SCREEN_W-6, y+s*9, color, 4)
        beam(surf, x, y, C.SCREEN_W-6, y, C.WHITE, 2)
        return
    if kind == "blade":
        progress = 1-t if returning else t
        tx = x+(ends[len(ends)-1][0]-x)*progress
        spark(surf, tx, y, 17, 13*t, color)
        ring(surf, tx, y, 20, 10, C.WHITE, 2)
        return
    for end in ends:
        tx = end[0]
        ty = end[1]
        if kind == "watchvine" or kind == "anchor":
            bend = y-36*math.sin(t*math.pi)
            mid = (x+tx)/2
            beam(surf, x, y, mid, bend, ink, 11)
            beam(surf, mid, bend, tx, ty, ink, 11)
            beam(surf, x, y, mid, bend, color, 7)
            beam(surf, mid, bend, tx, ty, color, 7)
            spark(surf, tx, ty, 15, t*6, gold)
        elif kind == "briar" or kind == "ivy" or kind == "moss":
            for i in (-1, 0, 1):
                beam(surf, tx+i*9, ty+42, tx+i*14, ty+12+17*t, color, 6)
            ring(surf, tx, ty+40, 30*t+9, 8, color, 2)
        elif kind == "whirl" or kind == "tide":
            for i in range(3):
                ring(surf, tx+7*math.sin(5*t+i), ty+12+i*9, 35-7*i, 9, color, 3)
            for s in (-1, 1):
                orb(surf, tx+s*27*math.sin(7*t), ty-12*t, 5, C.WHITE)
        elif kind == "gust":
            for i in (-1, 0, 1):
                ring(surf, tx-20+45*t, ty+i*11, 25-abs(i)*9, 6, color, 2)
        elif kind == "scout":
            ring(surf, tx, ty, 22, 22, color, 3)
            beam(surf, tx-29, ty, tx+29, ty, C.WHITE, 2)
            beam(surf, tx, ty-29, tx, ty+29, C.WHITE, 2)
        elif kind == "siphon":
            for i in range(3):
                u = (t+i/3)%1
                orb(surf, tx+(x-tx)*u, ty+(y-ty)*u-17*math.sin(u*math.pi), 6, color)
        elif kind == "lance":
            beam(surf, x, y, tx, ty, color, 6)
            beam(surf, x, y-2, tx, ty-2, C.WHITE, 2)
            spark(surf, tx, ty, 13, t, gold)


@lru_cache(maxsize=10)
def _bloom_light(color):
    glow = pygame.Surface((112, 112), pygame.SRCALPHA)
    for r in range(56, 0, -1):
        alpha = round(146 * (1 - (r/56)**2)**2)
        pygame.draw.circle(glow, (*color, alpha), (56, 56), r)
    return glow


def draw_bloom_light(surf, plant):
    color = C.GARDEN_COLORS[plant.kind]
    surf.blit(_bloom_light(color), (plant.cx - 56, plant.cy - 64))


def _draw_garden(surf, kind, x, y, t, flash):
    color = C.GARDEN_COLORS[kind]
    ink = (38, 44, 64)
    leaf = (76, 179, 70)
    gold = (255, 207, 79)
    white = C.WHITE
    water = kind in C.WATER_PLANTS
    y += 2 * math.sin(3*t)
    if water:
        _draw_water_wake(surf, x, y + 32, 39, 8)

    def oval(dx, dy, w, h, base=color, angle=0):
        dark = _mix(base, (22, 26, 73), 0.48)
        light = tuple(min(255, c + 70) for c in base)
        _shaded_oval(surf, x + dx, y + dy, w, h, base, dark, light, ink, angle, flash,
                     spec=min(w, h) >= 8, outline_w=1.9)

    def shard(dx, dy, w, h, base):
        a, b = x + dx, y + dy
        top, right, bottom, left = (a, b-h), (a+w, b), (a, b+h), (a-w, b)
        center = (a-w*0.16, b+h*0.12)
        _pd.polygon(surf, _mix(base, ink, 0.37), [top, right, bottom, left])
        _pd.polygon(surf, base, [top, right, center, bottom, left])
        _pd.polygon(surf, _mix(base, white, 0.85), [top, center, left])
        _pd.polygon(surf, ink, [top, right, bottom, left], 1.8)

    def line(ax, ay, bx, by, tint, width):
        _pd.line(surf, tint, (x + ax, y + ay), (x + bx, y + by), width)

    def dot(dx, dy, r, tint):
        _pd.circle(surf, tint, (x + dx, y + dy), r)

    def frond(ax, ay, bx, by, width, tint, bend=0):
        _plump_leaf(surf, x + ax, y + ay, math.atan2(by-ay, bx-ax), math.hypot(bx-ax, by-ay),
                    width, tint, _mix(tint, (15, 38, 72), 0.45), _mix(tint, (255, 255, 179), 0.5),
                    _mix(tint, (17, 24, 53), 0.8), flash, bend)

    def face(dx, dy, gap, mood):
        for s in (-1, 1):
            u = dx + gap*s
            if mood == "sleep" or math.sin(t*3) < -0.988:
                line(u-3, dy, u, dy+2, ink, 2.3)
                line(u, dy+2, u+3, dy, ink, 2.3)
            else:
                dot(u, dy, 4.2, ink)
                dot(u+0.5, dy+1.6, 2.0, (64, 89, 128))
                dot(u-1.1, dy-1.4, 1.6, white)
                if mood == "sharp":
                    line(u-s*3.7, dy-2.2, u+s*4.4, dy-6.2, ink, 2.6)
            if mood == "happy" or mood == "sleep":
                line(u+2*s, dy+5, u+5*s, dy+4, (245, 132, 141), 2.6)
        if mood == "happy" or mood == "sleep":
            line(dx-3, dy+5, dx, dy+7, ink, 1.8)
            line(dx, dy+7, dx+3, dy+5, ink, 1.8)

    def bud(ax, ay, radius, tint):
        dot(ax, ay, radius+1.3, ink)
        dot(ax, ay, radius, tint)
        dot(ax-radius*0.28, ay-radius*0.35, radius*0.33, white)

    sea = (29, 186, 165)
    jade = (34, 161, 102)
    frost = (135, 238, 255)
    orchid = (154, 110, 244)
    wave = math.sin(3*t)
    if kind == "moonbud":
        for s in (-1, 1):
            frond(0, 33, 40*s, 10, 23, sea, s*0.35)
            frond(0, 28, 30*s, -23+wave*3, 28, orchid, s*0.37)
        oval(0, 13, 23, 18, (189, 159, 254))
        face(0, 12, 8, "sleep")
        moon = -22+wave*3
        oval(-2, moon, 21, 21, gold)
        oval(5, moon-5, 16, 16, (64, 61, 142))
        shard(8, moon-5, 6, 11, color)
        for s in (-1, 1):
            shard(31*s, -18+s*wave*4, 4, 7, white)
            frond(0, 35, 32*s, 27, 13, (121, 119, 246), s*0.2)
        return
    elif kind == "stardust":
        for s in (-1, 1):
            frond(0, 33, 34*s, -3, 18, sea, s*0.3)
            frond(0, 34, 36*s, 18, 18, jade)
        oval(0, 15, 20, 16, (62, 199, 187))

        for i in range(5):
            a = i*math.tau/5 + 0.5*wave
            frond(0, -12, 37*math.sin(a), -12-37*math.cos(a), 21, color, 0.23)
            bud(28*math.sin(a), -12-28*math.cos(a), 3.7, gold)
        oval(0, -12, 16, 15, gold)
        face(0, -11, 6, "sharp")
        shard(0, 17, 6, 10, gold)
        return
    elif kind == "dreambell":
        oval(-3, 1, 5, 35, sea, -0.16)
        for s in (-1, 1):
            frond(0, 35, 36*s, 8, 21, sea, s*0.37)
            frond(0, -38, 29*s, -21, 12, jade, -s*0.32)
            swing = s*(22+3*wave)
            oval(swing, -10, 16, 19, orchid, s*0.15)
            oval(swing, 3, 20, 7, color)
            oval(swing, 6, 15, 4, (65, 37, 112))
            bud(swing+4*wave, 10, 5.6, gold)
            face(swing, -10, 6, "sleep")
        shard(0, -35, 7, 11, gold)
        return
    elif kind == "glowlamp":
        for s in (-1, 1):
            frond(0, 29, 34*s, 17, 12, (84, 126, 193))
        oval(0, 31, 25, 7, (68, 76, 121))
        oval(0, 19, 9, 14, gold)
        oval(0, -4, 30, 27, (202, 58, 56))
        for s in (-1, 1):
            oval(21*s, -4, 6, 22, (246, 131, 45))
            line(33*s, -21, 38*s, 4+wave*s*4, gold, 1.8)
            shard(38*s, 7+wave*s*4, 5, 9, gold)
        oval(0, -4, 18+2*wave, 26, (255, 231, 123))
        face(0, -5, 8, "happy")
        oval(0, -35, 7, 10, gold)
        oval(0, -27, 27, 7, (64, 63, 112))
        oval(0, 20, 21, 6, (67, 72, 114))
        for i in range(-2, 3):
            dot(i*8, -24, 1.8, gold)
        return
    elif kind == "duskfern":
        for i in range(5):
            frond(-13+i*6, 16, -42+10*i, 5-i*12+wave*3, 20, (46, 140+20*i, 186+13*i), -0.4)
        oval(-3, 17, 31, 17, (74, 173, 186))
        oval(17, 4, 17, 10, color, -0.46)
        oval(31, -2, 9, 14, (98, 154, 214), -0.38)
        oval(34, -3, 5, 9, ink, -0.38)
        face(-7, 15, 9, "sleep")
        for i in range(3):
            bud(32+4*math.sin(3*t+i), -18-10*i+3*math.cos(3*t+i), 3+i, frost)
        return
    elif kind == "watchvine":
        oval(0, 20, 34, 16, (27, 98, 103))
        for s in (-1, 1):
            frond(10*s, 25, 39*s, -26+wave*4, 21, sea, s*0.5)
            oval(31*s, -18, 10, 13, color)
            shard(32*s, -29+3*wave, 8, 16, gold)
            shard(18*s, -12, 6, 13, white)
        oval(0, 4, 24, 23, (35, 72, 103))
        oval(0, 6, 21, 12, color)
        face(0, 5, 9, "sharp")
        for s in (-1, 1):
            frond(0, 24, s*31, 21, 12, sea, s*0.3)
        shard(0, -14, 5, 9, gold)
        return
    elif kind == "firefly":
        for s in (-1, 1):
            frond(0, 34, s*34, 13, 19, sea, s*0.27)
            oval(s*22, 0, 11, 25, (119, 223, 205), s*(0.7+0.33*math.sin(6*t)))
            line(6*s, -13, s*12, -29, ink, 3)
            bud(s*12, -29, 3, gold)
        oval(0, 7, 15, 24, (101, 143, 54))
        oval(0, 18, 14, 12, color)
        oval(0, -6, 17, 15, (159, 216, 98))
        face(0, -7, 7, "happy")
        for i in range(3):
            a = i*math.tau/3+2*t
            bud(32*math.cos(a), -30+11*math.sin(a), 4, color)
        return
    elif kind == "eclipse":
        oval(0, 28, 23, 9, (105, 53, 123))
        for i in range(10):
            a = i*math.tau/10 + 0.9*t
            frond(21*math.sin(a), -7-21*math.cos(a), 43*math.sin(a+0.24), -7-43*math.cos(a+0.24), 18, (231, 53, 102), 0.33)
        oval(0, -7, 31, 31, (244, 116, 84))
        oval(3, -10, 27, 27, (45, 27, 87))
        oval(4, -8, 21, 12+wave*3, color)
        oval(5+3*wave, -8, 7, 11+wave*2, ink)
        shard(5+3*wave, -10, 3, 6, white)
        return
    elif kind == "starfall":
        for i in range(-2, 3):
            frond(0, 30, i*21, -16+7*i*i, 25, (113, 76, 213), i*0.15)
            shard(i*16, -27+4*i*i+4*math.sin(t*3+i), 5, 10, frost)
        oval(0, 16, 25, 16, color)
        face(0, 15, 8, "happy")
        shard(0, -24+4*wave, 13, 23, frost)
        shard(0, -24+4*wave, 20, 7, gold)
        bud(0, -24+4*wave, 6, white)
        return

    # Separate the footing from the moving head. Floating bulbs meet the waterline.
    if water:
        oval(0, 25, 35, 9, (25, 117, 135))
        for s in (-1, 1):
            frond(0, 31, 41*s, 12+wave*3, 18, sea, s*0.41)
            bud(35*s, 16+wave*s*4, 3, frost)
    elif kind in ("briar", "quake", "moss", "hammer"):
        for s in (-1, 1):
            frond(0, 33, 42*s, 12, 21, jade, s*0.32)
            oval(15*s, 30, 16, 9, (124, 76, 45), -s*0.16)
    else:
        cold = kind in ("velvet", "frostbell", "prism", "twin")
        stem = sea if cold else jade
        tip = frost if cold else (132, 211, 54)
        oval(0, 15, 6, 21, stem)
        for s in (-1, 1):
            frond(0, 33, s*32, 1+s*wave*4, 17, stem, s*0.32)
            frond(0, 37, s*39, 21+s*wave*3, 18, tip, s*0.32)

    if kind == "needle":
        for i in range(3):
            for s in (-1, 1):
                frond(-4, -43+14*i, -4+s*(18+8*i), -18+i*17, 20, (36, 136+20*i, 88), -s*0.3)
        shard(-4, -40, 6, 11, gold)
        oval(-5, 4, 20, 18, color)
        face(-6, 3, 8, "sharp")
        for i in range(3):
            line(14, 6, 40-3*abs(i-1), 6+(i-1)*6, ink, 4)
            line(14, 6, 40-3*abs(i-1), 6+(i-1)*6, gold, 2)
        oval(14, 5, 6, 10, jade)
    elif kind == "briar":
        for i in range(12):
            a = i*math.pi/6
            frond(19*math.cos(a), 19*math.sin(a), 42*math.cos(a), 42*math.sin(a), 16, gold)
        oval(0, 0, 30, 29, color)
        face(0, 3, 12, "sharp")
        for s in (-1, 1):
            shard(12*s, -17, 6, 9, white)
            oval(s*17, 21, 11, 8, color, -s*0.46)
    elif kind == "frostbell":
        for s in (-1, 1):
            frond(0, 13, 22*s, -42, 23, (68, 158, 242), -s*0.33)
            shard(27*s, -6, 8, 17, frost)
        shard(0, -29, 12, 19, white)
        oval(0, 0, 21, 22, color)
        oval(0, 17, 28, 7, (89, 167, 235))
        bud(wave*5, 22, 6, gold)
        face(0, -1, 8, "happy")
    elif kind in ("ember", "comet"):
        if kind == "ember":
            for i in range(-1, 2):
                frond(7*i, -5, 24*i+5*wave, -49+14*i*i, 26, (247, 72, 34), 0.26)
            shard(1, -28, 9, 15, gold)
            oval(0, 3, 25, 21, color)
            face(-2, 0, 10, "sharp")
            oval(6, 11, 5, 4, ink)
        else:
            for i in range(3):
                frond(9, 1, -38+i*6, 6-25*i+3*wave, 21, (252, 135+32*i, 32), -0.24)
            oval(7, -5, 26, 23, (212, 57, 47), 0.45)
            oval(12, -6, 21, 18, color)
            face(12, -6, 9, "sharp")
            shard(30, -27, 7, 13, gold)
    elif kind == "prism":
        for i in range(-2, 3):
            tint = orchid if i % 2 else frost
            shard(i*15, -26+i*i*6, 11, 20, tint)
        oval(0, 2, 24, 21, color)
        oval(4, 1, 18, 16, ink)
        shard(5, 1, 14, 16, frost)
        shard(6, 1, 6, 11, white)
    elif kind == "siphon":
        for s in (-1, 1):
            oval(14*s, -17, 17, 18, color)
            frond(4*s, 18, s*36, -19, 19, (153, 37, 76), s*0.5)
        oval(0, 1, 20, 22, color)
        face(1, -3, 9, "sharp")
        for s in (-1, 1):
            shard(s*8, 11, 4, 7, white)
        bud(0, -27, 6, (252, 48, 76))
    elif kind == "fan":
        for i in range(-3, 4):
            a = i*(0.42+0.04*wave)
            frond(0, 3, 45*math.sin(a), 3-46*math.cos(a), 18, color, 0.15)
            bud(34*math.sin(a), 3-34*math.cos(a), 4, gold)
        oval(0, 7, 21, 16, jade)
        face(0, 4, 8, "sharp")
        shard(1, 14, 6, 6, gold)
    elif kind == "hammer":
        for s in (-1, 1):
            line(s*21, 20, s*34, -18, ink, 8)
            line(s*21, 20, s*34, -18, (180, 103, 32), 4)
            oval(32*s, -15, 11, 17, gold, -s*0.42)
            line(26*s, -14, 38*s, -20, white, 3)
        oval(0, 3, 26, 24, color)
        oval(0, -2, 23, 10, ink)
        for s in (-1, 1):
            line(s*6, 0, s*15, -4, gold, 4)
            bud(s*14, 14, 3, white)
        oval(0, -23, 16, 8, (163, 95, 36))
        shard(0, -29, 7, 13, gold)
    elif kind == "tide":
        for s in (-1, 1):
            for i in range(3):
                frond(12*s, 20, (41-8*i+4*wave)*s, 8-21*i, 17, (32, 159+18*i, 185), -s*0.55)
        oval(0, -18, 11, 17, sea)
        bud(1, -32+wave*3, 10, frost)
        oval(0, 7, 24, 18, color)
        face(1, 6, 9, "happy")
    elif kind == "clover":
        for i in range(4):
            a = i*math.pi/2+0.2*wave
            for s in (-1, 1):
                oval(26*math.sin(a+s*0.24), -6-26*math.cos(a+s*0.24), 11, 15, (113, 209, 65), a+s*0.24)
            line(0, -6, 25*math.sin(a), -6-25*math.cos(a), (215, 251, 120), 2)
        oval(0, -6, 17, 16, gold)
        face(0, -7, 7, "happy")
        shard(25, -31+3*wave, 6, 11, gold)
    elif kind == "twin":
        for s in (-1, 1):
            frond(14*s, -6, 26*s, -44, 19, orchid, -s*0.51)
            oval(15*s, -3+s*3*wave, 17, 19, color)
            bud(16*s, -7+s*3*wave, 4, ink)
            oval(32*s, 1+s*3*wave, 8, 11, (95, 83, 171))
            oval(36*s, 1+s*3*wave, 4, 7, ink)
        shard(0, -27, 7, 13, gold)
    elif kind == "medic":
        for i in range(8):
            a = i*math.pi/4
            oval(26*math.cos(a), -3+24*math.sin(a), 12, 13, white)
        oval(0, 0, 21, 20, color)
        face(0, 0, 9, "happy")
        oval(0, -25, 16, 14, white)
        line(-10, -25, 10, -25, (220, 39, 79), 7)
        line(0, -35, 0, -15, (220, 39, 79), 7)
    elif kind in ("gust", "blade", "whirl"):
        blades = 3 if kind == "blade" else 4
        spin = 2*t if blades == 3 else 1.5*t
        for i in range(blades):
            a = i*math.tau/blades + spin
            if kind == "whirl":
                oval(24*math.cos(a), -5+24*math.sin(a), 11, 20, frost, a-0.6)
                bud(30*math.cos(a), -5+30*math.sin(a), 6, (73, 102, 209))
            else:
                frond(0, -4, 43*math.cos(a), -4+43*math.sin(a), 24, jade, 0.45)
                if kind == "blade":
                    frond(20*math.cos(a), -4+20*math.sin(a), 43*math.cos(a), -4+43*math.sin(a), 12, (188, 251, 95), 0.48)
                else:
                    oval(28*math.cos(a), -4+28*math.sin(a), 10, 14, color, a-0.7)
        oval(0, -4, 16, 16, ink)
        for i in range(3):
            a = t*4 + i*math.tau/3
            oval(8*math.cos(a), -4+8*math.sin(a), 5, 9, color, a+0.85)
        bud(0, -4, 5, gold)
    elif kind == "flurry":
        for i in range(-1, 2):
            h = -25+10*i*i+2*math.sin(3*t+i)
            oval(20*i, h, 14, 14, (193, 40, 98))
            shard(20*i, h-11, 6, 9, gold)
            dot(i*20, h, 4, ink)
        oval(0, 6, 23, 18, color)
        face(1, 5, 10, "sharp")
    elif kind == "drum":
        oval(0, -3, 31, 26, (203, 58, 36))
        oval(0, -23, 31, 12, gold)
        oval(0, -24, 25, 8, (255, 232, 186))
        oval(0, 4, 24, 16, color)
        face(0, 1, 11, "sharp")
        for s in (-1, 1):
            line(21*s, 18, 37*s, -19+s*wave*6, ink, 7)
            line(21*s, 18, 37*s, -19+s*wave*6, gold, 4)
            bud(37*s, -19+s*wave*6, 7, (246, 91, 48))
            oval(17*s, 19, 10, 7, gold)
    elif kind == "scout":
        for i in range(8):
            a = i*math.pi/4
            frond(0, -5, 37*math.cos(a), -5+37*math.sin(a), 25, (243, 129, 37))
        oval(0, 0, 25, 21, color)
        oval(0, -20, 24, 14, (118, 84, 49))
        oval(3, -14, 30, 6, (145, 94, 41))
        bud(0, -24, 5, gold)
        for s in (-1, 1):
            oval(s*13, 1, 14, 13, ink)
            oval(s*13+2, 1, 10, 10, (101, 216, 254))
        shard(1, 14, 5, 7, gold)
    elif kind == "ivy":
        for s in (-1, 1):
            frond(14*s, 23, 30*s, -23, 19, jade, s*0.6)
            oval(s*27, -22+wave*s*3, 13, 12, leaf)
            bud(s*26, -20+wave*s*3, 6, (186, 234, 70))
        frond(0, -4, 8, -43, 20, leaf, -0.41)
        oval(0, 2, 20, 21, color)
        face(0, -1, 9, "sharp")
        for s in (-1, 1):
            frond(0, 22, s*23, 7, 12, jade, s*0.32)
    elif kind == "velvet":
        for i in range(11):
            a = i*math.tau/11
            oval(26*math.cos(a), -4+26*math.sin(a), 12, 11, white)
        oval(0, 0, 24, 22, color)
        face(0, 0, 10, "happy")
        for s in (-1, 1):
            shard(s*16, -23, 6, 11, frost)
        shard(0, -31, 8, 15, (90, 183, 252))
    elif kind == "acid":
        oval(0, 1, 28, 24, (72, 140, 69))
        for s in (-1, 1):
            frond(0, 15, 26*s, -39, 18, leaf, s*0.37)
            bud(33*s, 6+s*wave*5, 5, (211, 251, 66))
        oval(0, 3, 22, 20, color)
        oval(0, -16, 14, 8, jade)
        bud(3, -27+wave*4, 8, color)
        bud(-8, -39-wave*3, 4, color)
        face(1, 0, 9, "sharp")
        line(6, 10, 10, 10, ink, 3)
        bud(11, 16+wave*2, 4, (217, 250, 104))
    elif kind == "quake":
        oval(0, -10, 27, 22, (107, 64, 43))
        for s in (-1, 1):
            frond(0, -12, s*20, -40, 14, leaf, s*0.4)
            oval(29*s, 8, 14, 18, (117, 80, 56))
            oval(29*s, 3, 12, 9, color)
        oval(0, 1, 21, 22, color)
        face(0, 1, 9, "sharp")
        shard(0, -16, 6, 9, gold)
    elif kind == "lance":
        for s in (-1, 1):
            frond(0, 15, 28*s, -36, 27, orchid, -s*0.35)
        shard(0, -31, 9, 20, gold)
        oval(-3, 1, 22, 20, color)
        face(-3, -3, 9, "sharp")
        line(-21, 24, 35, 6, ink, 7)
        line(-21, 24, 35, 6, gold, 3)
        frond(21, 10, 44, 3, 16, white)
        shard(20, 10, 5, 11, orchid)
    elif kind == "hive":
        for s in (-1, 1):
            oval(25*s, -14, 13, 21, (218, 241, 255), s*(0.61+wave*0.25))
        oval(0, -20, 22, 13, (92, 57, 42))
        oval(0, -27, 16, 9, gold)
        oval(0, -34, 10, 6, (92, 57, 42))
        oval(0, 5, 22, 21, color)
        face(0, 2, 9, "sharp")
        oval(0, 15, 17, 4, ink)
        for s in (-1, 1):
            bud(32*s, 10+s*wave*5, 5, gold)
    elif kind == "moss":
        oval(0, -2, 34, 31, (56, 72, 102))
        for s in (-1, 1):
            oval(28*s, 8, 11, 19, color, s*0.32)
            oval(16*s, -24, 16, 10, (110, 181, 62))
        oval(0, -32, 14, 9, leaf)
        frond(0, -32, 16, -45, 12, jade)
        oval(0, 1, 27, 23, color)
        oval(0, -2, 23, 10, ink)
        for s in (-1, 1):
            line(s*6, 0, s*15, -4, gold, 4)
            line(8*s, 10, 8*s, 18, ink, 3)
    elif kind == "bubble":
        for i in range(-2, 3):
            oval(15*i, -27+i*i*6+wave*i, 10, 10, (134, 224, 247))
        bud(20, -39+wave*4, 5, white)
        oval(-4, 4, 23, 20, color)
        face(-6, 4, 9, "happy")
        oval(20, 6, 10, 10, sea)
        oval(25, 5, 8, 13, frost)
        oval(26, 5, 4, 8, ink)
    elif kind == "coral":
        for s in (-1, 1):
            oval(25*s, -8, 7, 24, (209, 81, 91), s*0.1)
            oval(31*s, -16, 6, 13, color, s*0.62)
            oval(17*s, -23, 6, 14, color, -s*0.46)
            bud(25*s, -30, 6, gold)
        oval(0, -29, 7, 13, color)
        oval(-4, 3, 21, 20, color)
        face(-6, 1, 9, "sharp")
        line(16, 8, 43, 8, ink, 6)
        frond(22, 8, 44, 8, 13, gold)
        for s in (-1, 1):
            frond(31, 8, 17, 8+s*18, 10, white, -s*0.34)
    elif kind == "anchor":
        oval(0, -28, 13, 14, (71, 83, 144))
        bud(0, -29, 7, gold)
        for s in (-1, 1):
            frond(0, 25, 38*s, -5, 21, (104, 133, 206), s*0.5)
            shard(35*s, -3, 8, 14, (137, 182, 244))
        oval(0, 4, 25, 23, color)
        face(0, 4, 11, "sharp")
        oval(0, -13, 28, 6, (71, 83, 144))
        shard(0, -12, 5, 8, gold)
    elif kind == "pearl":
        for i in range(-2, 3):
            oval(13*i, -12+4*i*i, 11, 23, (216, 114, 201), i*0.55)
        oval(0, 8, 27, 18, color)
        face(1, 6, 10, "happy")
        oval(0, 22, 30, 6, (157, 103, 187))
        oval(0, -27+wave*5, 13, 13, (253, 231, 255))
        for s in (-1, 1):
            shard(23*s, -28+s*wave*4, 4, 7, white)


def _draw_aquatic(surf, kind, x, y, t, flash):
    y += math.sin(t * 3) * 2
    _draw_water_wake(surf, x, y + 27, 35, 8)
    for side in (-1, 1):
        _shaded_oval(surf, x + side * 15, y + 17, 20, 9, (49, 196, 139), (14, 99, 95),
                     (144, 247, 161), (13, 62, 69), angle=side * -0.45, flash=flash)
    reed = kind == "sparkreed"
    if reed:
        _pd.line(surf, (30, 120, 97), (x, y + 24), (x, y - 12), 9)
        _pd.polygon(surf, (255, 231, 86), [(x + 7, y - 43), (x - 11, y - 25), (x, y - 25),
                                           (x - 4, y - 13), (x + 13, y - 32), (x + 4, y - 32)])
        _shaded_oval(surf, x, y - 6, 18, 17, (67, 211, 241), (27, 109, 183),
                     (187, 255, 255), (14, 68, 98), flash=flash)
    else:
        for i in (-2, 2, -1, 1, 0):
            _shaded_oval(surf, x + i * 10, y - 6 + i * i * 3, 12, 24, (200, 147, 246),
                         (104, 66, 166), (255, 227, 252), (69, 44, 114), angle=i * 0.36, flash=flash)
        _shaded_oval(surf, x, y + 12, 25, 14, (255, 193, 150), (179, 90, 100),
                     (255, 241, 201), (89, 52, 97), flash=flash)
    for side in (-1, 1):
        eye_y = y + (-5 if reed else 11)
        _pd.circle(surf, (28, 30, 67), (x + side * 7, eye_y), 3.6)
        _pd.circle(surf, C.WHITE, (x + side * 7 + 1, eye_y - 1), 1.3)


def _draw_lilypad(surf, cx, cy, t, flash):
    """泳池睡莲：漂浮的大荷叶 + V 形缺口与叶脉 + 水波涟漪 + 含苞粉莲。"""
    bob = math.sin(t * 1.9) * 1.4
    px, py = cx, cy + 24 + bob
    rx, ry = 38.0, 21.0

    # 晃动的水波涟漪
    for i in range(2):
        k = (t * 0.4 + i * 0.5) % 1.0
        rw = rx + 3 + k * 8
        rh = ry + 2 + k * 4
        _pd.ellipse(surf, (196, 236, 252), (px - rw, py - rh + 1, rw * 2, rh * 2), 1 + i)

    # 叶片本体：深绿厚边 + 受光叶面
    _shaded_oval(surf, px, py, rx, ry,
                 (88, 178, 66), (42, 118, 40), (160, 228, 102), (20, 68, 28),
                 flash=flash, spec=False, outline_w=2.2)

    # V 形缺口（深色叶背阴影与水面切入感）
    notch = [(px - 4, py + 2), (px + 37, py - 8), (px + 36, py + 4)]
    _pd.polygon(surf, (34, 98, 52), notch)
    _pd.lines(surf, (22, 70, 30), False, [(px - 4, py + 2), (px + 37, py - 8)], 1.8)
    _pd.lines(surf, (22, 70, 30), False, [(px - 4, py + 2), (px + 36, py + 4)], 1.8)

    # 放射状叶脉
    vein = (176, 236, 124)
    for ang in (-1.95, -1.25, -0.62, 0.1, 0.72, 1.4, 2.1, 2.75):
        ex = px - 3 + math.cos(ang) * (rx - 8)
        ey = py + math.sin(ang) * (ry - 4)
        _pd.line(surf, vein, (px - 3, py + 1), (ex, ey), 1.4)
    _pd.circle(surf, (206, 242, 150), (px - 3, py + 1), 2.6)

    # 叶面高光弧
    _pd.lines(surf, (214, 246, 176), False,
              [(px - 24, py - 8), (px - 16, py - 13), (px - 6, py - 15)], 2.2)

    # 含苞粉莲点缀在叶缘
    fx, fy = px - 2, py - ry - 3
    _shaded_oval(surf, fx, fy + 4, 9, 4.5, (246, 150, 186), (190, 86, 128), (255, 214, 232),
                 (120, 42, 78), flash=flash, spec=False, outline_w=1.4)
    for ox, ang in ((-7, -0.55), (0, 0.0), (7, 0.55)):
        _shaded_oval(surf, fx + ox, fy - 3 - (1 if ox == 0 else 0), 4.6, 7.5,
                     (252, 168, 200), (206, 98, 140), (255, 232, 242),
                     (132, 50, 86), angle=ang, flash=flash, spec=False, outline_w=1.2)
    _pd.circle(surf, (255, 226, 128), (fx, fy + 1), 2.6)


# ---------------- 八种原版西装僵尸与特殊僵尸 ----------------
ZOMBIE_SIZE = {"giant": 1.52}


def _gear(surf, x, y, kind, swing, raged):
    ink = (39, 29, 42)
    brass = (255, 194, 77)
    bone = (255, 247, 200)
    _pin(surf, x+14, y+2, 2, (97, 95, 67))
    _pin(surf, x+8, y+6, 1.6, (74, 92, 65))
    _pin(surf, x+11, y+4, 1, (74, 92, 65))
    if kind == "snorkel":
        for s in (-1, 1):
            _pin(surf, x-1+6*s, y-2, 4.3, bone)
            _pin(surf, x-2+6*s, y-2, 2.5, ink)
            _stroke(surf, x+6*s, y-5, x-3+6*s, y-2, (224, 253, 255), 1.6)
        _stroke(surf, x+20, y-14, x+20, y-20, (245, 74, 47), 3)
    elif kind == "pole":
        for i in range(3):
            _stroke(surf, x+9, y-11, x+27-i*3, y-16+i*8+3*swing, ink, 5)
            _stroke(surf, x+9, y-11, x+27-i*3, y-16+i*8+3*swing, (195, 72, 31), 3)
        _stroke(surf, x-10, y-8, x-2, y-6, ink, 2.5)
        _stroke(surf, x+2, y-6, x+9, y-10, ink, 2.5)
    elif kind == "bucket":
        for s in (-1, 1):
            _pin(surf, x+12*s-1, y-22, 3, (51, 58, 77))
            _pin(surf, x+12*s-1, y-23, 1.9, (223, 231, 255))
        _stroke(surf, x-16, y-14, x+13, y-15, (188, 209, 222), 2)
        _stroke(surf, x-8, y-31, x-10, y-19, bone, 2)
    elif kind == "cone":
        _stroke(surf, x-16, y-12, x+13, y-13, (255, 200, 98), 2.6)
        _stroke(surf, x-16, y-10, x+13, y-11, (187, 61, 17), 2)
        _stroke(surf, x-4, y-39, x-7, y-30, (255, 222, 135), 2)
    elif kind == "paper":
        for i in range(3):
            _pin(surf, x+10+3*i, y-10+4*i, 4, (86, 80, 87))
            _pin(surf, x+10+3*i, y-11+4*i, 3.6, (245, 240, 216))
        if not raged:
            _stroke(surf, x-11, y-3, x-8, y-5, (232, 255, 255), 2.4)
    elif kind == "giant":
        _stroke(surf, x-5, y-14, x+11, y-12, ink, 3.2)
        for i in range(3):
            _stroke(surf, x-2+i*5, y-16, x-4+i*5, y-12, brass, 2)
        _pin(surf, x+15, y+5, 3, ink)
        _pin(surf, x+15, y+5, 2, brass)
    elif kind == "flag":
        _stroke(surf, x-14, y-10, x+14, y-14, ink, 7)
        _stroke(surf, x-14, y-10, x+14, y-14, (200, 48, 61), 4.2)
        _stroke(surf, x+10, y-13, x+26, y-19+3*swing, (200, 48, 61), 4)
        _pin(surf, x+8, y-14, 3.5, brass)
    else:
        _stroke(surf, x+1, y-14, x+11, y-10, (94, 100, 75), 2)
        for i in range(2):
            _stroke(surf, x+6+3*i, y-14, x+4+3*i, y-10, (71, 71, 63), 1.4)

def _fins(surf, x, y, t):
    deep = (24, 111, 155)
    pool = (42, 140, 180)
    for s in (-1, 1):
        h = 7*s + 3*math.sin(6*t+s)
        _stroke(surf, x+10, y, x+33, y+h, deep, 8)
        _stroke(surf, x+31, y+h, x+45, y+1.5*h, deep, 10)
        _stroke(surf, x+31, y+h, x+45, y+1.5*h, pool, 5)
        _stroke(surf, x+3, y, x-24, y+h, deep, 6)
    _pin(surf, x+12, y, 13, deep)
    _pin(surf, x-7, y, 16, deep)
    _pin(surf, x-8, y-2, 13, pool)
    _stroke(surf, x-19, y-4, x+1, y-4, deep, 10)
    _stroke(surf, x-17, y-4, x, y-4, (101, 203, 224), 6)
    for i in range(3):
        _stroke(surf, x-18+i*9, y+7, x-12+i*9, y+5, (92, 174, 202), 2)


def _draw_submerged_snorkel(surf, x, y, t):
    """水面下的泳姿和水面上的呼吸管、气泡、涟漪。"""
    _fins(surf, x, y + 13, t)
    wy = int(y + 24)
    ix = int(x)
    for i in range(2):
        k = (t * 0.55 + i * 0.5) % 1.0
        rw = int(22 + k * 22)
        rh = int(5 + k * 4)
        pygame.draw.ellipse(surf, (214, 242, 255), (ix - rw, wy - rh + 2, rw * 2, rh * 2), 1)
    pygame.draw.ellipse(surf, (32, 104, 138), (ix - 16, wy - 3, 32, 8))
    pygame.draw.ellipse(surf, (108, 188, 222), (ix - 13, wy - 2, 26, 6))
    # 呼吸管与波纹
    sway = math.sin(t * 3.0) * 2.4
    top = (int(x + 6 + sway), wy - 27)
    mid = (int(x + 2 + sway * 0.5), wy - 12)
    pygame.draw.lines(surf, (32, 42, 48), False, [(ix - 2, wy + 2), mid, top], 5)
    pygame.draw.lines(surf, (250, 202, 66), False, [(ix - 2, wy + 2), mid, top], 3)
    pygame.draw.circle(surf, (32, 42, 48), top, 4)
    pygame.draw.circle(surf, (250, 202, 66), top, 3)
    # 上浮气泡
    for i in range(3):
        k = (t * 0.8 + i * 0.34) % 1.0
        bx = int(x - 10 + i * 9 + math.sin(t * 4.0 + i * 1.7) * 3)
        by = int(wy - 6 - k * 20)
        pygame.draw.circle(surf, (220, 246, 255), (bx, by), max(1, int(1.4 + k * 2.2)), 1)


def draw_zombie(surf, x, y, kind, t=0.0, eating=False, slow=False, flash=0.0, hp_ratio=1.0,
                raged=False, pole=True, jump=0.0, smash=0.0, show_hp=True,
                ducky=False, submerged=False, pole_base=None):
    """(x, y) 为躯干中心，脚底在 y + 40。"""
    if submerged:
        _draw_submerged_snorkel(surf, x, y, t)
        return
    size = ZOMBIE_SIZE.get(kind, 1.0)
    feet = y + 40
    ck = None
    if flash <= 0.01 and jump == 0.0 and pole_base is None:
        tq = int((t % 6.283) * 18)
        t = tq / 18.0
        smash_q = int(smash * 12) if (kind == "giant" and eating) else 0
        ck = ("zom", kind, tq, eating, slow, raged, pole, smash_q, ducky)
    # A pole vaulter rises 52 px above the normal sprite and clears the planted pole.
    right, up = (70, 160) if jump or pole_base is not None else (56, 130)
    _ssaa(surf, x, feet, 102, right, up, 14, _zombie_body, x, y, kind, t, eating, slow, flash,
          raged, pole, jump, smash, ducky, pole_base, size=size, bg=(88, 102, 74), cache_key=ck)
    if show_hp and hp_ratio < 0.999:
        w = int(40 * (1.0 + (size - 1.0) * 0.8))
        top = feet - (120 if size == 1.0 else 124 * size) + (12 if kind == "giant" else 0)
        bar = pygame.Rect(int(x - w // 2), int(max(C.BOARD_Y + 2, top)), w, 5)
        pygame.draw.rect(surf, (46, 26, 22), bar.inflate(2, 2), border_radius=3)
        pygame.draw.rect(surf, (78, 40, 34), bar, border_radius=2)
        fill = bar.copy()
        fill.width = max(1, int(bar.width * max(0.0, hp_ratio)))
        color = C.HP_GREEN if hp_ratio > 0.5 else (C.GOLD if hp_ratio > 0.25 else C.HP_RED)
        pygame.draw.rect(surf, color, fill, border_radius=2)


def zombie_snapshot(kind, raged=False):
    """用于僵尸倒地动画：返回 (贴图, 脚底锚点)。"""
    size = ZOMBIE_SIZE.get(kind, 1.0)
    w, h = int((102 + 56) * size), int((130 + 14) * size)
    img = pygame.Surface((w, h), pygame.SRCALPHA)
    ax, ay = 102 * size, 130 * size
    draw_zombie(img, ax, ay - 40, kind, 0.3, raged=raged, pole=False, show_hp=False)
    return img, (ax, ay)


def _zombie_palette(kind: str, slow: bool, raged: bool, flash: float):
    skin, skin_d, skin_l, skin_o = (144, 172, 114), (96, 122, 72), (186, 212, 154), (40, 54, 30)
    if kind == "pole":
        coat, coat_d, coat_l = (196, 48, 44), (134, 26, 26), (238, 96, 86)
        pants, pants_d, pants_l = (182, 44, 42), (124, 24, 24), (222, 86, 80)
    elif kind == "snorkel":
        skin, skin_d, skin_l, skin_o = (124, 178, 162), (76, 126, 116), (176, 226, 208), (28, 56, 52)
        coat, coat_d, coat_l = (52, 124, 158), (30, 82, 112), (96, 172, 206)
        pants, pants_d, pants_l = (42, 92, 126), (24, 58, 86), (82, 138, 174)
    elif kind == "paper":
        coat, coat_d, coat_l = (122, 68, 82), (78, 38, 50), (164, 106, 120)
        pants, pants_d, pants_l = (88, 96, 108), (54, 60, 72), (126, 134, 148)
    elif kind == "giant":
        skin, skin_d, skin_l = (138, 160, 108), (90, 110, 68), (178, 198, 144)
        coat, coat_d, coat_l = (96, 82, 58), (60, 50, 34), (134, 116, 86)
        pants, pants_d, pants_l = (66, 74, 64), (40, 46, 38), (98, 108, 96)
    else:
        # 原版经典褐衣西装 + 灰蓝破西裤
        coat, coat_d, coat_l = (116, 82, 54), (74, 50, 32), (154, 114, 78)
        pants, pants_d, pants_l = (68, 82, 106), (42, 52, 70), (104, 122, 150)

    if raged:
        skin = _mix(skin, (216, 102, 82), 0.42)
        skin_d = _mix(skin_d, (160, 54, 44), 0.42)
        skin_l = _mix(skin_l, (246, 154, 132), 0.42)
    if slow:
        for_ice = (132, 206, 248)
        skin, skin_d, skin_l = _mix(skin, for_ice, 0.48), _mix(skin_d, (64, 132, 186), 0.5), _mix(skin_l, (216, 246, 255), 0.5)
        coat, coat_d, coat_l = _mix(coat, for_ice, 0.36), _mix(coat_d, (54, 106, 156), 0.4), _mix(coat_l, (196, 236, 255), 0.36)
        pants, pants_d, pants_l = _mix(pants, for_ice, 0.36), _mix(pants_d, (46, 92, 140), 0.4), _mix(pants_l, (186, 228, 250), 0.36)

    wf = lambda c: _with_flash(c, flash)
    return {
        "skin": wf(skin), "skin_d": wf(skin_d), "skin_l": wf(skin_l), "skin_o": wf(skin_o),
        "coat": wf(coat), "coat_d": wf(coat_d), "coat_l": wf(coat_l), "coat_o": wf((38, 26, 18)),
        "pants": wf(pants), "pants_d": wf(pants_d), "pants_l": wf(pants_l), "pants_o": wf((28, 32, 42)),
    }


def _draw_shoe(surf, fx: float, fy: float, pal, kind: str, flash: float):
    if kind == "pole":
        base, dark, light = (206, 52, 46), (136, 26, 24), (246, 128, 116)
    else:
        base, dark, light = (82, 52, 34), (46, 28, 18), (128, 88, 60)
    _shaded_oval(surf, fx - 3, fy - 1, 11.5, 5.2, base, dark, light, (26, 18, 12),
                 flash=flash, spec=False, outline_w=1.6)
    _pd.line(surf, _with_flash((220, 216, 204) if kind == "pole" else (34, 22, 14), flash),
             (fx - 13, fy + 3.2), (fx + 7, fy + 3.2), 2.2)


def _draw_zombie_hand(surf, hx: float, hy: float, pal, scale: float = 1.0):
    for fy_off, flen in ((-3.2, 6.5), (-0.8, 7.5), (1.8, 7.0), (4.0, 5.2)):
        _pd.line(surf, pal["skin_o"], (hx, hy + fy_off * scale * 0.5),
                 (hx - flen * scale, hy + (fy_off + 1.2) * scale), 3.4 * scale)
        _pd.line(surf, pal["skin"], (hx, hy + fy_off * scale * 0.5),
                 (hx - flen * scale, hy + (fy_off + 1.2) * scale), 1.8 * scale)
    _shaded_oval(surf, hx, hy, 4.8 * scale, 4.2 * scale,
                 pal["skin"], pal["skin_d"], pal["skin_l"], pal["skin_o"], spec=False, outline_w=1.4)


def _draw_water_wake(surf, cx: float, cy: float, rx: float = 30.0, ry: float = 7.0):
    """泳池水面上的环形浪花与浅色波纹。"""
    _pd.ellipse(surf, (32, 108, 146), (cx - rx, cy - ry, rx * 2, ry * 2))
    _pd.ellipse(surf, (128, 202, 234), (cx - rx + 2, cy - ry + 1.5, (rx - 2) * 2, (ry - 1.5) * 2))
    _pd.ellipse(surf, (228, 246, 255), (cx - rx * 0.72, cy - ry * 0.35, rx * 1.44, ry * 0.7), 1)


def _zombie_body(surf, x, y, kind, t, eating, slow, flash, raged, pole, jump, smash, ducky=False, pole_base=None):
    ground = y + 40
    pal = _zombie_palette(kind, slow, raged, flash)

    air = min(1.0, -jump / 46.0) if jump < 0 else 0.0
    afloat = ducky or kind == "snorkel"
    if afloat:
        y += 2 + 2.4 * math.sin(t * 3)
        _draw_water_wake(surf, x + 2, y + 24, 37 + 3 * math.sin(t * 4), 7)
        if not eating:
            for i in range(3):
                phase = (t * 1.5 + i / 3) % 1
                _pd.circle(surf, (211, 248, 255), (x + 21 + phase * 28, y + 23 + i * 3), 3 - phase * 2)
    else:
        _ground_shadow(surf, x - 2, ground + 1, max(12, 26 - air * 9), max(4, 7.5 - air * 2.5))

    y = y + jump
    running = kind == "pole" and pole and not eating
    speed = 9.2 if eating else (8.4 if running else (9.8 if raged else 4.8))
    stride = t * speed
    swing = math.sin(stride)
    step = 0.0 if eating or air else math.cos(stride)
    lift = 8 if running else 5
    bob = 0 if afloat else abs(swing) * -2.2
    hunch = -3.5 if not running else -6.0

    feet_y = y + 40
    hip_x, hip_y = x + 2, y + 15 + bob

    if not afloat:
        # 1. 后腿与后脚
        p_back = -swing * 0.85 if not air else -0.6
        bk_knee = (hip_x - 4 + p_back * 5, y + 27 - air * 4)
        bk_foot = (hip_x - 7 + p_back * 9, feet_y - 2 - air * 6 - max(0, step)*lift)
        _shaded_capsule(surf, (hip_x - 3, hip_y), bk_knee, 5.0, 4.4,
                        pal["pants_d"], pal["pants_o"], pal["pants"], pal["pants_o"])
        _shaded_capsule(surf, bk_knee, bk_foot, 4.2, 3.6,
                        pal["pants_d"], pal["pants_o"], pal["pants"], pal["pants_o"])
        _draw_shoe(surf, bk_foot[0], bk_foot[1], pal, kind, flash)

    # 2. 后侧手臂（伸向前方）
    reach = math.sin(t * speed * 1.9) * 4.0 if eating else math.sin(t * speed) * 1.8
    sh_back = (x - 8 + hunch * 0.4, y - 9 + bob)
    el_back = (x - 22, y - 4 + bob + reach * 0.4)
    hd_back = (x - 35, y - 2 + bob + reach * 0.9)
    _shaded_capsule(surf, sh_back, el_back, 4.6, 4.0,
                    pal["coat_d"], pal["coat_o"], pal["coat"], pal["coat_o"])
    _shaded_capsule(surf, el_back, hd_back, 3.6, 3.0,
                    pal["skin_d"], pal["skin_o"], pal["skin"], pal["skin_o"])
    _draw_zombie_hand(surf, hd_back[0], hd_back[1], pal, 0.88)

    if not afloat:
        # 3. 前腿与前脚（带膝盖破洞）
        p_front = swing if not air else 0.65
        fr_knee = (hip_x + 4 + p_front * 5, y + 27 - air * 4)
        fr_foot = (hip_x + 6 + p_front * 9, feet_y - 1 - air * 6 + min(0, step)*lift)
        _shaded_capsule(surf, (hip_x + 3, hip_y), fr_knee, 5.4, 4.7,
                        pal["pants"], pal["pants_d"], pal["pants_l"], pal["pants_o"])
        _shaded_capsule(surf, fr_knee, fr_foot, 4.5, 3.9,
                        pal["pants"], pal["pants_d"], pal["pants_l"], pal["pants_o"])
        if kind != "pole":
            _pd.circle(surf, pal["skin_d"], (fr_knee[0] - 1.5, fr_knee[1]), 2.4)
        else:
            _pd.line(surf, C.WHITE, (fr_knee[0], fr_knee[1] + 2), (fr_foot[0], fr_foot[1] - 3), 2.2)
        _draw_shoe(surf, fr_foot[0], fr_foot[1], pal, kind, flash)

    # 4. 佝偻躯干：原版破烂褐西装 + 白衬衫领 + 飘动红领带
    tx, ty = x + hunch * 0.35, y + 2 + bob
    if kind == "giant":
        # 巨人宽厚倒三角肌肉上身 + 交叉皮带扣
        _shaded_oval(surf, tx + 3, ty - 2, 25, 22,
                     pal["coat"], pal["coat_d"], pal["coat_l"], pal["coat_o"], angle=-0.12, spec=False)
        _pd.line(surf, (58, 36, 20), (tx - 15, ty - 16), (tx + 15, ty + 14), 5)
        _pd.line(surf, (58, 36, 20), (tx + 14, ty - 16), (tx - 12, ty + 14), 5)
        _pd.rect(surf, (192, 168, 86), (tx - 4, ty - 4, 8, 8), border_radius=2)
    else:
        _shaded_oval(surf, tx, ty + 1, 16.5, 20.5,
                     pal["coat"], pal["coat_d"], pal["coat_l"], pal["coat_o"], angle=-0.10, spec=False)
        # 破烂衣摆锯齿
        hem = [
            (tx - 14, ty + 14), (tx - 10, ty + 22), (tx - 4, ty + 16),
            (tx + 2, ty + 23), (tx + 9, ty + 16), (tx + 14, ty + 21), (tx + 15, ty + 12),
        ]
        _pd.polygon(surf, pal["coat_o"], hem)
        _pd.polygon(surf, pal["coat_d"], [(px, py - 1.2) for px, py in hem])

        if kind == "pole":
            # 运动服黄白横条纹
            _pd.line(surf, _with_flash((252, 214, 68), flash), (tx - 13, ty + 2), (tx + 13, ty + 2), 4.5)
            _pd.line(surf, C.WHITE, (tx - 13, ty + 6), (tx + 13, ty + 6), 2.2)
        else:
            # 白色衬衫 V 领 + 翻领折线 + 红色长领带
            shirt_v = [(tx - 9, ty - 15), (tx + 2, ty - 15), (tx - 4, ty - 1)]
            _pd.polygon(surf, _with_flash((232, 228, 212), flash), shirt_v)
            _pd.lines(surf, pal["coat_o"], False, [(tx - 11, ty - 14), (tx - 4, ty - 1), (tx + 4, ty - 14)], 1.8)
            tie_sway = swing * 2.5
            tie = [
                (tx - 5, ty - 10), (tx - 2, ty - 10),
                (tx - 2 + tie_sway, ty + 10), (tx - 5 + tie_sway, ty + 13), (tx - 8 + tie_sway, ty + 9),
            ]
            _pd.polygon(surf, (88, 16, 16), tie)
            _pd.polygon(surf, _with_flash((204, 42, 38), flash),
                        [(px + 0.4, py) for px, py in tie])

    if kind == "snorkel":
        _draw_water_wake(surf, x, y + 19, 24, 5)
    elif ducky:
        # 原版泳池鸭子救生圈：明黄充气圆环 + 小黄鸭头
        _shaded_oval(surf, tx, ty + 16, 29, 10, (250, 204, 62), (190, 132, 20), (255, 238, 140),
                     (92, 58, 12), flash=flash, spec=False, outline_w=1.8)
        _shaded_oval(surf, tx - 28, ty + 13, 8.7, 7.2, (255, 220, 84), (204, 144, 22), (255, 246, 168),
                     (92, 58, 12), flash=flash, spec=False, outline_w=1.4)
        _pd.polygon(surf, (242, 132, 34), [(tx - 34, ty + 13), (tx - 43, ty + 15), (tx - 35, ty + 18)])
        _pd.circle(surf, (36, 30, 20), (tx - 31, ty + 12), 1.1)

    if kind == "pole" and pole:
        # Pivot a fixed-length shaft about its planted end. The grip moves with the wrist.
        foot = ((x if pole_base is None else pole_base) - 62, ground - 2)
        grip = (x - 28, y + 3 + bob - reach * 0.7)
        dx, dy = grip[0] - foot[0], grip[1] - foot[1]
        scale = 112 / math.hypot(dx, dy)
        end = (foot[0] + dx*scale, foot[1] + dy*scale)
        _shaded_capsule(surf, foot, end, 3.0, 2.6,
                        (212, 168, 96), (132, 92, 42), (248, 220, 154), (62, 40, 16), flash)
        _pd.line(surf, C.WHITE, _mix_pt(foot, end, 0.36), _mix_pt(foot, end, 0.53), 4.5)

    # 5. 头部：原版大脑壳 + 凹眼窝 + 一大一小凸黄眼 + 歪斜下巴与黄牙
    hx, hy = x - 6 + hunch * 0.5 + swing*1.8, y - 29 + bob
    jaw_open = (2.5 + 2.5 * abs(math.sin(t * 12.0))) if eating else (2.0 if raged else 0.8)

    # 下颚（先画，张嘴啃食会上下活动）
    _shaded_oval(surf, hx - 5, hy + 10 + jaw_open * 0.6, 11.8, 8.5,
                 pal["skin"], pal["skin_d"], pal["skin_l"], pal["skin_o"], spec=False, outline_w=1.8)
    # 头颅主球
    _shaded_oval(surf, hx, hy - 1, 18.0, 16.6,
                 pal["skin"], pal["skin_d"], pal["skin_l"], pal["skin_o"], angle=-0.08, spec=True, outline_w=2.0)
    # 侧面僵尸耳朵
    _shaded_oval(surf, hx + 16.0, hy + 1, 3.6, 5.2,
                 pal["skin"], pal["skin_d"], pal["skin_l"], pal["skin_o"], spec=False, outline_w=1.4)

    # 口腔与参差黄白牙齿
    mouth_h = 4.8 + jaw_open
    _pd.rect(surf, (46, 22, 24), (hx - 13.5, hy + 6.2, 14.5, mouth_h), border_radius=2)
    _pd.ellipse(surf, (156, 68, 76), (hx - 11, hy + 7.5 + jaw_open * 0.3, 9, 3.2))
    for tx_off, th in ((-11.5, 3.2), (-7.2, 3.8), (-3.0, 2.8)):
        _pd.rect(surf, (238, 232, 186), (hx + tx_off, hy + 6.4, 2.8, th), border_radius=1)

    # 紫灰黑眼圈 + 原版标志性一大一小凸眼球
    for ex, ey, er, px_off in ((hx - 8.5, hy - 2.2, 5.9, -1.0), (hx + 3.6, hy - 2.3, 4.8, -0.7)):
        _pd.circle(surf, _mix(pal["skin_d"], (82, 62, 86), 0.55), (ex, ey + 0.8), er + 1.8)
        sclera_c = (255, 214, 196) if raged else (252, 248, 210)
        pupil_c = (186, 20, 20) if raged else (22, 24, 18)
        _cartoon_eye(surf, ex, ey, er, er * 1.05, px_off, 0.2,
                     sclera=sclera_c, pupil=pupil_c, outline=pal["skin_o"], flash=flash)

    # 鼻孔与稀疏呆毛
    _pd.circle(surf, pal["skin_o"], (hx - 11.5, hy + 2.2), 1.1)
    _pd.circle(surf, pal["skin_o"], (hx - 9.2, hy + 2.5), 1.0)
    if raged or kind == "giant":
        _pd.line(surf, (36, 28, 22), (hx - 13, hy - 9), (hx - 3, hy - 5), 2.8)
        _pd.line(surf, (36, 28, 22), (hx + 9, hy - 10), (hx + 1, hy - 6), 2.8)

    if kind == "paper":
        # 读报老头两侧灰白蓬松头发 + 鼻梁圆框老花镜
        for side_x in (hx + 11, hx + 14):
            _pd.circle(surf, (206, 208, 212), (side_x, hy - 5), 4.5)
        tilt_g = 2.5 if raged else 0.0
        _pd.circle(surf, (58, 48, 40), (hx - 8.0, hy - 1.0 + tilt_g), 5.6, 1.6)
        _pd.circle(surf, (58, 48, 40), (hx + 3.0, hy - 2.0), 4.6, 1.6)
        _pd.line(surf, (58, 48, 40), (hx - 2.4, hy - 1.5), (hx - 1.4, hy - 2.0), 1.6)
    elif kind not in ("cone", "bucket", "pole", "snorkel"):
        for i, dx in enumerate((-3, 2, 7, 11)):
            _pd.lines(surf, (46, 42, 34), False,
                      [(hx + dx, hy - 14), (hx + dx - 1 + i, hy - 20), (hx + dx + 2, hy - 23)], 1.8)

    # 6. 头饰：立体路障 / 镀锌铁桶 / 撑杆运动发带 / 潜水面镜呼吸管
    if kind == "cone":
        _draw_traffic_cone(surf, hx - 1, hy - 13, flash)
    elif kind == "bucket":
        _draw_metal_bucket(surf, hx - 1, hy - 13, flash)
    elif kind == "snorkel":
        # 潜水镜与黄色呼吸管
        _pd.rect(surf, (28, 44, 54), (hx - 15, hy - 9, 29, 14), border_radius=5)
        _pd.rect(surf, (132, 206, 236), (hx - 13, hy - 7, 25, 10), border_radius=4)
        _pd.rect(surf, (28, 44, 54), (hx - 15, hy - 9, 29, 14), 2.2, border_radius=5)
        _pd.lines(surf, (40, 50, 58), False, [(hx + 14, hy + 11), (hx + 20, hy + 6), (hx + 20, hy - 22)], 4.4)
        _pd.lines(surf, (250, 202, 66), False, [(hx + 14, hy + 11), (hx + 20, hy + 6), (hx + 20, hy - 22)], 2.2)
        _pd.circle(surf, (40, 50, 58), (hx + 20, hy - 23), 3.4)
        _pd.circle(surf, (250, 202, 66), (hx + 20, hy - 23), 2.2)
    elif kind == "pole":
        # 飘逸棕长发与红白运动发带
        _pd.polygon(surf, (108, 66, 36),
                    [(hx + 6, hy - 14), (hx + 24, hy - 10), (hx + 20, hy - 2), (hx + 10, hy - 4)])
        _pd.rect(surf, C.WHITE, (hx - 15.5, hy - 13, 31, 5.5), border_radius=2)
        _pd.rect(surf, (214, 48, 42), (hx - 15.5, hy - 11.5, 31, 2.5))
        _pd.rect(surf, (46, 36, 32), (hx - 15.5, hy - 13, 31, 5.5), 1.4, border_radius=2)

    _gear(surf, hx, hy, kind, swing, raged)

    # 7. 前侧手臂与手持道具（旗帜 / 撑杆 / 报纸 / 巨人电线杆巨棒）
    sh_front = (x + 5 + hunch * 0.3, y - 6 + bob)
    el_front = (x - 12, y + 1 + bob - reach * 0.3)
    hd_front = (x - 28, y + 3 + bob - reach * 0.7)
    if kind == "giant":
        sh_front = (x + 9, y - 8 + bob)
        el_front = (x - 8, y - 2 + bob)
        hd_front = (x - 24, y + 2 + bob)

    _shaded_capsule(surf, sh_front, el_front, 5.2 if kind != "giant" else 7.2,
                    4.4 if kind != "giant" else 6.2,
                    pal["coat"], pal["coat_d"], pal["coat_l"], pal["coat_o"])
    _shaded_capsule(surf, el_front, hd_front, 4.0 if kind != "giant" else 6.0,
                    3.4 if kind != "giant" else 5.2,
                    pal["skin"], pal["skin_d"], pal["skin_l"], pal["skin_o"])
    _draw_zombie_hand(surf, hd_front[0], hd_front[1], pal, 1.15 if kind == "giant" else 0.95)

    if kind == "flag":
        _draw_brain_flag(surf, hd_front[0] - 4, hd_front[1] + 6, t, flash)
    elif kind == "paper":
        if not raged:
            _draw_newspaper(surf, hd_front[0] - 24, hd_front[1] - 20, flash)
            _draw_zombie_hand(surf, hd_front[0] - 6, hd_front[1] + 1, pal, 0.9)
        else:
            # 报纸被击碎后的怒气红符号与飘散碎纸片
            for i in range(4):
                k = (t * 1.5 + i * 0.25) % 1.0
                px, py = x - 26 - i * 8 + k * 7, y - 24 + k * 54
                _pd.polygon(surf, (242, 236, 216), [(px, py), (px + 6, py - 2), (px + 3, py + 5)])
    elif kind == "giant":
        _draw_telephone_club(surf, hd_front[0], hd_front[1], t, eating, smash, flash)

    if slow:
        for ox, oy in ((15, -54), (-18, -46)):
            _pd.circle(surf, (214, 246, 255), (x + ox, y + oy), 3.2)
            _pd.circle(surf, (86, 168, 220), (x + ox, y + oy), 3.2, 1.2)


def _draw_traffic_cone(surf, cx: float, base_y: float, flash: float):
    out = _with_flash((92, 38, 10), flash)
    # 方形底座边沿
    flange = [(cx - 20, base_y + 1), (cx + 18, base_y - 1), (cx + 14, base_y + 6), (cx - 17, base_y + 6)]
    _pd.polygon(surf, out, flange)
    _pd.polygon(surf, _with_flash((218, 98, 24), flash),
                [(cx - 18, base_y + 1.5), (cx + 16, base_y), (cx + 13, base_y + 4.5), (cx - 15, base_y + 4.5)])
    # 锥体多层立体明暗 + 白色反光环
    cone = [(cx - 15, base_y + 2), (cx + 13, base_y + 1), (cx + 2, base_y - 29), (cx - 3, base_y - 29)]
    _pd.polygon(surf, out, cone)
    _pd.polygon(surf, _with_flash((196, 82, 18), flash), cone)
    _pd.polygon(surf, _with_flash((246, 128, 30), flash),
                [(cx - 14, base_y + 2), (cx + 4, base_y + 1.5), (cx + 0.5, base_y - 28), (cx - 2.8, base_y - 28)])
    _pd.polygon(surf, _with_flash((255, 178, 76), flash),
                [(cx - 11, base_y + 1), (cx - 4, base_y + 1), (cx - 1, base_y - 27), (cx - 2.5, base_y - 27)])
    stripe = [(cx - 9.5, base_y - 10), (cx + 7.8, base_y - 11), (cx + 5.4, base_y - 17), (cx - 7.4, base_y - 16)]
    _pd.polygon(surf, _with_flash((246, 244, 236), flash), stripe)
    _pd.polygon(surf, out, cone, 2.0)


def _draw_metal_bucket(surf, cx: float, base_y: float, flash: float):
    out = _with_flash((54, 58, 66), flash)
    body = [(cx - 16, base_y + 2), (cx + 16, base_y), (cx + 14, base_y - 23), (cx - 14, base_y - 22)]
    _pd.polygon(surf, out, body)
    _pd.polygon(surf, _with_flash((128, 134, 144), flash), body)
    # 金属柱面反光带与暗部
    _pd.polygon(surf, _with_flash((96, 102, 112), flash),
                [(cx + 6, base_y + 0.5), (cx + 15, base_y), (cx + 13, base_y - 22.5), (cx + 5, base_y - 22.5)])
    _pd.polygon(surf, _with_flash((216, 222, 232), flash),
                [(cx - 11, base_y + 1.5), (cx - 4, base_y + 1), (cx - 3, base_y - 22), (cx - 9.5, base_y - 22)])
    # 原版铁桶上的红油漆污渍
    _pd.polygon(surf, _with_flash((196, 52, 44), flash),
                [(cx + 1, base_y - 15), (cx + 8, base_y - 13), (cx + 6, base_y - 5), (cx + 2, base_y - 7)])
    _pd.polygon(surf, out, body, 2.0)
    # 顶部与底部卷边 + 铁丝提手
    _pd.ellipse(surf, _with_flash((176, 182, 192), flash), (cx - 14.5, base_y - 26, 29, 7))
    _pd.ellipse(surf, out, (cx - 14.5, base_y - 26, 29, 7), 1.8)
    _pd.line(surf, out, (cx - 17, base_y + 2), (cx + 17, base_y), 3.2)
    _pd.lines(surf, (72, 76, 84), False,
              [(cx - 14, base_y - 12), (cx - 17, base_y + 5), (cx - 3, base_y + 8), (cx + 10, base_y - 4)], 2.0)


def _draw_brain_flag(surf, x: float, y: float, t: float, flash: float):
    # 高举过头顶的木质旗杆（不遮挡僵尸面部）
    _shaded_capsule(surf, (x, y + 8), (x, y - 76), 2.5, 2.2,
                    (172, 124, 72), (104, 68, 34), (224, 182, 122), (52, 32, 14), flash)
    _pd.circle(surf, (226, 186, 84), (x, y - 78), 3.4)
    # 随风飘动的破边红旗 + 粉色脑子图案
    w1 = math.sin(t * 6.0) * 2.5
    w2 = math.cos(t * 6.0) * 3.2
    flag = [
        (x + 2, y - 75), (x + 19, y - 73 + w1), (x + 36, y - 70 + w2),
        (x + 30, y - 62 + w2), (x + 35, y - 54 + w2), (x + 18, y - 56 + w1), (x + 2, y - 55),
    ]
    _pd.polygon(surf, (92, 18, 18), flag)
    _pd.polygon(surf, _with_flash((208, 48, 44), flash), flag)
    _pd.polygon(surf, (92, 18, 18), flag, 1.8)
    bx, by = x + 17, y - 65 + w1 * 0.7
    _shaded_oval(surf, bx, by, 6.2, 4.6, (244, 152, 172), (186, 88, 112),
                 (255, 210, 222), (108, 40, 56), flash=flash, spec=False, outline_w=1.2)
    _pd.line(surf, (156, 68, 88), (bx - 3, by), (bx + 3, by), 1.2)


def _draw_newspaper(surf, x: float, y: float, flash: float):
    rect = pygame.Rect(x, y, 28, 36)
    _pd.rect(surf, (58, 50, 40), rect.inflate(3, 3), border_radius=3)
    _pd.rect(surf, _with_flash((240, 234, 214), flash), rect, border_radius=2)
    _pd.line(surf, (186, 178, 158), (rect.centerx, rect.top + 3), (rect.centerx, rect.bottom - 3), 1.4)
    _pd.rect(surf, (72, 68, 60), (x + 4, y + 4, 20, 4.5))
    _pd.rect(surf, (132, 152, 116), (x + 4, y + 11, 9, 10))
    for r_i in range(4):
        _pd.line(surf, (138, 132, 118), (x + 15, y + 12 + r_i * 4), (x + 24, y + 12 + r_i * 4), 1.6)
    for r_i in range(2):
        _pd.line(surf, (138, 132, 118), (x + 4, y + 25 + r_i * 4), (x + 24, y + 25 + r_i * 4), 1.6)


def _draw_telephone_club(surf, px: float, py: float, t: float, eating: bool, smash: float, flash: float):
    """原版伽刚特尔标志性武器：带横担与陶瓷绝缘子的整根木电线杆！"""
    if eating:
        phase = max(0.0, min(1.0, smash))
        ang = (2.15 + (3.95 - 2.15) * phase / 0.78) if phase < 0.78 else (3.95 - (3.95 - 1.85) * (phase - 0.78) / 0.22)
    else:
        ang = 2.25 + 0.08 * math.sin(t * 2.2)

    ca, sa = math.cos(ang), math.sin(ang)
    ex, ey = px + ca * 56, py + sa * 56
    bx, by = px - ca * 10, py - sa * 10
    _shaded_capsule(surf, (bx, by), (ex, ey), 4.6, 6.4,
                    (138, 92, 48), (78, 48, 22), (192, 144, 88), (42, 24, 10), flash)
    # 电线杆顶端横木担与两颗青瓷绝缘子
    cx_arm, cy_arm = px + ca * 46, py + sa * 46
    nx, ny = -sa, ca
    a0 = (cx_arm - nx * 13, cy_arm - ny * 13)
    a1 = (cx_arm + nx * 13, cy_arm + ny * 13)
    _shaded_capsule(surf, a0, a1, 3.0, 3.0,
                    (124, 80, 40), (68, 42, 18), (178, 128, 76), (38, 22, 10), flash)
    for pt in (a0, a1):
        _shaded_oval(surf, pt[0] + ca * 3.5, pt[1] + sa * 3.5, 3.4, 3.4,
                     (138, 206, 214), (68, 128, 142), (222, 250, 255), (34, 68, 78),
                     flash=flash, spec=False, outline_w=1.2)


def draw_zombie_head(surf, cx, cy, r=10.0):
    """波次进度条上的精致立体僵尸头像滑块。"""
    _ssaa(surf, cx, cy, r * 1.7, r * 1.7, r * 1.7, r * 1.7, _zombie_head_body, cx, cy, r,
          bg=(120, 148, 92), cache_key=("zhead", round(r, 1)))


def _zombie_head_body(surf, cx, cy, r):
    _shaded_oval(surf, cx, cy, r, r * 0.96,
                 (144, 172, 114), (92, 118, 68), (192, 218, 158), (36, 48, 26), outline_w=1.8)
    _cartoon_eye(surf, cx - r * 0.34, cy - r * 0.12, r * 0.32, r * 0.34, -0.4, 0.0,
                 sclera=(255, 248, 204), outline=(36, 48, 26))
    _cartoon_eye(surf, cx + r * 0.30, cy - r * 0.14, r * 0.25, r * 0.27, -0.3, 0.0,
                 sclera=(255, 248, 204), outline=(36, 48, 26))
    _pd.rect(surf, (46, 24, 24), (cx - r * 0.42, cy + r * 0.34, r * 0.84, r * 0.28), border_radius=1)
    _pd.rect(surf, (238, 232, 186), (cx - r * 0.28, cy + r * 0.34, r * 0.18, r * 0.18))
    _pd.rect(surf, (238, 232, 186), (cx + r * 0.08, cy + r * 0.34, r * 0.18, r * 0.18))


def draw_water_icon(surf, cx, cy, r=10.0):
    """泳池关卡石碑徽章：碧蓝水波与漂浮小睡莲。"""
    _ssaa(surf, cx, cy, r * 1.7, r * 1.7, r * 1.7, r * 1.7, _water_icon_body, cx, cy, r,
          bg=(64, 160, 208), cache_key=("watericon", round(r, 1)))


def _water_icon_body(surf, cx, cy, r):
    _shaded_oval(surf, cx, cy, r, r * 0.96, (84, 178, 226), (28, 104, 164), (172, 232, 250),
                 (18, 58, 92), outline_w=1.8)
    for oy in (-r * 0.34, r * 0.10, r * 0.52):
        pts = [(cx + math.cos(-math.pi + k * math.pi / 8) * r * 0.72,
                cy + oy + math.sin(-math.pi + k * math.pi / 8) * r * 0.14) for k in range(9)]
        _pd.lines(surf, (224, 248, 255), False, pts, max(1.4, r * 0.11))
    _shaded_oval(surf, cx - r * 0.14, cy + r * 0.20, r * 0.42, r * 0.18,
                 (92, 186, 72), (42, 118, 44), (162, 232, 106), (20, 68, 30),
                 spec=False, outline_w=1.2)
    _pd.circle(surf, (255, 176, 208), (cx + r * 0.14, cy + r * 0.12), max(1.5, r * 0.12))


# ---------------- 割草机 / 泳池清洁车 / 能量豆 / 铁铲 ----------------
def draw_mower(surf, x, y, running=False, t=0.0, pool=False):
    tq = int((t % 6.283) * 20) if running else 0
    _ssaa(surf, x, y, 38, 36, 36, 22, _mower_body, x, y, running, tq / 20.0, pool,
          bg=(176, 38, 32), cache_key=("mower", running, tq, pool))


def _mower_body(surf, x, y, running, t, pool=False):
    if pool:
        _draw_water_wake(surf, x, y + 12, 30, 8)
    else:
        _ground_shadow(surf, x, y + 13, 27, 6)
    vib = math.sin(t * 42) * 0.9 if running else 0.0
    by = y + vib

    # 镀铬双推把与横握把（泳池清洁车为蓝白配色）
    _pd.lines(surf, (46, 50, 58), False, [(x - 14, by - 8), (x - 31, by - 29), (x - 24, by - 31)], 5.0)
    _pd.lines(surf, (198, 206, 218), False, [(x - 14, by - 8), (x - 31, by - 29), (x - 24, by - 31)], 2.4)
    _pd.line(surf, (44, 142, 212) if pool else (196, 40, 34), (x - 33, by - 28), (x - 23, by - 32), 4.2)

    # 银色前保险杠与高速旋转刀盘
    spin = t * 26 if running else 0.4
    for i in range(3):
        a = spin + i * math.pi / 3
        _pd.line(surf, (214, 220, 228), (x + 17, by + 4),
                 (x + 17 + math.cos(a) * 11, by + 4 + math.sin(a) * 5.5), 3.0)

    # 立体金属机壳底盘
    chassis = [(x - 23, by + 7), (x + 22, by + 7), (x + 20, by - 7), (x - 19, by - 9)]
    main_c, dark_c, hi_c = ((42, 126, 198), (16, 50, 86), (112, 198, 246)) if pool else \
        ((196, 38, 32), (58, 14, 14), (242, 92, 78))
    _pd.polygon(surf, dark_c, chassis)
    _pd.polygon(surf, main_c, chassis)
    _pd.polygon(surf, hi_c, [(x - 18, by - 7), (x + 17, by - 6), (x + 15, by - 1), (x - 19, by - 1)])
    _pd.polygon(surf, dark_c, chassis, 2.0)
    if pool:
        # 水面清洁车的白色浮筒护裙
        _shaded_oval(surf, x, by + 13, 27, 6.5, (236, 244, 250), (150, 178, 198), (255, 255, 255),
                     (36, 66, 92), spec=False, outline_w=1.6)

    # 顶部银黑发动机罩与黄色拉绳盖
    _shaded_oval(surf, x - 2, by - 12, 11.5, 6.5,
                 (92, 98, 108), (48, 52, 60), (176, 184, 196), (28, 30, 36), spec=False, outline_w=1.6)
    _shaded_oval(surf, x - 2, by - 15, 6.5, 3.6,
                 (236, 186, 46), (168, 118, 18), (255, 232, 132), (68, 44, 10), spec=False, outline_w=1.3)
    # 排气管突突白烟
    if running:
        for i in range(2):
            k = (t * 4 + i * 0.5) % 1.0
            _pd.circle(surf, (235, 238, 242, int(170 * (1 - k))),
                       (x - 12 - k * 14, by - 18 - k * 12), 3 + k * 4)

    if pool:
        _mower_parts(surf, x, by, spin, True)
        return

    # 前后黑色橡胶轮胎 + 黄色轮毂
    for wx, wr in ((x - 14, 8.2), (x + 13, 7.2)):
        _shaded_oval(surf, wx, y + 8, wr, wr,
                     (56, 58, 66), (28, 30, 36), (108, 112, 124), (18, 20, 24), spec=False, outline_w=1.5)
        _shaded_oval(surf, wx, y + 8, wr * 0.48, wr * 0.48,
                     (242, 196, 54), (172, 122, 18), (255, 238, 142), (64, 42, 10), spec=False, outline_w=1.1)


    _mower_parts(surf, x, by, spin, False)


def _mower_parts(surf, x, y, spin, pool):
    steel = (45, 60, 79)
    chrome = (202, 224, 232)
    brass = (254, 207, 62)
    _stroke(surf, x+15, y-9, x+21, y-14, steel, 6)
    _stroke(surf, x+15, y-9, x+21, y-14, chrome, 3)
    _stroke(surf, x+17, y-15, x+23, y-13, steel, 3)
    for i in range(-1, 2):
        _stroke(surf, x+i*4-1, y-5, x+i*4-2, y+2, steel, 2.8)
    _pin(surf, x+20, y-2, 4, steel)
    _pin(surf, x+21, y-3, 2.8, (255, 247, 160))
    if pool:
        for s in (-1, 1):
            _pin(surf, x+s*16, y+5, 6.5, steel)
            _pin(surf, x+s*16, y+5, 5, (73, 157, 240))
            for i in range(3):
                a = spin+i*math.tau/3
                _stroke(surf, x+s*16, y+5, x+s*16+4*math.cos(a), y+5+4*math.sin(a), chrome, 2)
        _stroke(surf, x-12, y+10, x+12, y+10, steel, 3)
        _stroke(surf, x-7, y+14, x+7, y+14, (55, 148, 213), 2)
    else:
        for s in (-1, 1):
            for i in range(5):
                a = spin+i*math.tau/5
                _pin(surf, x+s*13.5-0.5+5.7*math.cos(a), y+8+5.7*math.sin(a), 1, chrome)
            _pin(surf, x+s*13.5-0.5, y+8, 2, brass)

def _spade(surf, x, y):
    _stroke(surf, x-3, y+4, x-11, y+23, (77, 98, 122), 2)
    _stroke(surf, x-1, y+5, x-9, y+22, (247, 255, 255), 1.6)
    _stroke(surf, x-5, y+3, x+1, y-5, (53, 56, 68), 8)
    _stroke(surf, x-5, y+3, x+1, y-5, (140, 158, 184), 5)
    _pin(surf, x-3, y, 1.6, (255, 224, 138))


def draw_food_icon(surf, cx, cy, r=16.0, t=0.0):
    """原版能量豆（叶绿素）：晶莹翠绿能量球 + 内部发光新芽叶片与环绕星点。"""
    ext = r * 1.85
    tq = int((t % 6.283) * 14)
    _ssaa(surf, cx, cy, ext, ext, ext, ext, _food_body, cx, cy, r, tq / 14.0,
          bg=(64, 210, 96), cache_key=("food", round(r, 1), tq))


def _food_body(surf, cx, cy, r, t):
    glow = 0.5 + 0.5 * math.sin(t * 3.6)
    _pd.circle(surf, (126, 255, 142, int(28 + 28 * glow)), (cx, cy), r * 1.55)
    _shaded_oval(surf, cx, cy, r, r,
                 base=(62, 206, 92), dark=(24, 122, 48),
                 light=(184, 255, 172), outline=(16, 74, 28), outline_w=1.8)
    # 球体内部发光嫩叶徽记
    _plump_leaf(surf, cx - r * 0.43, cy + r * 0.36, -0.72, r * 1.14, r * 0.7,
                base=(214, 255, 120), dark=(124, 216, 62),
                light=(255, 255, 224), outline=(32, 116, 42), curl=-0.12)
    for i in range(3):
        a = t * 1.9 + i * 2.09
        _pd.circle(surf, (232, 255, 204),
                   (cx + math.cos(a) * r * 1.18, cy + math.sin(a) * r * 0.82), max(1.1, r * 0.10))


def draw_shovel_icon(surf, cx, cy, scale=1.0):
    _ssaa(surf, cx, cy, 34, 34, 36, 36, _shovel_body, cx, cy, scale, size=scale,
          bg=(156, 166, 180), cache_key=("shovel", round(scale, 2)))


def _shovel_body(surf, cx, cy, scale):
    # D 字红色/木质握柄 + 白蜡木铲柄 + 抛光斜面钢铲头
    top = (cx + 14, cy - 22)
    neck = (cx - 3, cy + 1)
    _shaded_capsule(surf, top, neck, 3.6, 3.2,
                    (192, 138, 78), (116, 76, 36), (238, 194, 134), (52, 32, 14))
    h0 = (top[0] - 6, top[1] - 6)
    h1 = (top[0] + 8, top[1] + 4)
    _shaded_capsule(surf, h0, h1, 3.6, 3.6,
                    (188, 46, 38), (118, 22, 18), (242, 108, 96), (48, 14, 12))

    blade = [
        (cx - 13, cy - 2), (cx + 7, cy + 10),
        (cx + 2, cy + 22), (cx - 11, cy + 28),
        (cx - 19, cy + 18), (cx - 21, cy + 7),
    ]
    _pd.polygon(surf, (46, 52, 62), blade)
    _pd.polygon(surf, (152, 162, 178), blade)
    _pd.polygon(surf, (218, 226, 238),
                [(cx - 12, cy + 1), (cx - 1, cy + 8), (cx - 10, cy + 25), (cx - 18, cy + 15)])
    _pd.polygon(surf, C.WHITE,
                [(cx - 12, cy + 3), (cx - 6, cy + 7), (cx - 14, cy + 18)])
    _pd.polygon(surf, (46, 52, 62), blade, 2.0)
    _spade(surf, cx, cy)


# ---------------- 种子卡包与预览缓存 ----------------
_icons: dict[tuple, pygame.Surface] = {}
_previews: dict[tuple[str, float, bool], pygame.Surface] = {}


def plant_icon(kind: str, box_w: int, box_h: int) -> pygame.Surface:
    """裁掉透明空白、按比例缩放进卡包插画框的植物高清立绘。"""
    key = (kind, box_w, box_h)
    img = _icons.get(key)
    if img is None:
        base = pygame.Surface((164, 176), pygame.SRCALPHA)
        draw_plant(base, kind, 82, 88, t=0.35, shadow=False, aux=float(kind == "mine"))
        bounds = pygame.mask.from_surface(base).get_bounding_rects()
        rect = bounds[0].unionall(bounds[1:]) if len(bounds) > 1 else bounds[0]
        crop = base.subsurface(rect)
        k = min(box_w / rect.w, box_h / rect.h, 1.15)
        size = (max(1, int(rect.w * k)), max(1, int(rect.h * k)))
        img = pygame.transform.smoothscale(crop, size)
        _icons[key] = img
    return img


def plant_sprite(kind: str, scale: float = 0.62, shadow: bool = True) -> pygame.Surface:
    key = (kind, scale, shadow)
    img = _previews.get(key)
    if img is None:
        base = pygame.Surface((C.CELL_W, C.CELL_H), pygame.SRCALPHA)
        draw_plant(base, kind, C.CELL_W / 2, C.CELL_H / 2, t=0.0, shadow=shadow, aux=float(kind == "mine"))
        img = pygame.transform.smoothscale(base, (int(C.CELL_W * scale), int(C.CELL_H * scale)))
        _previews[key] = img
    return img


def plant_preview(kind: str, scale: float = 0.62) -> pygame.Surface:
    return plant_sprite(kind, scale)


# ---------------- 原版前院草坪 / 后院泳池、庭院门廊、木栅栏与街道场景 ----------------
def make_background(pool: bool = False) -> pygame.Surface:
    """一次性精绘 1200x760 原版白天前院（或后院泳池）立体场景并缓存。"""
    surf = pygame.Surface((C.SCREEN_W, C.SCREEN_H))
    rnd = random.Random(42)

    # 1. 顶部晴朗蓝天、后院木栅栏与繁茂灌木林（y = 0..144）
    _vgrad(surf, (0, 0, C.SCREEN_W, C.BOARD_Y + 8), (118, 196, 246), (182, 228, 252))
    for cx_c, cy_c, cr in ((980, 32, 26), (1012, 28, 32), (1044, 34, 24), (620, 24, 22), (648, 22, 28)):
        pygame.draw.circle(surf, (245, 252, 255), (cx_c, cy_c), cr)

    # 远景树冠与后院横梁木栅栏
    for bx in range(180, 1140, 56):
        bh = rnd.randint(36, 58)
        pygame.draw.circle(surf, (58, 122, 44), (bx, 74), bh)
        pygame.draw.circle(surf, (78, 148, 54), (bx - 8, 66), int(bh * 0.78))

    fence_top = 56
    fence_bot = C.BOARD_Y - 10
    pygame.draw.rect(surf, (112, 74, 42), (168, fence_top + 14, 956, 8))
    pygame.draw.rect(surf, (112, 74, 42), (168, fence_bot - 18, 956, 8))
    for px in range(174, 1120, 26):
        w = 22
        top_y = fence_top + (px % 3) * 2
        plank = [(px, fence_bot), (px, top_y + 8), (px + w // 2, top_y), (px + w, top_y + 8), (px + w, fence_bot)]
        shade = rnd.randint(-8, 8)
        wood = (168 + shade, 122 + shade, 76 + shade // 2)
        pygame.draw.polygon(surf, wood, plank)
        pygame.draw.line(surf, (196 + shade, 150 + shade, 98), (px + 3, top_y + 8), (px + 3, fence_bot), 2)
        pygame.draw.polygon(surf, (96, 62, 34), plank, 2)

    # 栅栏脚下的自然层叠灌木丛与小白花
    bx = 196
    while bx < 1128:
        r = rnd.randint(20, 28)
        by = C.BOARD_Y - rnd.randint(4, 10)
        pygame.draw.circle(surf, (36, 88, 26), (bx, by), r + 3)
        pygame.draw.circle(surf, (62, 136, 40), (bx, by - 1), r)
        pygame.draw.circle(surf, (96, 176, 58), (bx - 5, by - 7), int(r * 0.58))
        if rnd.random() < 0.36:
            fx, fy = bx + rnd.randint(-10, 10), by - rnd.randint(2, 10)
            pygame.draw.circle(surf, (255, 248, 224), (fx, fy), 4)
            pygame.draw.circle(surf, (255, 196, 46), (fx, fy), 2)
        bx += rnd.randint(22, 32)

    # 2. 右侧人行道水泥路缘石与柏油马路（x = 1104..1200）
    _draw_street(surf, rnd)

    # 3. 中央 9x5 立体草皮卷草坪或后院泳池（x = 240..1104, y = 140..700）
    if pool:
        _draw_pool(surf, rnd)
    else:
        _draw_lawn(surf, rnd)

    # 4. 左侧庭院木屋、红瓦屋檐、木门廊、花箱窗户与青石板小径（x = 0..240）
    _draw_house_and_patio(surf, rnd)

    # 5. 底部前景自然层叠树篱暗部压边（y = 704..760），衬托底栏文字与波次进度条
    _vgrad(surf, (0, C.BOARD_BOTTOM + 6, C.SCREEN_W, C.SCREEN_H - C.BOARD_BOTTOM - 6),
           (32, 62, 24), (18, 36, 14))
    bx = 8
    while bx < C.SCREEN_W + 24:
        r = rnd.randint(18, 28)
        by = C.BOARD_BOTTOM + rnd.randint(10, 18)
        pygame.draw.circle(surf, (38, 78, 28), (bx, by), r)
        pygame.draw.circle(surf, (56, 108, 38), (bx - 4, by - 4), int(r * 0.62))
        bx += rnd.randint(20, 30)
    pygame.draw.rect(surf, (20, 40, 15), (0, C.BOARD_BOTTOM + 18, C.SCREEN_W, C.SCREEN_H - C.BOARD_BOTTOM - 18))
    pygame.draw.line(surf, (26, 52, 18), (0, C.BOARD_BOTTOM + 6), (C.SCREEN_W, C.BOARD_BOTTOM + 6), 3)
    _landscape(surf, pool)
    return surf


def _landscape(surf, pool):
    """Baked edge tufts and flower boxes leave the middle of each tile clear."""
    rnd = random.Random(79)
    for row in range(C.ROWS):
        if pool and row in C.WATER_ROWS:
            continue
        for col in range(C.COLS):
            x0, y0 = C.BOARD_X + col*C.CELL_W, C.BOARD_Y + row*C.CELL_H
            for _ in range(4):
                x = x0 + rnd.randint(10, C.CELL_W-10)
                y = y0 + rnd.choice((16, 23, C.CELL_H-11)) + rnd.randint(-5, 5)
                for s in (-1, 1):
                    dy = rnd.randint(5, 10)
                    _stroke(surf, x, y, x+5*s, y-dy, (75, 150, 57), 3)
                    _stroke(surf, x, y-2, x+5*s, y-dy, (143, 201, 77), 2)
    for edge in (129, 702):
        for x in range(241, 1100, 17):
            y = edge + rnd.randint(-5, 5)
            for s in (-1, 1):
                _plump_leaf(surf, x, y, -1.6+s*0.95, 14, 10, (90, 162, 49), (46, 115, 45),
                            (163, 212, 74), (39, 99, 38))
            if rnd.random() < 0.28:
                _blossom(surf, x, y-1, (255, 244, 187), 2)
    for y in (275, 499):
        for i in range(5):
            x = 79 + 12*i
            _blossom(surf, x, y - 6*(i%2), (255, 111, 91) if i%2 else (255, 228, 116), 3)


def _blossom(surf, x, y, color, radius):
    for i in range(5):
        a = i*math.tau/5
        _pin(surf, x+radius*math.cos(a), y+radius*math.sin(a), radius, color)
    _pin(surf, x, y, radius*0.9, (228, 136, 37))


_LAWN_ROW_TONES = (
    ((122, 198, 66), (108, 184, 56)),
    ((110, 186, 56), (96, 172, 48)),
    ((124, 200, 68), (110, 186, 58)),
    ((108, 184, 54), (94, 170, 46)),
    ((120, 196, 64), (106, 182, 54)),
)

_POOL_GRASS_TONES = (
    ((116, 192, 66), (102, 178, 56)),
    ((106, 182, 58), (92, 168, 50)),
    ((112, 188, 62), (98, 174, 54)),
)


def _draw_grass_row(surf: pygame.Surface, rnd: random.Random, row: int, y0: int, tones) -> None:
    for c in range(C.COLS):
        x0 = C.BOARD_X + c * C.CELL_W
        base = tones[(row + c) % 2]
        top_c = _mix(base, (176, 236, 102), 0.14)
        bot_c = _mix(base, (58, 122, 30), 0.14)
        _vgrad(surf, (x0, y0, C.CELL_W, C.CELL_H), top_c, bot_c)

        # 细腻草丝纹理与三叶草细节
        for _ in range(11):
            gx = rnd.randint(x0 + 5, x0 + C.CELL_W - 6)
            gy = rnd.randint(y0 + 10, y0 + C.CELL_H - 5)
            blade_c = _mix(base, (186, 242, 112) if rnd.random() < 0.55 else (56, 124, 28), 0.28)
            for k in (-2, 0, 2):
                pygame.draw.line(surf, blade_c, (gx + k, gy),
                                 (gx + int(k * 1.6), gy - rnd.randint(4, 8)), 1)
        if rnd.random() < 0.22:
            cx_cl = rnd.randint(x0 + 14, x0 + C.CELL_W - 14)
            cy_cl = rnd.randint(y0 + 16, y0 + C.CELL_H - 14)
            cc = _mix(base, (64, 138, 34), 0.35)
            for ca in (0, 2.1, 4.2):
                pygame.draw.circle(surf, cc, (int(cx_cl + math.cos(ca) * 2.5),
                                              int(cy_cl + math.sin(ca) * 2.5)), 2)


def _draw_lawn(surf: pygame.Surface, rnd: random.Random):
    # 草坪泥土厚边与立体阴影槽
    outer = pygame.Rect(C.BOARD_X - 10, C.BOARD_Y - 8, C.BOARD_W + 20, C.BOARD_H + 18)
    pygame.draw.rect(surf, (42, 74, 26), outer.move(0, 4), border_radius=10)
    pygame.draw.rect(surf, (106, 74, 42), outer, border_radius=9)
    pygame.draw.rect(surf, (64, 118, 38), outer.inflate(-6, -6), border_radius=7)

    # 原版交错修剪草皮卷：行向明暗条带 + 列向柔和棋盘层次
    for r in range(C.ROWS):
        y0 = C.BOARD_Y + r * C.CELL_H
        _draw_grass_row(surf, rnd, r, y0, _LAWN_ROW_TONES[r])
        # 草皮卷之间的柔和压痕过渡
        if r > 0:
            pygame.draw.line(surf, (76, 142, 38), (C.BOARD_X, y0), (C.BOARD_RIGHT, y0), 1)
            pygame.draw.line(surf, (144, 214, 84), (C.BOARD_X, y0 + 1), (C.BOARD_RIGHT, y0 + 1), 1)

    # 栅栏投在第一行草坪顶部的柔和日照阴影
    shade = pygame.Surface((C.BOARD_W, 14), pygame.SRCALPHA)
    shade.fill((20, 52, 14, 42))
    surf.blit(shade, (C.BOARD_X, C.BOARD_Y))


def _draw_pool(surf: pygame.Surface, rnd: random.Random):
    """后院泳池：石砖池岸 + 三行草坪 + 中间两行碧蓝泳池与红白泳道浮标。"""
    outer = pygame.Rect(C.BOARD_X - 10, C.BOARD_Y - 8, C.BOARD_W + 20, C.BOARD_H + 18)
    pygame.draw.rect(surf, (44, 38, 30), outer.move(0, 5), border_radius=10)
    pygame.draw.rect(surf, (126, 112, 90), outer, border_radius=9)
    deck = outer.inflate(-6, -6)
    _vgrad(surf, deck, (208, 198, 176), (176, 164, 140))

    # 池岸错缝石砖
    row_i = 0
    for y in range(deck.top, deck.bottom, 24):
        off = 0 if row_i % 2 == 0 else 30
        for x in range(deck.left + off - 60, deck.right, 66):
            tile = pygame.Rect(x, y, 62, 21).clip(deck)
            if tile.w > 8 and tile.h > 6:
                pygame.draw.rect(surf, (222, 212, 190), tile, border_radius=3)
                pygame.draw.rect(surf, (160, 148, 126), tile, 1, border_radius=3)
        row_i += 1

    # 上下草坪（行 0、1、4），中间两行留给泳池
    grass_rows = [r for r in range(C.ROWS) if r not in C.WATER_ROWS]
    for i, r in enumerate(grass_rows):
        y0 = C.BOARD_Y + r * C.CELL_H
        _draw_grass_row(surf, rnd, r, y0, _POOL_GRASS_TONES[i % len(_POOL_GRASS_TONES)])
        if r in (1, 4):
            pygame.draw.line(surf, (78, 144, 40), (C.BOARD_X, y0), (C.BOARD_RIGHT, y0), 1)
            pygame.draw.line(surf, (146, 216, 88), (C.BOARD_X, y0 + 1), (C.BOARD_RIGHT, y0 + 1), 1)

    # 泳池石质池沿
    water_top = C.BOARD_Y + C.WATER_ROWS[0] * C.CELL_H
    water_h = len(C.WATER_ROWS) * C.CELL_H
    band = pygame.Rect(C.BOARD_X, water_top, C.BOARD_W, water_h)
    pygame.draw.rect(surf, (108, 98, 82), band.inflate(2, 2))
    _vgrad(surf, band, (232, 224, 204), (198, 188, 166))
    for x in range(band.left, band.right, C.CELL_W):
        pygame.draw.line(surf, (162, 150, 128), (x, band.top), (x, band.bottom), 2)
    for y in (band.top + 5, band.bottom - 5):
        pygame.draw.line(surf, (246, 240, 222), (band.left + 2, y), (band.right - 2, y), 2)

    # 内嵌泳池水面：按格子铺出明暗瓷砖渐变
    pool = pygame.Rect(C.BOARD_X + 4, band.top + 10, C.BOARD_W - 8, band.bottom - band.top - 20)
    _vgrad(surf, pool, (92, 190, 224), (28, 110, 162))
    half_h = pool.height // len(C.WATER_ROWS)
    tile_w = pool.width // C.COLS
    for r_i in range(len(C.WATER_ROWS)):
        y0 = pool.top + r_i * half_h
        for c in range(C.COLS):
            x0 = pool.left + c * tile_w
            base_top = (112, 204, 234) if (r_i + c) % 2 == 0 else (98, 190, 224)
            base_bot = (44, 144, 192) if (r_i + c) % 2 == 0 else (36, 132, 180)
            _vgrad(surf, (x0, y0, tile_w, half_h), base_top, base_bot)
            pygame.draw.line(surf, (64, 156, 200), (x0, y0 + 2), (x0, y0 + half_h - 2), 1)

    # Refracted light on the pool floor, baked into the static background.
    water = pygame.Surface(pool.size, pygame.SRCALPHA)
    water.fill((0, 172, 174, 46))
    for band in range(11):
        path = []
        for u in range(-8, pool.width + 16, 4):
            v = band * 21 + 8*math.sin(u/31 + band*2.5) + 5*math.sin(u/15 - band*1.8)
            path.append((u, v))
        pygame.draw.lines(water, (106, 244, 248, 51), False, path, 4)
        pygame.draw.lines(water, (189, 252, 255, 81), False, path, 1)
    for step in range(12):
        pygame.draw.line(water, (12, 80, 124, 118 - step*9), (0, step), (pool.w, step))
    surf.blit(water, pool)

    # 红白相间的泳道浮标线
    mid_y = pool.top + half_h
    for i, x in enumerate(range(pool.left + 12, pool.right - 8, 24)):
        pygame.draw.circle(surf, (20, 78, 118), (x, mid_y + 2), 5)
        pygame.draw.circle(surf, (240, 86, 70) if i % 2 == 0 else (246, 242, 226), (x, mid_y), 4)
        pygame.draw.circle(surf, (255, 255, 255) if i % 2 == 0 else (216, 96, 82), (x - 1, mid_y - 1), 1)

    pygame.draw.rect(surf, (24, 92, 138), pool.inflate(4, 4), 3, border_radius=6)
    pygame.draw.rect(surf, (232, 248, 255), pool, 2, border_radius=4)

    # 栅栏投在第一行草坪顶部的柔和日照阴影
    shade = pygame.Surface((C.BOARD_W, 14), pygame.SRCALPHA)
    shade.fill((20, 52, 14, 42))
    surf.blit(shade, (C.BOARD_X, C.BOARD_Y))


_pool_water_overlay: pygame.Surface | None = None


def draw_pool_water(surf: pygame.Surface, t: float) -> None:
    """在泳池水面叠加随时间波动的流光与闪点（需在植物与僵尸之前绘制）。"""
    global _pool_water_overlay
    top = C.BOARD_Y + C.WATER_ROWS[0] * C.CELL_H + 10
    height = len(C.WATER_ROWS) * C.CELL_H - 20
    rect = pygame.Rect(C.BOARD_X + 4, top, C.BOARD_W - 8, height)
    if _pool_water_overlay is None or _pool_water_overlay.get_size() != rect.size:
        _pool_water_overlay = pygame.Surface(rect.size, pygame.SRCALPHA)
    ov = _pool_water_overlay
    ov.fill((0, 0, 0, 0))
    w, h = rect.size
    for i in range(6):
        y = 16 + i * (h - 32) / 5 + math.sin(t * 1.3 + i * 1.7) * 3.0
        speed = 26 + i * 6
        start = (t * speed + i * 97) % (w + 160) - 80
        for seg in range(3):
            sx = start + seg * 34
            if -30 <= sx <= w:
                x0 = max(0, int(sx))
                x1 = min(w, int(sx + 26))
                if x1 - x0 >= 4:
                    yy = int(max(2, min(h - 2, y + math.sin(t * 2.4 + seg + i) * 2)))
                    pygame.draw.line(ov, (196, 240, 255, 74), (x0, yy), (x1, yy), 2)
    for i in range(14):
        px = (i * 113 + 37) % w
        py = (i * 57 + 18) % h
        pulse = 0.5 + 0.5 * math.sin(t * 2.6 + i * 1.9)
        if pulse > 0.55:
            alpha = int(110 * (pulse - 0.55) / 0.45)
            pygame.draw.circle(ov, (236, 250, 255, alpha), (px, py), 2 if i % 3 else 3)
    surf.blit(ov, rect.topleft)


def make_night_background(day: pygame.Surface) -> pygame.Surface:
    """Cache the blue garden and window lights separately from the animated moonlight."""
    surf = day.copy()
    surf.fill((88, 119, 191), special_flags=pygame.BLEND_RGB_MULT)
    surf.fill((6, 10, 42), special_flags=pygame.BLEND_RGB_ADD)
    rnd = random.Random(31)

    def glow(x, y, radius, color):
        patch = pygame.Surface((2 * radius, 2 * radius))
        for r in range(radius, 0, -2):
            shade = tuple(int(c * (1 - r / radius) ** 2) for c in color)
            pygame.draw.circle(patch, shade, (radius, radius), r)
        surf.blit(patch, (x - radius, y - radius), special_flags=pygame.BLEND_RGB_ADD)

    # Moon plaque and warm light shining through the shutters.
    glow(68, 160, 72, (64, 85, 125))
    pygame.draw.circle(surf, (32, 38, 84), (68, 160), 34)
    pygame.draw.circle(surf, (166, 192, 248), (68, 160), 33, 2)
    pygame.draw.circle(surf, (255, 243, 182), (66, 161), 22)
    pygame.draw.circle(surf, (32, 38, 84), (75, 154), 20)
    for x, y in [(78, 151), (86, 164), (68, 159)]:
        pygame.draw.circle(surf, (202, 236, 255), (x, y), 2)
    for row in (0, 2):
        y = int(C.lane_center(row)) + 18
        glow(104, y + 31, 104, (158, 81, 20))
        for col in (81, 106):
            for top in (y + 3, y + 33):
                _vgrad(surf, (col, top, 21, 26), (255, 174, 78), (255, 239, 155))

    # Border lights stay out of the planting grid.
    for i in range(11):
        x = 231 + 85 * i
        glow(x, 125, 27, (143, 99, 50))
        pygame.draw.circle(surf, (255, 224, 145), (x, 125), 4)
    for _ in range(55):
        x, y = rnd.randint(252, 1090), rnd.choice((132, 706)) + rnd.randint(-6, 6)
        pygame.draw.circle(surf, rnd.choice(((128, 178, 252), (163, 140, 252))), (x, y), 2)
    for row in range(C.ROWS):
        y = C.BOARD_Y + row * C.CELL_H
        pygame.draw.line(surf, (70, 113, 131), (C.BOARD_X, y), (C.BOARD_RIGHT, y), 1)
    return surf


def draw_moonlight(surf, row, t):
    y = C.BOARD_Y + row * C.CELL_H
    lane = pygame.Rect(C.BOARD_X, y + 2, C.BOARD_W, C.CELL_H - 4)
    surf.fill((24, 39, 68), lane, special_flags=pygame.BLEND_RGB_ADD)
    pygame.draw.rect(surf, (134, 222, 254), lane, 2, border_radius=9)
    for i in range(22):
        x = C.BOARD_X + 14 + (i * 157 + 12 * t) % (C.BOARD_W - 28)
        fy = y + 55 + 40 * math.sin(i * 4.3 + t * 0.9)
        pygame.draw.circle(surf, (215, 251, 255), (x, fy), 2 + math.sin(i + t * 3))
    for i in range(20):
        x = C.BOARD_X + 8 + (i * 91 + 14 * math.cos(i + t)) % (C.BOARD_W - 16)
        fy = C.BOARD_Y + 20 + (i * 139 % (C.BOARD_H - 40)) + 12 * math.sin(i + t)
        pygame.draw.circle(surf, (247, 239, 127), (x, fy), 1.5 + math.cos(i + t * 2))


def make_pool_background() -> pygame.Surface:
    """一次性精绘 1200x760 后院泳池关卡场景并缓存。"""
    return make_background(pool=True)


def _draw_street(surf: pygame.Surface, rnd: random.Random):
    sx = C.BOARD_RIGHT + 8
    top = C.BOARD_Y - 12
    h = C.BOARD_H + 24
    # 人行道水泥方块板 + 立体路缘石 + 柏油马路
    sidewalk_w = 40
    _hgrad(surf, (sx, top, sidewalk_w, h), (186, 184, 176), (164, 162, 154))
    for y in range(top, top + h, 58):
        pygame.draw.line(surf, (132, 130, 122), (sx, y), (sx + sidewalk_w, y), 2)
        pygame.draw.line(surf, (206, 204, 196), (sx, y + 2), (sx + sidewalk_w, y + 2), 1)
    # 路缘斜面石
    curb_x = sx + sidewalk_w
    pygame.draw.rect(surf, (138, 136, 130), (curb_x, top, 8, h))
    pygame.draw.line(surf, (212, 210, 202), (curb_x, top), (curb_x, top + h), 2)
    # 右侧沥青路面与斑驳质感
    road_x = curb_x + 8
    road_w = C.SCREEN_W - road_x
    _hgrad(surf, (road_x, 0, road_w, C.SCREEN_H), (72, 76, 84), (58, 62, 70))
    for _ in range(140):
        rx = rnd.randint(road_x + 2, C.SCREEN_W - 2)
        ry = rnd.randint(8, C.SCREEN_H - 8)
        c = rnd.choice(((86, 90, 98), (50, 54, 60)))
        surf.set_at((rx, ry), c)
    for y in range(40, C.SCREEN_H - 40, 86):
        pygame.draw.rect(surf, (218, 184, 72), (C.SCREEN_W - 12, y, 5, 42), border_radius=2)


def _draw_house_and_patio(surf: pygame.Surface, rnd: random.Random):
    top = C.BOARD_Y - 16
    bot = C.BOARD_BOTTOM + 10
    # 1. 门前青石板庭院步径（割草机停放区 x = 150..232）
    patio = pygame.Rect(148, top + 6, C.BOARD_X - 156, bot - top - 8)
    _hgrad(surf, patio, (152, 146, 134), (176, 170, 156))
    # 错缝圆角青石砖与青苔缝隙
    y = patio.top + 4
    row_i = 0
    while y < patio.bottom - 6:
        sh = 38 + (row_i % 3) * 8
        split = patio.left + (34 if row_i % 2 == 0 else 48)
        stones = [
            pygame.Rect(patio.left + 4, y, split - patio.left - 6, min(sh - 4, patio.bottom - y - 4)),
            pygame.Rect(split + 2, y, patio.right - split - 6, min(sh - 4, patio.bottom - y - 4)),
        ]
        for st in stones:
            if st.height < 10 or st.width < 10:
                continue
            tone = rnd.randint(-10, 10)
            sc = (178 + tone, 172 + tone, 158 + tone)
            pygame.draw.rect(surf, (112, 108, 98), st.move(1, 2), border_radius=7)
            pygame.draw.rect(surf, sc, st, border_radius=7)
            pygame.draw.rect(surf, (202 + tone // 2, 196 + tone // 2, 182 + tone // 2),
                             (st.x + 3, st.y + 2, st.w - 6, 4), border_radius=2)
        y += sh
        row_i += 1

    # 2. 房屋木护墙板立面（x = 0..148）
    wall_w = 148
    _hgrad(surf, (0, 74, wall_w, bot - 74), (232, 214, 182), (206, 186, 152))
    for py in range(88, bot, 18):
        pygame.draw.line(surf, (176, 156, 124), (0, py), (wall_w, py), 2)
        pygame.draw.line(surf, (244, 230, 202), (0, py + 2), (wall_w, py + 2), 1)
    # 房屋右侧白色立柱木边线与投向石板路的立体阴影
    shade = pygame.Surface((16, bot - top), pygame.SRCALPHA)
    shade.fill((28, 24, 18, 52))
    surf.blit(shade, (wall_w, top + 6))
    pygame.draw.rect(surf, (242, 236, 222), (wall_w - 10, 84, 10, bot - 84))
    pygame.draw.line(surf, (164, 152, 132), (wall_w - 10, 84), (wall_w - 10, bot), 2)

    # 3. 顶部斜坡红陶瓦屋檐（y = 0..108）
    roof_pts = [(0, 0), (168, 0), (162, 102), (0, 114)]
    pygame.draw.polygon(surf, (88, 34, 24), [(p[0], p[1] + 7) for p in roof_pts])
    pygame.draw.polygon(surf, (166, 68, 46), roof_pts)
    for ry in range(14, 104, 20):
        for rx in range(-8 + (ry % 16), 160, 22):
            tile = pygame.Rect(rx, ry, 20, 18)
            pygame.draw.rect(surf, (132, 48, 32), tile.move(0, 2), border_radius=6)
            pygame.draw.rect(surf, (184, 78, 54), tile, border_radius=6)
            pygame.draw.line(surf, (214, 112, 82), (rx + 4, ry + 3), (rx + 15, ry + 3), 2)
    pygame.draw.line(surf, (238, 228, 208), (0, 112), (162, 100), 6)
    pygame.draw.line(surf, (138, 120, 96), (0, 116), (162, 104), 2)

    # 4. 两扇带木百叶窗与鲜花窗台盒的温馨玻璃窗
    for row in (0, 2):
        wy = C.lane_center(row) + 18
        win = pygame.Rect(78, wy, 52, 62)
        # 左右深绿百叶窗板
        for sx in (win.left - 13, win.right + 2):
            sh = pygame.Rect(sx, win.y + 2, 11, win.h - 4)
            pygame.draw.rect(surf, (58, 104, 54), sh, border_radius=2)
            for ly in range(sh.top + 5, sh.bottom - 4, 6):
                pygame.draw.line(surf, (38, 72, 34), (sh.left + 2, ly), (sh.right - 2, ly), 1)
        pygame.draw.rect(surf, (124, 84, 48), win.inflate(8, 8), border_radius=4)
        _vgrad(surf, win, (164, 214, 242), (218, 240, 250))
        # 玻璃斜向高光 + 十字白窗棂
        pygame.draw.polygon(surf, (238, 250, 255),
                            [(win.x + 6, win.y + 4), (win.x + 20, win.y + 4),
                             (win.x + 8, win.y + 32), (win.x + 4, win.y + 24)])
        pygame.draw.line(surf, (242, 236, 220), (win.centerx, win.top), (win.centerx, win.bottom), 4)
        pygame.draw.line(surf, (242, 236, 220), (win.left, win.centery), (win.right, win.centery), 4)
        pygame.draw.rect(surf, (244, 238, 224), win, 3, border_radius=3)
        # 窗台木花箱与小红黄花朵
        box = pygame.Rect(win.x - 6, win.bottom + 2, win.w + 12, 13)
        pygame.draw.rect(surf, (138, 88, 48), box, border_radius=3)
        pygame.draw.rect(surf, (92, 56, 28), box, 2, border_radius=3)
        for fx_off, fc in ((6, (238, 72, 68)), (18, (255, 206, 56)), (31, (242, 96, 128)),
                           (44, (255, 212, 62)), (54, (236, 74, 66))):
            fx = box.x + fx_off
            pygame.draw.circle(surf, (62, 138, 42), (fx, box.y - 2), 5)
            pygame.draw.circle(surf, fc, (fx, box.y - 4), 3.5)

    # 5. 前院入户木门、台阶与棕榈迎宾地垫
    door = pygame.Rect(14, C.BOARD_BOTTOM - 148, 76, 136)
    pygame.draw.rect(surf, (242, 236, 222), door.inflate(12, 12),
                     border_top_left_radius=12, border_top_right_radius=12)
    pygame.draw.rect(surf, (148, 136, 116), door.inflate(12, 12), 2,
                     border_top_left_radius=12, border_top_right_radius=12)
    _vgrad(surf, door, (146, 88, 48), (112, 64, 34))
    pygame.draw.rect(surf, (78, 44, 22), door, 3, border_radius=4)
    # 门上半圆观景玻璃与下部雕花方框
    pane = pygame.Rect(door.x + 14, door.y + 14, door.w - 28, 38)
    _vgrad(surf, pane, (255, 232, 162), (232, 186, 98))
    pygame.draw.rect(surf, (86, 48, 24), pane, 3, border_radius=4)
    pygame.draw.line(surf, (86, 48, 24), (pane.centerx, pane.top), (pane.centerx, pane.bottom), 2)
    for py_off in (64, 98):
        inset = pygame.Rect(door.x + 14, door.y + py_off, door.w - 28, 24)
        pygame.draw.rect(surf, (94, 54, 28), inset, 2, border_radius=3)
    pygame.draw.circle(surf, (242, 202, 78), (door.right - 11, door.centery + 10), 4.5)
    pygame.draw.circle(surf, (148, 108, 26), (door.right - 11, door.centery + 10), 4.5, 1)

    # 门廊石阶与迎宾棕垫
    step = pygame.Rect(6, door.bottom, 134, 18)
    pygame.draw.rect(surf, (166, 160, 148), step, border_radius=3)
    pygame.draw.rect(surf, (116, 110, 100), step, 2, border_radius=3)
    mat = pygame.Rect(98, door.centery + 14, 44, 72)
    pygame.draw.rect(surf, (168, 118, 68), mat, border_radius=5)
    pygame.draw.rect(surf, (108, 70, 36), mat, 3, border_radius=5)
    pygame.draw.rect(surf, (136, 88, 46), mat.inflate(-10, -12), 2, border_radius=3)
