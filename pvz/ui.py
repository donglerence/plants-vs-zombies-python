"""界面绘制：原版悬浮木槽种子栏、蓝天草地小窗卡包、右下角旗帜进度条、石碑主菜单与石木弹窗。"""

from __future__ import annotations

import math
import random

import pygame

from . import assets
from . import config as C

# ---------------- 顶部木槽与工具栏布局 ----------------
TRAY_RECT = pygame.Rect(12, 6, 916, 108)
SUN_PANEL = pygame.Rect(20, 14, 88, 92)
SEED_W, SEED_H = 74, 92
SEED_Y = 14
SEED_X0 = 118
SEED_GAP = 6

FOOD_PANEL = pygame.Rect(936, 8, 74, 104)
SHOVEL_RECT = pygame.Rect(1018, 8, 74, 104)
TOP_MENU_BUTTON = pygame.Rect(1100, 10, 88, 42)
SCORE_PANEL = pygame.Rect(1100, 58, 88, 54)

# 原版右下角波次旗帜进度条
PROGRESS_RECT = pygame.Rect(888, 724, 288, 22)

# 主菜单四座石碑按钮（冒险 / 无尽 / 传送带 / 泳池）
MODE_BUTTONS = {
    "adventure": pygame.Rect(126, 330, 222, 216),
    "endless": pygame.Rect(368, 316, 222, 230),
    "conveyor": pygame.Rect(610, 330, 222, 216),
    "pool": pygame.Rect(852, 330, 222, 216),
    "night": pygame.Rect(410, 580, 380, 82),
}

# 暂停与结算弹窗按钮
PAUSE_RESUME_BTN = pygame.Rect(450, 344, 300, 54)
PAUSE_RESTART_BTN = pygame.Rect(450, 410, 300, 54)
PAUSE_MENU_BTN = pygame.Rect(450, 476, 300, 54)

RESTART_BUTTON = pygame.Rect(344, 488, 244, 60)
MENU_BUTTON = pygame.Rect(612, 488, 244, 60)

_tints: dict[tuple, pygame.Surface] = {}
_card_backdrop: pygame.Surface | None = None
_menu_backdrop: pygame.Surface | None = None


COMPACT_SEED_W = 58
COMPACT_SEED_GAP = 4


def seed_rect(index: int, count: int = 10) -> pygame.Rect:
    if count > 10:
        return pygame.Rect(SEED_X0 + index * (COMPACT_SEED_W + COMPACT_SEED_GAP),
                           SEED_Y, COMPACT_SEED_W, SEED_H)
    return pygame.Rect(SEED_X0 + index * (SEED_W + SEED_GAP), SEED_Y, SEED_W, SEED_H)


def tinted(size, color, alpha) -> pygame.Surface:
    key = (size[0], size[1], color, alpha)
    surf = _tints.get(key)
    if surf is None:
        surf = pygame.Surface(size, pygame.SRCALPHA)
        surf.fill((*color, alpha))
        if len(_tints) < 96:
            _tints[key] = surf
    return surf


# ---------------- 质感木框、石板与立体按钮组件 ----------------
def _draw_wood_frame(surf, rect: pygame.Rect, radius: int = 11, rivets: bool = True):
    """原版斜角浮雕木牌框（带投影、木纹横线、高光倒角与四角铆钉）。"""
    surf.blit(tinted((rect.w, rect.h), (12, 18, 10), 95), (rect.x + 2, rect.y + 5))
    pygame.draw.rect(surf, (44, 26, 14), rect, border_radius=radius)
    inner = rect.inflate(-4, -4)
    assets._vgrad(surf, inner, (132, 88, 50), (96, 62, 34))
    pygame.draw.rect(surf, (112, 74, 42), inner, border_radius=max(2, radius - 2))
    # 木纹细线
    for y in range(inner.top + 6, inner.bottom - 4, 11):
        pygame.draw.line(surf, (84, 52, 28), (inner.left + 4, y), (inner.right - 4, y), 1)
        pygame.draw.line(surf, (144, 98, 58), (inner.left + 6, y + 1), (inner.right - 6, y + 1), 1)
    # 亮边上倒角 + 暗边下倒角
    pygame.draw.line(surf, (176, 128, 78), (inner.left + 6, inner.top + 2), (inner.right - 6, inner.top + 2), 2)
    pygame.draw.line(surf, (58, 34, 18), (inner.left + 6, inner.bottom - 2), (inner.right - 6, inner.bottom - 2), 2)
    pygame.draw.rect(surf, (48, 28, 14), rect, 3, border_radius=radius)
    if rivets:
        for rx in (rect.left + 8, rect.right - 8):
            for ry in (rect.top + 8, rect.bottom - 8):
                pygame.draw.circle(surf, (46, 30, 18), (rx, ry + 1), 3.5)
                pygame.draw.circle(surf, (186, 152, 96), (rx, ry), 3.0)
                pygame.draw.circle(surf, (238, 216, 158), (rx - 1, ry - 1), 1.2)


def _draw_recessed_well(surf, rect: pygame.Rect, radius: int = 8, fill=(46, 28, 16)):
    pygame.draw.rect(surf, fill, rect, border_radius=radius)
    pygame.draw.rect(surf, (28, 16, 8), rect, 2, border_radius=radius)
    pygame.draw.line(surf, (146, 102, 62), (rect.left + 4, rect.bottom - 1), (rect.right - 4, rect.bottom - 1), 1)


def draw_button(surf, rect: pygame.Rect, label: str, hovered: bool, size=26, tone: str = "green"):
    """原版立体石刻 / 翡翠斜角按钮。"""
    r = rect.move(0, -2 if hovered else 0)
    surf.blit(tinted((r.w, r.h), (8, 12, 10), 120), (r.x + 2, r.y + 5))
    if tone == "stone":
        top_c = (138, 148, 168) if hovered else (112, 122, 140)
        bot_c = (86, 94, 112) if hovered else (70, 78, 94)
        edge_c, hi_c, txt_c = (38, 42, 54), (186, 198, 218), (242, 246, 255)
    else:
        top_c = (136, 214, 72) if hovered else (106, 182, 52)
        bot_c = (78, 148, 34) if hovered else (62, 124, 26)
        edge_c, hi_c, txt_c = (32, 68, 16), (196, 246, 132), C.WHITE

    pygame.draw.rect(surf, edge_c, r, border_radius=14)
    inner = r.inflate(-6, -6)
    assets._vgrad(surf, inner, top_c, bot_c)
    pygame.draw.rect(surf, hi_c, (inner.x + 6, inner.y + 3, inner.w - 12, 6), border_radius=3)
    pygame.draw.rect(surf, (255, 224, 106) if hovered else edge_c, r, 3, border_radius=14)
    assets.draw_text(surf, label, r.center, size, txt_c, bold=True,
                     outline=(2, (26, 38, 16) if tone != "stone" else (28, 32, 42)))


# ---------------- 顶部悬浮木槽 HUD ----------------
def draw_hud(surf, game):
    # 1. 左侧主木质种子槽托盘
    _draw_wood_frame(surf, TRAY_RECT, radius=12, rivets=True)

    # 阳光凹槽（或传送带动力铭牌）
    _draw_recessed_well(surf, SUN_PANEL, radius=9, fill=(52, 32, 18))
    if game.mode == "conveyor":
        _draw_belt_logo(surf, SUN_PANEL.centerx, SUN_PANEL.y + 34, game.time)
        pill = pygame.Rect(SUN_PANEL.x + 5, SUN_PANEL.bottom - 29, SUN_PANEL.w - 10, 23)
        pygame.draw.rect(surf, (238, 226, 192), pill, border_radius=7)
        pygame.draw.rect(surf, (72, 46, 24), pill, 2, border_radius=7)
        assets.draw_text(surf, assets.tr("mode_conveyor")[:3], pill.center, 14, C.SUN_TEXT, bold=True)
    else:
        pulse = 1.0 + 0.18 * max(0.0, game.sun_pulse)
        assets.draw_sun_icon(surf, SUN_PANEL.centerx, SUN_PANEL.y + 32, game.time, 18, pulse)
        pill = pygame.Rect(SUN_PANEL.x + 5, SUN_PANEL.bottom - 30, SUN_PANEL.w - 10, 25)
        pygame.draw.rect(surf, (248, 238, 204), pill, border_radius=8)
        pygame.draw.rect(surf, (78, 50, 24), pill, 2, border_radius=8)
        assets.draw_text(surf, str(game.sun), pill.center, 19, (54, 34, 14), bold=True)

    # 卡包凹槽区
    cards = game.cards()
    layout_count = 10 if game.mode == "conveyor" else len(cards)
    slot_well = pygame.Rect(SEED_X0 - 4, SEED_Y - 3,
                            10 * SEED_W + 9 * SEED_GAP + 8, SEED_H + 6)
    if game.mode == "conveyor":
        _draw_belt_strip(surf, slot_well, game)
    else:
        _draw_recessed_well(surf, slot_well, radius=8, fill=(44, 26, 14))
        for i in range(layout_count):
            sr = seed_rect(i, layout_count)
            pygame.draw.rect(surf, (34, 20, 10), sr, border_radius=6)

    for i, key in enumerate(cards):
        spec = C.PLANTS[key]
        rect = seed_rect(i, layout_count)
        if game.mode == "conveyor":
            cd, ratio, affordable = 0.0, 0.0, True
            selected = game.selected == key and game.selected_slot == i
        else:
            cd = game.cooldowns[key]
            ratio = cd / spec.cooldown if spec.cooldown > 0 else 0.0
            affordable = game.sun >= spec.cost
            selected = game.selected == key
        _draw_seed_card(
            surf, rect, spec, i, game,
            selected=selected,
            hovered=rect.collidepoint(game.mouse_pos),
            cd_ratio=ratio, cd_left=cd, affordable=affordable,
            free=game.mode == "conveyor",
        )

    if game.mode == "adventure" or game.night:
        zh = assets.LANG == "zh"
        heading = assets.tr("mode_night")
        if game.mode == "adventure":
            heading = f"{chapter_name(game.scene)}  {game.stage} / {len(C.STAGES)}"
        panel = pygame.Rect(764, 17, 146, 86)
        bg = (33, 41, 85) if game.night else (23, 66, 87) if game.pool else (42, 75, 49)
        pygame.draw.rect(surf, bg, panel, border_radius=8)
        pygame.draw.rect(surf, (151, 177, 193), panel, 1, border_radius=8)
        assets.draw_text(surf, heading, (837, 36), 16, C.GOLD, bold=True)
        if game.night:
            left = math.ceil(C.MOON_PERIOD - game.elapsed % C.MOON_PERIOD)
            info = f"月光第{game.moon_row + 1}行  {left}s" if zh else f"Moon {game.moon_row + 1}   {left}s"
            assets.draw_text(surf, info, (837, 62), 16, (179, 232, 255), bold=True)
            assets.draw_text(surf, "夜生伤害 +50%" if zh else "Night +50%", (837, 86), 14, C.WHITE)
        else:
            title = C.STAGES[game.stage - 1].name if zh else f"Stage {game.stage}"
            assets.draw_text(surf, title, (837, 72), 19, C.WHITE, bold=True)

    # 2. 能量豆（叶绿素）悬浮木牌槽
    food_sel = game.selected == "food"
    food_hov = FOOD_PANEL.collidepoint(game.mouse_pos)
    fr = FOOD_PANEL.move(0, -3 if food_sel else 0)
    _draw_wood_frame(surf, fr, radius=11, rivets=False)
    well_f = pygame.Rect(fr.x + 8, fr.y + 8, fr.w - 16, 56)
    _draw_recessed_well(surf, well_f, radius=8, fill=(24, 48, 26))
    if food_sel or food_hov:
        pygame.draw.rect(surf, C.GOLD if food_sel else (178, 246, 162), fr, 3, border_radius=11)
    assets.draw_food_icon(surf, well_f.centerx, well_f.centery + 1, 15, game.time)
    assets.draw_text(surf, "F", (well_f.x + 5, well_f.y + 3), 12, (186, 232, 180), anchor="topleft", bold=True)
    # 三颗叶绿素能量槽指示灯
    for idx in range(C.FOOD_MAX):
        px = fr.centerx + (idx - 1) * 17
        py = fr.bottom - 26
        pygame.draw.circle(surf, (32, 22, 12), (px, py), 6)
        if idx < game.food:
            pygame.draw.circle(surf, (74, 226, 98), (px, py), 4.5)
            pygame.draw.circle(surf, (214, 255, 196), (px - 1.5, py - 1.5), 1.6)
        else:
            pygame.draw.circle(surf, (58, 44, 30), (px, py), 4.0)
    assets.draw_text(surf, assets.tr("food"), (fr.centerx, fr.bottom - 10), 12, (238, 220, 184), bold=True)

    # 3. 铁铲悬浮木牌槽
    shovel_sel = game.selected == "shovel"
    shovel_hov = SHOVEL_RECT.collidepoint(game.mouse_pos)
    sr = SHOVEL_RECT.move(0, -3 if shovel_sel else 0)
    _draw_wood_frame(surf, sr, radius=11, rivets=False)
    well_s = pygame.Rect(sr.x + 8, sr.y + 8, sr.w - 16, 66)
    _draw_recessed_well(surf, well_s, radius=20, fill=(48, 30, 16))
    if shovel_sel or shovel_hov:
        pygame.draw.rect(surf, C.GOLD if shovel_sel else (255, 238, 186), sr, 3, border_radius=11)
    if not shovel_sel:
        assets.draw_shovel_icon(surf, well_s.centerx, well_s.centery + 2, 0.96)
    assets.draw_text(surf, assets.tr("shovel"), (sr.centerx, sr.bottom - 13), 13, (238, 220, 184), bold=True)

    # 4. 右上角原版石刻「菜单」按钮 + 得分木牌
    draw_button(surf, TOP_MENU_BUTTON, assets.tr("menu_btn"),
                TOP_MENU_BUTTON.collidepoint(game.mouse_pos), size=17, tone="stone")
    _draw_wood_frame(surf, SCORE_PANEL, radius=10, rivets=False)
    well_sc = SCORE_PANEL.inflate(-12, -12)
    _draw_recessed_well(surf, well_sc, radius=6, fill=(44, 26, 14))
    assets.draw_text(surf, "SCORE" if assets.LANG != "zh" else "得分",
                     (SCORE_PANEL.centerx, SCORE_PANEL.y + 17), 11, (206, 182, 142), bold=True)
    assets.draw_text(surf, str(game.score), (SCORE_PANEL.centerx, SCORE_PANEL.y + 35), 18,
                     C.GOLD, bold=True)


def _get_card_backdrop(w: int, h: int) -> pygame.Surface:
    """原版种子卡包内的微缩蓝天白云+绿草坡插画底衬。"""
    global _card_backdrop
    if _card_backdrop is None or _card_backdrop.get_size() != (w, h):
        bg = pygame.Surface((w, h))
        assets._vgrad(bg, (0, 0, w, h), (156, 218, 250), (218, 244, 255))
        pygame.draw.circle(bg, (244, 252, 255), (int(w * 0.76), int(h * 0.24)), 10)
        pygame.draw.circle(bg, (244, 252, 255), (int(w * 0.62), int(h * 0.28)), 8)
        pygame.draw.ellipse(bg, (118, 198, 62), (-8, h - 22, w + 16, 30))
        pygame.draw.ellipse(bg, (92, 168, 44), (-6, h - 15, w + 12, 24))
        _card_backdrop = bg
    return _card_backdrop


def _draw_seed_card(surf, rect, spec, index, game, selected, hovered, cd_ratio, cd_left, affordable,
                    free=False):
    r = rect.move(0, -4 if selected else (-1 if hovered and affordable else 0))

    # 卡包外框：经典草绿牛皮卡包壳
    pygame.draw.rect(surf, (24, 18, 10), r.move(0, 2), border_radius=7)
    frame_c = (154, 182, 118) if affordable else (112, 122, 98)
    pygame.draw.rect(surf, frame_c, r, border_radius=7)

    # 上部微缩庭院插画框
    art_box = pygame.Rect(r.x + 4, r.y + 4, r.w - 8, r.h - 27)
    surf.blit(_get_card_backdrop(art_box.w, art_box.h), art_box.topleft)
    pygame.draw.rect(surf, (68, 92, 48), art_box, 1, border_radius=4)

    icon = assets.plant_icon(spec.key, art_box.w - 4, art_box.h - 4)
    surf.blit(icon, icon.get_rect(center=(art_box.centerx, art_box.centery + 2)))

    # 左上角快捷键角标
    key_label = "1234567890-=B"[index]
    assets.draw_text(surf, key_label, (art_box.x + 3, art_box.y + 1), 11, (48, 72, 38),
                     anchor="topleft", bold=True)

    # 底部象牙白原版价格横幅条
    plate = pygame.Rect(r.x + 4, r.bottom - 22, r.w - 8, 18)
    pygame.draw.rect(surf, (248, 240, 210) if affordable else (186, 178, 156), plate, border_radius=4)
    pygame.draw.rect(surf, (96, 76, 46), plate, 1, border_radius=4)
    if free:
        short = assets.plant_name(spec)[:4] if assets.LANG == "zh" else spec.name_en.split()[0][:7]
        assets.draw_text(surf, short, plate.center, 12, (48, 34, 16), bold=True)
    else:
        cost_color = (42, 28, 12) if affordable else (138, 36, 28)
        compact = r.w < SEED_W
        assets.draw_text(surf, str(spec.cost), (plate.x + (5 if compact else 7), plate.centery),
                         13 if compact else 15, cost_color, anchor="midleft", bold=True)
        assets.draw_sun_icon(surf, plate.right - (9 if compact else 11), plate.centery, 0.2,
                             5.4 if compact else 6.2)

    # 装填冷却卷帘与暗化遮罩
    if not affordable and cd_ratio <= 0:
        surf.blit(tinted((r.width, r.height), (14, 16, 12), 88), r.topleft)
    if cd_ratio > 0:
        surf.blit(tinted((r.width, r.height), (12, 14, 12), 82), r.topleft)
        h = max(1, int(r.height * min(1.0, cd_ratio)))
        surf.blit(tinted((r.width, h), (8, 10, 8), 145), r.topleft)
        pygame.draw.line(surf, (214, 236, 172), (r.left + 2, r.top + h), (r.right - 2, r.top + h), 1)
        assets.draw_text(surf, f"{math.ceil(cd_left)}", art_box.center, 19, C.WHITE, bold=True,
                         outline=(2, (20, 24, 18)))

    # 选中金光边框 / 悬停亮边
    if selected:
        pygame.draw.rect(surf, C.GOLD, r.inflate(2, 2), 3, border_radius=8)
    elif hovered and affordable:
        pygame.draw.rect(surf, (255, 246, 192), r, 2, border_radius=7)
    else:
        pygame.draw.rect(surf, (58, 46, 28), r, 2, border_radius=7)


def _draw_belt_logo(surf, cx, cy, t):
    pygame.draw.rect(surf, (64, 68, 76), (cx - 30, cy - 11, 60, 22), border_radius=11)
    pygame.draw.rect(surf, (30, 32, 38), (cx - 30, cy - 11, 60, 22), 2, border_radius=11)
    for i in range(6):
        x = cx - 25 + (i * 10 + t * 24) % 52
        pygame.draw.line(surf, (132, 138, 148), (x, cy - 8), (x, cy + 8), 2)
    for gx in (cx - 21, cx + 21):
        pygame.draw.circle(surf, (206, 164, 66), (gx, cy), 7)
        pygame.draw.circle(surf, (96, 72, 24), (gx, cy), 3)


def _draw_belt_strip(surf, strip: pygame.Rect, game):
    pygame.draw.rect(surf, (36, 38, 44), strip, border_radius=10)
    offset = (game.time * 42) % 20
    for x in range(int(strip.x + 8 - offset), strip.right - 6, 20):
        if x >= strip.x + 4:
            pygame.draw.line(surf, (62, 66, 74), (x, strip.y + 4), (x - 4, strip.bottom - 4), 3)
    pygame.draw.rect(surf, (22, 24, 28), strip, 3, border_radius=10)


# ---------------- 底栏与原版右下角旗帜波次进度条 ----------------
def _draw_progress(surf, game):
    rect = PROGRESS_RECT
    waves = game.waves
    if waves.index < 0:
        label = assets.tr("prep_cd", s=max(1, math.ceil(waves.timer)))
    elif waves.endless:
        label = assets.tr("wave_endless", n=waves.wave_number)
    else:
        label = assets.tr("wave", n=waves.wave_number, total=waves.wave_count)
    assets.draw_text(surf, label, (rect.x - 14, rect.centery), 16, (238, 232, 198),
                     anchor="midright", bold=True, shadow=(1, 2, (14, 24, 10)))

    # 进度槽金属木框（自右向左推进，还原原版僵尸向房屋行进方向）
    pygame.draw.rect(surf, (22, 32, 16), rect.move(0, 2), border_radius=11)
    pygame.draw.rect(surf, (88, 104, 68), rect, border_radius=11)
    pygame.draw.rect(surf, (42, 54, 30), rect, 2, border_radius=11)
    inner = rect.inflate(-8, -8)
    pygame.draw.rect(surf, (32, 42, 24), inner, border_radius=7)

    fill_w = int(inner.width * waves.progress)
    if fill_w > 0:
        fill = pygame.Rect(inner.right - fill_w, inner.y, fill_w, inner.height)
        pygame.draw.rect(surf, (124, 204, 58), fill, border_radius=7)
        pygame.draw.rect(surf, (186, 242, 118), (fill.x, fill.y + 1, fill.width, 4), border_radius=2)

    # 大波僵尸红旗标记（从右往左定位）
    for mark in waves.flag_marks:
        if mark >= 0.999:
            continue
        fx = inner.right - inner.width * mark
        passed = waves.progress >= mark
        lift = 5 if passed else 0
        pygame.draw.line(surf, (214, 196, 152), (fx, inner.bottom + 2), (fx, inner.y - 10 - lift), 2)
        pts = [(fx, inner.y - 10 - lift), (fx - 11, inner.y - 6 - lift), (fx, inner.y - 2 - lift)]
        pygame.draw.polygon(surf, (224, 56, 46), pts)
        pygame.draw.polygon(surf, (112, 22, 18), pts, 1)

    # 最左端迷你红顶小房子终点徽记
    hx_home = rect.left + 2
    hy_home = rect.centery
    pygame.draw.rect(surf, (232, 216, 184), (hx_home - 7, hy_home - 3, 13, 10), border_radius=1)
    pygame.draw.polygon(surf, (192, 68, 46), [(hx_home - 9, hy_home - 2), (hx_home, hy_home - 10), (hx_home + 8, hy_home - 2)])
    pygame.draw.polygon(surf, (78, 28, 18), [(hx_home - 9, hy_home - 2), (hx_home, hy_home - 10), (hx_home + 8, hy_home - 2)], 1)

    # 行进中的立体僵尸头滑块
    zx = max(inner.left + 8, inner.right - fill_w)
    assets.draw_zombie_head(surf, zx, inner.centery, 9.5)


def hovered_key(game) -> str | None:
    cards = game.cards()
    for i, key in enumerate(cards):
        if seed_rect(i, len(cards)).collidepoint(game.mouse_pos):
            return key
    if SHOVEL_RECT.collidepoint(game.mouse_pos):
        return "shovel"
    if FOOD_PANEL.collidepoint(game.mouse_pos):
        return "food"
    return None


def draw_hint_bar(surf, game):
    y = C.SCREEN_H - 25
    key = game.selected or hovered_key(game)
    if key in C.PLANTS:
        spec = C.PLANTS[key]
        cost = "" if game.mode == "conveyor" else f" · {spec.cost} {assets.tr('sun')}"
        text = f"{assets.plant_name(spec)}{cost}  —  {assets.plant_desc(spec)}"
    elif key == "shovel":
        text = f"{assets.tr('shovel')}  —  {assets.tr('shovel_desc')}"
    elif key == "food":
        text = f"{assets.tr('food')}  —  {assets.tr('food_desc')}"
    elif game.night:
        text = ("黑夜没有天降阳光   ·   月酿花产阳光   ·   月光每12秒移到下一行"
                if assets.LANG == "zh" else "No falling sun. Plant Moon Nectar. Moonlight moves every 12s.")
    else:
        text = f"{assets.tr('ctrl1')}   ·   {assets.tr('ctrl2')}"

    assets.draw_text(surf, text, (22, y), 15, (222, 236, 208),
                     anchor="midleft", shadow=(1, 2, (10, 20, 8)))
    if game.audio.muted:
        assets.draw_text(surf, "MUTED", (752, y), 14, (242, 138, 126),
                         anchor="midright", bold=True, shadow=(1, 1, (20, 12, 12)))

    _draw_progress(surf, game)
    _draw_cursor_follower(surf, game)


def _draw_cursor_follower(surf, game):
    """选中植物、铁铲或能量豆时，跟随鼠标指针显示灵动半透明手持图标。"""
    if game.state != "playing" or game.selected is None:
        return
    mx, my = game.mouse_pos
    if my < C.HUD_H and not game.dragging:
        return
    if game.selected == "shovel":
        assets.draw_shovel_icon(surf, mx + 10, my - 10, 1.05)
    elif game.selected == "food":
        assets.draw_food_icon(surf, mx, my, 17, game.time)
    elif game.selected in C.PLANTS and not C.in_board(mx, my):
        img = assets.plant_sprite(game.selected, 0.82, shadow=False).copy()
        img.set_alpha(210)
        surf.blit(img, img.get_rect(center=(mx, my - 6)))


# ---------------- 原版石碑与悬链木匾主菜单 ----------------
_MODE_DESC = {
    "adventure": "mode_adventure_desc",
    "endless": "mode_endless_desc",
    "conveyor": "mode_conveyor_desc",
    "pool": "mode_pool_desc",
}


def _get_menu_backdrop() -> pygame.Surface:
    """一次性精绘主菜单黄昏庭院山坡、远景小屋、歪斜木栅栏与悬链大木匾背景。"""
    global _menu_backdrop
    if _menu_backdrop is not None:
        return _menu_backdrop

    bg = pygame.Surface((C.SCREEN_W, C.SCREEN_H))
    rnd = random.Random(77)

    # 1. 暮光蓝金渐变天空 + 放射晨曦光束
    assets._vgrad(bg, (0, 0, C.SCREEN_W, 470), (44, 96, 168), (168, 216, 208))
    beam_surf = pygame.Surface((C.SCREEN_W, 470), pygame.SRCALPHA)
    cx_b, cy_b = C.SCREEN_W // 2, 180
    for i in range(10):
        a0 = -math.pi + i * math.pi / 9.5
        a1 = a0 + 0.13
        pts = [(cx_b, cy_b),
               (cx_b + math.cos(a0) * 900, cy_b + math.sin(a0) * 700),
               (cx_b + math.cos(a1) * 900, cy_b + math.sin(a1) * 700)]
        pygame.draw.polygon(beam_surf, (255, 244, 186, 18), pts)
    bg.blit(beam_surf, (0, 0))

    # 云朵
    for cx_c, cy_c, sc in ((190, 110, 1.0), (1010, 125, 1.15), (920, 260, 0.75), (260, 250, 0.8)):
        for dx, dy, r in ((-26, 6, 22), (0, -4, 30), (28, 5, 24), (50, 10, 17)):
            pygame.draw.circle(bg, (238, 248, 252), (int(cx_c + dx * sc), int(cy_c + dy * sc)), int(r * sc))

    # 2. 左侧远景温馨小屋剪影与暖黄灯光窗 + 右侧歪斜木栅栏
    house_c = (46, 72, 62)
    pygame.draw.polygon(bg, house_c, [(24, 390), (24, 275), (156, 275), (156, 390)])
    pygame.draw.polygon(bg, (62, 42, 44), [(8, 280), (90, 212), (174, 280)])
    pygame.draw.rect(bg, (62, 42, 44), (126, 224, 20, 42))
    for wx, wy in ((54, 298), (104, 298)):
        pygame.draw.rect(bg, (255, 222, 116), (wx, wy, 26, 30), border_radius=2)
        pygame.draw.line(bg, house_c, (wx + 13, wy), (wx + 13, wy + 30), 2)
        pygame.draw.line(bg, house_c, (wx, wy + 15), (wx + 26, wy + 15), 2)

    # 远景树影与歪斜木栅栏
    for tx in range(180, 1180, 74):
        pygame.draw.circle(bg, (52, 108, 56), (tx, 395), rnd.randint(34, 54))
    pygame.draw.line(bg, (78, 54, 34), (830, 368), (1185, 392), 6)
    pygame.draw.line(bg, (78, 54, 34), (830, 394), (1185, 416), 6)
    for px in range(845, 1180, 34):
        tilt = rnd.randint(-5, 5)
        pygame.draw.line(bg, (108, 76, 46), (px + tilt, 344), (px - tilt, 426), 11)
        pygame.draw.line(bg, (138, 98, 60), (px + tilt - 2, 344), (px - tilt - 2, 426), 3)

    # 3. 层叠起伏的前院大草坡
    pygame.draw.ellipse(bg, (68, 138, 42), (-140, 360, 960, 340))
    pygame.draw.ellipse(bg, (62, 128, 38), (420, 368, 940, 340))
    pygame.draw.ellipse(bg, (92, 172, 48), (-120, 415, 1440, 440))
    pygame.draw.ellipse(bg, (74, 148, 38), (-100, 520, 1400, 340))
    for _ in range(220):
        gx = rnd.randint(16, C.SCREEN_W - 16)
        gy = rnd.randint(430, C.SCREEN_H - 18)
        gc = (116, 196, 62) if rnd.random() < 0.5 else (56, 122, 30)
        for k in (-2, 0, 2):
            pygame.draw.line(bg, gc, (gx + k, gy), (gx + k * 2, gy - rnd.randint(5, 10)), 1)

    # 4. 顶部铁链悬挂的巨型实木主标题匾额
    for cx_chain in (370, 830):
        for cy_link in range(0, 46, 11):
            pygame.draw.ellipse(bg, (42, 46, 54), (cx_chain - 6, cy_link, 12, 15), 3)
            pygame.draw.ellipse(bg, (148, 156, 168), (cx_chain - 5, cy_link + 1, 10, 13), 1)
    sign = pygame.Rect(284, 34, 632, 184)
    _draw_wood_frame(bg, sign, radius=18, rivets=True)
    plaque = sign.inflate(-24, -24)
    _draw_recessed_well(bg, plaque, radius=12, fill=(54, 32, 16))
    # 木匾四角缠绕藤叶装饰
    for lx, ly, la in ((sign.left + 18, sign.top + 20, 0.5), (sign.right - 18, sign.top + 20, 2.6),
                       (sign.left + 22, sign.bottom - 16, -0.5), (sign.right - 22, sign.bottom - 16, -2.6)):
        assets._plump_leaf(bg, lx, ly, la, 28, 14)

    _menu_backdrop = bg
    return bg


def _draw_tombstone_button(surf, rect: pygame.Rect, mode: str, index: int, hovered: bool, game):
    """原版标志性的圆拱雕刻石碑模式选择按钮。"""
    r = rect.move(0, -5 if hovered else 0)
    # 石碑投影
    surf.blit(tinted((r.w - 8, 22), (16, 32, 12), 120), (r.x + 8, rect.bottom - 8))

    # 圆拱墓碑外轮廓点集
    arch_r = r.w // 2 - 6
    cx = r.centerx
    arch_cy = r.top + arch_r + 6
    pts = [(r.left + 10, r.bottom)]
    for i in range(19):
        a = math.pi + i * math.pi / 18
        pts.append((cx + math.cos(a) * arch_r, arch_cy + math.sin(a) * (arch_r * 0.78)))
    pts.append((r.right - 10, r.bottom))

    # 石碑立体双层倒角与青苔裂纹
    outer_c = (255, 222, 98) if hovered else (42, 48, 56)
    body_c = (138, 146, 160) if hovered else (118, 126, 138)
    hi_c = (196, 206, 220) if hovered else (168, 176, 190)
    dark_c = (78, 84, 96)

    pygame.draw.polygon(surf, dark_c, [(px + 4, py + 3) for px, py in pts])
    pygame.draw.polygon(surf, body_c, pts)
    pygame.draw.lines(surf, hi_c, False, pts[1:13], 4)
    pygame.draw.polygon(surf, outer_c, pts, 4 if hovered else 3)

    # 石碑裂纹与青苔斑块
    pygame.draw.lines(surf, (76, 82, 92), False,
                      [(r.left + 22, r.top + 86), (r.left + 36, r.top + 94), (r.left + 31, r.top + 104)], 2)
    pygame.draw.circle(surf, (78, 136, 52), (r.left + 24, r.bottom - 18), 9)
    pygame.draw.circle(surf, (86, 148, 56), (r.right - 26, r.bottom - 14), 11)

    # 碑顶圆形浮雕徽章
    med_y = r.top + 52
    pygame.draw.circle(surf, (68, 74, 86), (cx, med_y), 25)
    pygame.draw.circle(surf, (92, 100, 114), (cx, med_y), 22)
    if mode == "adventure":
        assets.draw_sun_icon(surf, cx, med_y, game.menu_time, 14)
    elif mode == "endless":
        assets.draw_zombie_head(surf, cx, med_y, 14)
    elif mode == "conveyor":
        _draw_belt_logo(surf, cx, med_y, game.menu_time)
    else:
        assets.draw_water_icon(surf, cx, med_y, 14)

    # 碑面深色内凹铭文石槽
    tablet = pygame.Rect(r.x + 22, r.top + 86, r.w - 44, 96)
    pygame.draw.rect(surf, (58, 64, 74), tablet, border_radius=10)
    pygame.draw.rect(surf, (176, 186, 200) if hovered else (86, 94, 106), tablet, 2, border_radius=10)

    title_c = (255, 232, 118) if hovered else (244, 246, 250)
    t_size = 22 if assets.LANG == "zh" else 15
    assets.draw_text(surf, f"{index + 1}. {assets.tr('mode_' + mode)}",
                     (cx, tablet.y + 26), t_size, title_c, bold=True,
                     outline=(2, (28, 32, 38)))
    desc_lines = assets.tr(_MODE_DESC[mode]).split("\n")
    d_size = 11 if assets.LANG == "zh" else 10
    for li, line in enumerate(desc_lines[:2]):
        assets.draw_text(surf, line, (cx, tablet.y + 54 + li * 20), d_size, (206, 218, 228))

    if mode == "endless":
        best = game.save.get("endless_wave", 0)
        if best:
            badge = pygame.Rect(r.x + 16, r.bottom - 36, r.w - 32, 22)
            pygame.draw.rect(surf, (46, 58, 36), badge, border_radius=6)
            pygame.draw.rect(surf, (148, 198, 92), badge, 1, border_radius=6)
            assets.draw_text(surf, assets.tr("best", wave=best, score=game.save.get("endless_score", 0)),
                             badge.center, 10, C.GOLD, bold=True)

    # 石碑底部掩映草丛簇
    for gx_off in range(-r.w // 2 + 16, r.w // 2 - 12, 22):
        gx = cx + gx_off
        gy = rect.bottom + 2
        pygame.draw.polygon(surf, (46, 108, 26), [(gx - 8, gy), (gx - 2, gy - 14), (gx + 5, gy)])
        pygame.draw.polygon(surf, (88, 168, 44), [(gx - 3, gy), (gx + 4, gy - 16), (gx + 10, gy)])


def draw_menu(surf, game):
    surf.blit(_get_menu_backdrop(), (0, 0))
    t = game.menu_time

    # 大木匾上的原版金叶立体描边标题
    title_size = 66 if assets.LANG == "zh" else 48
    assets.draw_text(surf, assets.tr("title"), (C.SCREEN_W // 2, 104), title_size,
                     (255, 220, 72), bold=True,
                     shadow=(0, 6, (28, 16, 8)), outline=(4, (62, 34, 12)))
    ribbon = pygame.Rect(C.SCREEN_W // 2 - 190, 154, 380, 34)
    pygame.draw.rect(surf, (46, 98, 34), ribbon, border_radius=10)
    pygame.draw.rect(surf, (146, 212, 92), ribbon, 2, border_radius=10)
    assets.draw_text(surf, assets.tr("subtitle"), ribbon.center, 17, (242, 252, 224), bold=True)

    progress = f"冒险已通过  {game.cleared} / {len(C.STAGES)}  关" if assets.LANG == "zh" else f"Adventure   {game.cleared} / {len(C.STAGES)}"
    assets.draw_text(surf, progress, (C.SCREEN_W // 2, 258), 21,
                     (250, 248, 228), bold=True, outline=(2, (26, 48, 22)))

    for i, (mode, rect) in enumerate(MODE_BUTTONS.items()):
        if mode != "night":
            _draw_tombstone_button(surf, rect, mode, i, rect.collidepoint(game.mouse_pos), game)
    night = MODE_BUTTONS["night"]
    pygame.draw.rect(surf, (28, 24, 55), night.move(0, 5), border_radius=20)
    pygame.draw.rect(surf, (44, 49, 100), night, border_radius=20)
    rim = C.GOLD if night.collidepoint(game.mouse_pos) else (166, 183, 255)
    pygame.draw.rect(surf, rim, night, 3, border_radius=20)
    assets.draw_plant(surf, "moonbud", 468, 625, t, shadow=False)
    assets.draw_text(surf, "5. " + assets.tr("mode_night"), (634, 606), 24, C.GOLD, bold=True)
    detail = "自由体验 9 种夜生植物" if assets.LANG == "zh" else "Try all 9 night plants"
    assets.draw_text(surf, detail, (634, 639), 16, (211, 232, 255))

    # 草坡两侧鲜活摇曳的经典植物与蹒跚西装僵尸对峙布景
    assets.draw_plant(surf, "sunflower", 72, 512, t * 0.95)
    assets.draw_plant(surf, "peashooter", 118, 622, t * 1.1)
    assets.draw_plant(surf, "wallnut", 232, 648, t * 0.8)
    assets.draw_plant(surf, "chomper", 346, 656, t * 1.05)
    assets.draw_sun_icon(surf, 152, 466 + math.sin(t * 2.2) * 5, t, 19)

    assets.draw_zombie(surf, 1118, 496, "flag", t * 0.9)
    assets.draw_zombie(surf, 1068, 632, "cone", t * 1.05)
    assets.draw_zombie(surf, 948, 650, "paper", t * 0.85)

    # 底部木牌操作提示条
    bar = pygame.Rect(270, 694, 660, 52)
    surf.blit(tinted((bar.w, bar.h), (16, 34, 14), 170), bar.topleft)
    pygame.draw.rect(surf, (96, 146, 68), bar, 2, border_radius=10)
    assets.draw_text(surf, assets.tr("ctrl1"), (bar.centerx, bar.y + 16), 14, (226, 242, 212))
    assets.draw_text(surf, assets.tr("ctrl2"), (bar.centerx, bar.y + 36), 13, (186, 214, 172))
    if game.audio.muted:
        assets.draw_text(surf, "MUTED", (C.SCREEN_W - 24, C.SCREEN_H - 20), 15,
                         (242, 138, 126), anchor="midright", bold=True, outline=(2, (24, 12, 12)))


# ---------------- 原版石板木框暂停与结算弹窗 ----------------
def _draw_stone_dialog(surf, rect: pygame.Rect):
    surf.blit(tinted((C.SCREEN_W, C.SCREEN_H), (8, 16, 10), 162), (0, 0))
    surf.blit(tinted((rect.w, rect.h), (0, 0, 0), 130), (rect.x + 4, rect.y + 8))
    # 外层厚重雕花石板框 + 内层深色石槽
    pygame.draw.rect(surf, (38, 42, 50), rect, border_radius=20)
    inner_stone = rect.inflate(-6, -6)
    assets._vgrad(surf, inner_stone, (124, 132, 148), (82, 90, 104))
    pygame.draw.rect(surf, (176, 186, 202), inner_stone, 2, border_radius=17)

    # 顶部木质横匾头饰
    header = pygame.Rect(rect.x + 28, rect.y - 18, rect.w - 56, 48)
    _draw_wood_frame(surf, header, radius=12, rivets=True)

    well = rect.inflate(-32, -46).move(0, 10)
    pygame.draw.rect(surf, (42, 48, 58), well, border_radius=14)
    pygame.draw.rect(surf, (28, 32, 40), well, 3, border_radius=14)
    return header, well


def draw_pause(surf, game):
    box = pygame.Rect(360, 190, 480, 376)
    header, well = _draw_stone_dialog(surf, box)
    assets.draw_text(surf, assets.tr("paused"), header.center, 24, C.GOLD, bold=True,
                     outline=(2, (36, 20, 8)))
    assets.draw_text(surf, assets.tr("resume"), (well.centerx, well.y + 44), 19, (226, 236, 244))
    assets.draw_text(surf, assets.tr("ctrl2"), (well.centerx, well.y + 78), 13, (172, 186, 198))

    draw_button(surf, PAUSE_RESUME_BTN, assets.tr("resume_btn"),
                PAUSE_RESUME_BTN.collidepoint(game.mouse_pos), size=22)
    draw_button(surf, PAUSE_RESTART_BTN, assets.tr("restart"),
                PAUSE_RESTART_BTN.collidepoint(game.mouse_pos), size=22, tone="stone")
    draw_button(surf, PAUSE_MENU_BTN, assets.tr("to_menu"),
                PAUSE_MENU_BTN.collidepoint(game.mouse_pos), size=22, tone="stone")


def draw_end(surf, game, victory: bool):
    box = pygame.Rect(306, 184, 588, 396)
    header, well = _draw_stone_dialog(surf, box)
    if victory:
        assets.draw_text(surf, "VICTORY" if assets.LANG != "zh" else "胜利凯旋",
                         header.center, 22, C.GOLD, bold=True, outline=(2, (36, 20, 8)))
    else:
        assets.draw_text(surf, "GAME OVER" if assets.LANG != "zh" else "防线失守",
                         header.center, 22, (255, 138, 122), bold=True, outline=(2, (36, 20, 8)))

    # 奖杯向日葵 / 失败僵尸徽记
    if victory:
        pygame.draw.circle(surf, (232, 182, 48), (well.centerx, well.y + 52), 32)
        pygame.draw.circle(surf, (255, 228, 118), (well.centerx, well.y + 52), 27)
        if game.reward:
            icon = assets.plant_icon(game.reward, 68, 68)
            surf.blit(icon, icon.get_rect(center=(well.centerx, well.y + 52)))
        else:
            assets.draw_window_icon(surf, well.centerx, well.y + 52, 20)
    else:
        pygame.draw.circle(surf, (72, 52, 62), (well.centerx, well.y + 52), 30)
        assets.draw_zombie_head(surf, well.centerx, well.y + 52, 20)

    color = C.GOLD if victory else (255, 122, 104)
    size = 38 if assets.LANG == "zh" else 30
    assets.draw_text(surf, assets.tr("victory" if victory else "defeat"),
                     (well.centerx, well.y + 112), size, color, bold=True,
                     outline=(3, (24, 16, 14)))

    waves = game.waves
    sub = assets.tr("survived", n=max(0, waves.index)) if waves.endless \
        else assets.tr("victory_sub" if victory else "defeat_sub")
    next_stage = victory and game.mode == "adventure" and game.stage < len(C.STAGE_WAVES)
    if game.reward:
        names = [assets.plant_name(C.PLANTS[k]) for k in C.stage_rewards(game.stage)]
        sub = "解锁  " + "、".join(names) if assets.LANG == "zh" else "Unlocked  " + ", ".join(names)
    elif victory and game.mode == "adventure" and not next_stage:
        sub = "45 关全部通关，三章植物已集齐！" if assets.LANG == "zh" else "All 45 stages cleared! All plants unlocked."
    assets.draw_text(surf, sub, (well.centerx, well.y + 158), 15 if game.reward and assets.LANG != "zh" else 18, (226, 234, 240))

    stat_box = pygame.Rect(well.x + 56, well.y + 186, well.w - 112, 74)
    pygame.draw.rect(surf, (30, 36, 44), stat_box, border_radius=10)
    pygame.draw.rect(surf, (78, 88, 104), stat_box, 2, border_radius=10)
    assets.draw_text(surf, assets.tr("score", n=game.score), (stat_box.centerx, stat_box.y + 24), 23,
                     (198, 242, 164), bold=True)
    if waves.endless:
        if game.new_record:
            assets.draw_text(surf, assets.tr("new_best"), (stat_box.centerx, stat_box.y + 52), 19,
                             C.GOLD, bold=True)
        else:
            assets.draw_text(surf, assets.tr("best", wave=game.save.get("endless_wave", 0),
                                             score=game.save.get("endless_score", 0)),
                             (stat_box.centerx, stat_box.y + 52), 15, (176, 192, 204))
    else:
        assets.draw_text(surf, assets.tr("wave", n=waves.wave_number, total=waves.wave_count),
                         (stat_box.centerx, stat_box.y + 52), 16, (176, 192, 204))

    label = assets.tr("restart")
    if next_stage:
        label = "下一关" if assets.LANG == "zh" else "Next stage"
        if game.stage % C.CHAPTER_SIZE == 0:
            chapter = chapter_name(C.chapter(game.stage + 1))
            label = f"进入{chapter}" if assets.LANG == "zh" else f"Enter {chapter}"
    draw_button(surf, RESTART_BUTTON, label,
                RESTART_BUTTON.collidepoint(game.mouse_pos), size=23)
    draw_button(surf, MENU_BUTTON, assets.tr("to_menu"),
                MENU_BUTTON.collidepoint(game.mouse_pos), size=23, tone="stone")


# 战前选卡。绘制与点击命中共用同一套坐标。
def pick_rect(index):
    # Chapter-specific plants share the last row.
    if index >= len(C.LAND_PLANT_ORDER):
        index += -len(C.LAND_PLANT_ORDER) % 9
    return pygame.Rect(41 + index % 9 * 87, 157 + index // 9 * 89, 81, 83)


def slot_rect(index, capacity):
    return pygame.Rect(603 - capacity * 47 + index * 94, 74, 88, 74)


MAP_BACK = pygame.Rect(455, 625, 290, 62)
CHAPTERS = ("lawn", "pool", "night")


def chapter_name(scene):
    return {"lawn": "常规", "pool": "泳池", "night": "黑夜"}[scene] if assets.LANG == "zh" else scene.title()


def stage_rect(stage):
    section, index = divmod(stage - 1, C.CHAPTER_SIZE)
    return pygame.Rect(64 + index * 72, 177 + section * 153, 64, 72)


def draw_stage_map(surf, game):
    zh = assets.LANG == "zh"
    header, _ = _draw_stone_dialog(surf, pygame.Rect(25, 52, 1150, 668))
    title = "冒险选关" if zh else "Adventure"
    count = "已通过" if zh else "Cleared"
    assets.draw_text(surf, f"{title}     {count}  {game.cleared} / {len(C.STAGES)}", header.center, 24, C.GOLD, bold=True)
    accents = [(158, 224, 114), (106, 216, 245), (190, 171, 255)]
    hints = ("草地布防，积攒阳光", "水路直种或睡莲托底", "没有天降阳光，跟随月光布阵") if zh else (
        "Collect sun and build a defense", "Use water plants or lily pads", "Grow your own sun, follow the moon")
    for i, scene in enumerate(CHAPTERS):
        y = 120 + i * 153
        accent = accents[i]
        pygame.draw.rect(surf, (24, 32, 45), (54, y - 4, 1092, 144), border_radius=15)
        first = 1 + i * C.CHAPTER_SIZE
        name = f"{chapter_name(scene)}   {first} – {first + C.CHAPTER_SIZE - 1}"
        assets.draw_text(surf, name, (77, y+25), 22, accent, bold=True, anchor="midleft")
        assets.draw_text(surf, hints[i], (1122, y+25), 17, (202, 216, 227), anchor="midright")
        for stage in range(first, first + C.CHAPTER_SIZE):
            r = stage_rect(stage)
            opened = stage <= game.latest_stage
            completed = stage <= game.cleared
            active = stage == game.stage
            bg = accent if completed else (255, 220, 124) if opened else (49, 60, 76)
            pygame.draw.rect(surf, bg, r, border_radius=11)
            if active:
                pygame.draw.rect(surf, C.GOLD, r.inflate(6, 6), 3, border_radius=13)
            ink = (21, 35, 51) if opened else (148, 158, 178)
            assets.draw_text(surf, str(stage), (r.centerx, r.y+28), 25, ink, bold=True)
            if completed:
                pygame.draw.lines(surf, ink, False, [(r.x+24, r.y+52), (r.x+30, r.y+58), (r.x+41, r.y+47)], 3)
            elif opened:
                pygame.draw.polygon(surf, ink, [(r.x+27, r.y+46), (r.x+39, r.y+53), (r.x+27, r.y+60)])
            else:
                pygame.draw.circle(surf, ink, (r.centerx, r.y+51), 5, 2)
                pygame.draw.rect(surf, ink, (r.x+25, r.y+51, 14, 9), border_radius=2)
    note = "点亮的关卡可以重玩，通关后开启下一关" if zh else "Replay any cleared stage. Win to unlock the next one."
    assets.draw_text(surf, note, (600, 593), 18, (223, 232, 243))
    draw_button(surf, MAP_BACK, "返回选卡" if zh else "Back to seeds", MAP_BACK.collidepoint(game.mouse_pos), size=21)


def pick_buttons(game):
    buttons = {
        "back": pygame.Rect(42, 650, 154, 56),
        "clear": pygame.Rect(210, 650, 150, 56),
        "recommend": pygame.Rect(374, 650, 198, 56),
        "toggle": pygame.Rect(852, 520, 290, 55),
        "go": pygame.Rect(842, 644, 310, 62),
    }
    if game.mode == "adventure":
        buttons["map"] = pygame.Rect(590, 650, 224, 56)
        if game.stage > 1:
            buttons["prev"] = pygame.Rect(46, 91, 132, 50)
        if game.stage < game.latest_stage:
            buttons["next"] = pygame.Rect(1022, 91, 132, 50)
    return buttons


def _guide_text(surf, content, y, zh):
    if zh:
        for i, line in enumerate(content.splitlines()):
            assets.draw_text(surf, line, (851, y + i * 24), 19, C.WHITE, anchor="midleft")
        return
    size = 15
    font = assets.font(size)
    line = ""
    for part in content.split(" "):
        trial = line + ("" if not line else " ") + part
        if font.size(trial)[0] > 292:
            assets.draw_text(surf, line, (851, y), size, C.WHITE, anchor="midleft")
            line = part
            y += 24
        else:
            line = trial
    assets.draw_text(surf, line, (851, y), size, C.WHITE, anchor="midleft")


def _draw_guide(surf, game, zh):
    key = game.inspect_key
    spec = C.PLANTS[key]
    panel = pygame.Rect(834, 174, 326, 415)
    pygame.draw.rect(surf, (22, 40, 39), panel, border_radius=14)
    pygame.draw.rect(surf, (94, 145, 120), panel, 2, border_radius=14)
    assets.draw_plant(surf, key, 883, 225, game.time, shadow=False, aux=float(key == "mine"), size=0.86)
    name = assets.plant_name(spec)
    assets.draw_text(surf, name, (931, 205), 25 if zh else 19, C.GOLD, anchor="midleft", bold=True)
    stats = f"{spec.cost} 阳光   {spec.cooldown:g}秒冷却" if zh else f"{spec.cost} sun   {spec.cooldown:g}s recharge"
    assets.draw_text(surf, stats, (931, 238), 17, (231, 232, 195), anchor="midleft")
    terrain = ("水面直种" if zh else "Water") if key in C.WATER_PLANTS else ("草地或睡莲" if zh else "Lawn or lily pad")
    if key in C.NIGHT_PLANTS:
        terrain = "黑夜专属" if zh else "Night only"
    elif game.night:
        terrain = "草地" if zh else "Lawn"
    stats = f"{terrain}    ·    {spec.hp} " + ("生命" if zh else "HP")
    assets.draw_text(surf, stats, (997, 267), 17, (177, 213, 228))
    if zh:
        assets.draw_text(surf, C.PLANT_ROLES[key], (1137, 205), 16, (168, 224, 212), anchor="midright", bold=True)
        lines = C.GUIDE[key]
    else:
        lines = (spec.desc_en, terrain, C.FOOD_EN.get(key, "Triple fire rate for 6 seconds."))
    for i, label in enumerate(("技能", "怎么用", "能量豆") if zh else ("Skill", "Plant on", "Plant food")):
        y = 298 + i * 75
        assets.draw_text(surf, label, (851, y), 17, (152, 229, 148), bold=True, anchor="midleft")
        _guide_text(surf, lines[i], y + 24, zh)


def draw_picker(surf, game):
    zh = assets.LANG == "zh"
    header, _ = _draw_stone_dialog(surf, pygame.Rect(12, 30, 1176, 710))
    title = assets.tr("mode_" + game.mode)
    if game.mode == "adventure":
        title = f"{chapter_name(game.scene)}  {game.stage} / {len(C.STAGES)}"
        if zh:
            title += "   " + C.STAGES[game.stage - 1].name
        title += f"    {game.waves.wave_count} 波" if zh else f"    {game.waves.wave_count} waves"
        title += f"    准备 {game.waves.timer:g} 秒" if zh else f"    Prep {game.waves.timer:g}s"
    elif game.night:
        title += f"    {game.waves.wave_count} 波    准备 {game.waves.timer:g} 秒" if zh else "   No falling sun"
    title += ("    已选 " if zh else "    Picks ") + f"{len(game.deck)} / {game.capacity}"
    assets.draw_text(surf, title, header.center, 23, C.GOLD, bold=True)
    for i in range(game.capacity):
        r = slot_rect(i, game.capacity)
        pygame.draw.rect(surf, (23, 34, 33), r, border_radius=10)
        pygame.draw.rect(surf, (116, 145, 99), r, 2, border_radius=10)
        if i < len(game.deck):
            icon = assets.plant_icon(game.deck[i], 70, 68)
            surf.blit(icon, icon.get_rect(center=r.center))
        else:
            assets.draw_text(surf, str(i + 1), r.center, 23, (135, 160, 144))
    unlocked = game.unlocked
    for i, key in enumerate(game.catalog):
        spec = C.PLANTS[key]
        r = pick_rect(i)
        locked = key not in unlocked
        chosen = key in game.deck
        focused = key == game.inspect_key
        water = key in C.WATER_PLANTS
        bg = (70, 79, 94) if locked else (184, 230, 134) if chosen else (164, 226, 239) if water else (249, 231, 189)
        if not locked and not chosen and key in C.NIGHT_PLANTS:
            bg = (207, 192, 251)
        pygame.draw.rect(surf, bg, r, border_radius=10)
        edge = C.GOLD if focused else (81, 171, 78) if chosen else (97, 87, 70)
        pygame.draw.rect(surf, edge, r.inflate(4, 4) if focused else r, 4 if focused else 2, border_radius=10)
        icon = assets.plant_icon(key, 51, 41)
        surf.blit(icon, icon.get_rect(center=(r.centerx, r.y + 23)))
        if locked:
            surf.blit(tinted((r.w - 8, 42), (42, 48, 59), 115), (r.x + 4, r.y + 4))
        ink = (218, 224, 235) if locked else (43, 46, 28)
        if i < 13:
            assets.draw_text(surf, "1234567890-=B"[i], (r.x + 11, r.y + 13), 12, ink, bold=True)
        name = assets.plant_name(spec)
        size = 17 if zh else 13
        while assets.font(size, True).size(name)[0] > 77 and size > 9:
            size -= 1
        assets.draw_text(surf, name, (r.centerx, r.y + 54), size, ink, bold=True)
        if locked:
            n = C.UNLOCK_STAGE[key]
            label = f"过第{n}关" if zh else f"Clear {n}"
        else:
            label = str(spec.cost) + (" 阳光" if zh else " sun")
        assets.draw_text(surf, label, (r.centerx, r.y + 71), 15, ink)
        if chosen:
            center = (r.right - 11, r.y + 11)
            pygame.draw.circle(surf, (38, 104, 51), center, 10)
            assets.draw_text(surf, str(game.deck.index(key) + 1), center, 13, C.WHITE, bold=True)
    if game.night:
        assets.draw_text(surf, "下排夜生植物" if zh else "Night plants", (735, 456), 17, (212, 197, 255), bold=True)
        assets.draw_text(surf, "月光下伤害 +50%" if zh else "Moonlight +50%", (735, 482), 15, (162, 224, 255))
    elif game.pool:
        label = "下排水生植物" if zh else "Water plants below"
        assets.draw_text(surf, label, (735, 465), 16, (152, 225, 245), bold=True)
        pygame.draw.polygon(surf, (152, 225, 245), [(726, 483), (744, 483), (735, 491)])
    else:
        panel = pygame.Rect(41, 513, 777, 83)
        pygame.draw.rect(surf, (31, 38, 46), panel, border_radius=10)
        label = ("可能来袭" if game.waves.endless else "本关敌人") if zh else "Enemies"
        assets.draw_text(surf, label, (130, 554), 18, (217, 220, 190), bold=True)
        preview = pygame.Surface((1100, 166), pygame.SRCALPHA)
        for i, kind in enumerate(game.enemies):
            x = 550 + (2 * i - len(game.enemies) + 1) * 68
            assets.draw_zombie(preview, x, 99 if kind != "giant" else 110, kind, game.time, pole=False, show_hp=False)
        surf.blit(pygame.transform.smoothscale(preview, (550, 83)), (218, 513))
    _draw_guide(surf, game, zh)
    hint = "点卡片查看技能，点右侧加入阵容，点上方卡槽移除" if zh else "Inspect a card, add on the right, remove from the top."
    if game.night:
        hint = "黑夜没有天降阳光，建议带月酿花。月光每12秒换行。" if zh else "No falling sun. Plant Moon Nectar."
    elif game.pool:
        hint = "睡莲承托陆生植物，其他水生植物可直接种在水面。" if zh else "Use water plants or lily pads."
    if game.mode == "adventure" and game.cleared < game.stage:
        rewards = C.stage_rewards(game.stage)
        if rewards:
            names = "、".join(assets.plant_name(C.PLANTS[k]) for k in rewards)
            hint += "    首胜解锁  " + names if zh else f"    Unlock {len(rewards)} seeds"
    warning = game.night and game.deck and not any(C.PLANTS[k].sun_amount for k in game.deck)
    if warning:
        hint = ("阵容里没有产阳光的植物，黑夜没有天降阳光。建议带上月酿花或向日葵。"
                if zh else "No sun producer selected. Add Moon Nectar or Sunflower for night battles.")
    assets.draw_text(surf, game.pick_hint or hint, (600, 617), 18, C.GOLD if game.pick_hint or warning else C.WHITE)
    key = game.inspect_key
    toggle = ("移出阵容", "Remove") if key in game.deck else ("加入阵容", "Add seed")
    full = len(game.deck) >= game.capacity
    if full and key not in game.deck:
        toggle = ("卡槽已满", "Slots full")
    if key not in game.unlocked:
        n = C.UNLOCK_STAGE[key]
        toggle = (f"通过第 {n} 关解锁", f"Clear stage {n}")
    labels = {"map": ("冒险选关 G", "Stages G"), "back": ("返回", "Back"), "clear": ("清空 C", "Clear C"), "recommend": ("推荐阵容 A", "Auto pick A"),
              "go": ("开始战斗", "Start battle"), "prev": ("上一关", "Prev"), "next": ("下一关", "Next"), "toggle": toggle}
    for action, r in pick_buttons(game).items():
        primary = action == "go" or (action == "toggle" and key in game.unlocked and key not in game.deck and not full)
        draw_button(surf, r, labels[action][0 if zh else 1], r.collidepoint(game.mouse_pos),
                    size=23 if action in ("go", "toggle") else 18, tone="green" if primary else "stone")
