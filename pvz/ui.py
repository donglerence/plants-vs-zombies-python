"""界面绘制：种子栏、阳光计数、波次进度、菜单与弹窗。"""

from __future__ import annotations

import math

import pygame

from . import assets
from . import config as C

# ---------------- 布局 ----------------
SUN_PANEL = pygame.Rect(14, 10, 114, 96)
SEED_W, SEED_H = 78, 96
SEED_Y = 10
SEED_X0 = 144
SEED_GAP = 8
SHOVEL_RECT = pygame.Rect(664, 10, 62, SEED_H)
PROGRESS_RECT = pygame.Rect(786, 58, 372, 26)

START_BUTTON = pygame.Rect(450, 452, 300, 74)
RESTART_BUTTON = pygame.Rect(470, 508, 260, 64)

_tints: dict[tuple, pygame.Surface] = {}


def seed_rect(index: int) -> pygame.Rect:
    return pygame.Rect(SEED_X0 + index * (SEED_W + SEED_GAP), SEED_Y, SEED_W, SEED_H)


def tinted(size, color, alpha) -> pygame.Surface:
    key = (size[0], size[1], color, alpha)
    surf = _tints.get(key)
    if surf is None:
        surf = pygame.Surface(size, pygame.SRCALPHA)
        surf.fill((*color, alpha))
        if len(_tints) < 64:
            _tints[key] = surf
    return surf


def draw_button(surf, rect: pygame.Rect, label: str, hovered: bool, size=30):
    shadow = rect.move(0, 5)
    pygame.draw.rect(surf, (30, 50, 22), shadow, border_radius=17)
    body = (124, 196, 74) if hovered else (98, 168, 58)
    pygame.draw.rect(surf, body, rect, border_radius=17)
    pygame.draw.rect(surf, (58, 108, 34), rect, 4, border_radius=17)
    pygame.draw.rect(surf, (168, 226, 116), (rect.x + 10, rect.y + 8, rect.w - 20, 10), border_radius=5)
    assets.draw_text(surf, label, rect.center, size, C.WHITE, bold=True, shadow=(0, 2, (40, 74, 26)))


def _draw_shovel(surf, cx, cy):
    pygame.draw.line(surf, (126, 88, 52), (cx + 9, cy - 22), (cx - 4, cy - 4), 8)
    pygame.draw.line(surf, (176, 132, 84), (cx + 9, cy - 22), (cx - 4, cy - 4), 4)
    pts = [(cx - 16, cy - 2), (cx + 2, cy + 12), (cx - 5, cy + 23), (cx - 22, cy + 7)]
    pygame.draw.polygon(surf, (198, 204, 212), pts)
    pygame.draw.polygon(surf, (128, 134, 144), pts, 2)


# ---------------- HUD ----------------
def draw_hud(surf, game):
    pygame.draw.rect(surf, C.HUD_WOOD, (0, 0, C.SCREEN_W, C.HUD_H))
    for y in range(6, C.HUD_H, 13):
        pygame.draw.line(surf, (102, 70, 44), (0, y), (C.SCREEN_W, y), 1)
    pygame.draw.rect(surf, C.HUD_WOOD_DARK, (0, C.HUD_H - 6, C.SCREEN_W, 6))
    pygame.draw.rect(surf, C.HUD_WOOD_LIGHT, (0, 0, C.SCREEN_W, 3))

    # 阳光面板
    pulse = 1.0 + 0.18 * max(0.0, game.sun_pulse)
    pygame.draw.rect(surf, (244, 232, 196), SUN_PANEL, border_radius=12)
    pygame.draw.rect(surf, C.HUD_WOOD_DARK, SUN_PANEL, 4, border_radius=12)
    assets.draw_sun_icon(surf, SUN_PANEL.centerx, SUN_PANEL.y + 36, game.time, 18, pulse)
    assets.draw_text(surf, str(game.sun), (SUN_PANEL.centerx, SUN_PANEL.y + 74), 28,
                     C.SUN_TEXT, bold=True)

    # 种子卡片
    for i, key in enumerate(C.PLANT_ORDER):
        spec = C.PLANTS[key]
        rect = seed_rect(i)
        cd = game.cooldowns[key]
        ratio = cd / spec.cooldown if spec.cooldown > 0 else 0.0
        _draw_seed_card(
            surf, rect, spec, i, game,
            selected=game.selected == key,
            hovered=rect.collidepoint(game.mouse_pos),
            cd_ratio=ratio,
            cd_left=cd,
            affordable=game.sun >= spec.cost,
        )

    # 铲子
    shovel_selected = game.selected == "shovel"
    r = SHOVEL_RECT.move(0, -4 if shovel_selected else 0)
    pygame.draw.rect(surf, C.HUD_WOOD_DARK, r.inflate(6, 6), border_radius=12)
    pygame.draw.rect(surf, C.CARD_BG, r, border_radius=10)
    pygame.draw.rect(surf, C.GOLD if shovel_selected else C.CARD_BORDER, r,
                     4 if shovel_selected else 2, border_radius=10)
    _draw_shovel(surf, r.centerx, r.y + 42)
    assets.draw_text(surf, assets.tr("shovel"), (r.centerx, r.bottom - 18), 15, C.SUN_TEXT, bold=True)

    _draw_progress(surf, game)


def _draw_seed_card(surf, rect, spec, index, game, selected, hovered, cd_ratio, cd_left, affordable):
    r = rect.move(0, -4 if selected else 0)
    pygame.draw.rect(surf, C.HUD_WOOD_DARK, r.inflate(6, 6), border_radius=12)
    pygame.draw.rect(surf, C.CARD_BG if affordable else C.CARD_BG_DIM, r, border_radius=10)
    if selected:
        pygame.draw.rect(surf, C.GOLD, r, 4, border_radius=10)
    elif hovered:
        pygame.draw.rect(surf, (255, 244, 200), r, 3, border_radius=10)
    else:
        pygame.draw.rect(surf, C.CARD_BORDER, r, 2, border_radius=10)

    preview = assets.plant_preview(spec.key, 0.5)
    surf.blit(preview, preview.get_rect(center=(r.centerx, r.y + 38)))

    assets.draw_sun_icon(surf, r.x + 18, r.bottom - 17, game.time, 8)
    assets.draw_text(surf, str(spec.cost), (r.x + 30, r.bottom - 17), 17,
                     C.SUN_TEXT, anchor="midleft", bold=True)
    assets.draw_text(surf, str(index + 1), (r.x + 9, r.y + 11), 13, (122, 96, 62),
                     anchor="topleft", bold=True)

    if cd_ratio > 0:
        h = max(1, int(r.height * min(1.0, cd_ratio)))
        overlay = tinted((r.width, r.height), (16, 16, 16), 150)
        surf.blit(overlay, r.topleft, pygame.Rect(0, 0, r.width, h))
        assets.draw_text(surf, f"{math.ceil(cd_left)}", r.center, 20, C.WHITE, bold=True)
    if not affordable:
        surf.blit(tinted((r.width, r.height), (16, 16, 16), 100), r.topleft)


def _draw_progress(surf, game):
    rect = PROGRESS_RECT
    waves = game.waves
    assets.draw_text(
        surf,
        assets.tr("wave", n=waves.wave_number, total=waves.wave_count),
        (rect.centerx, rect.y - 18), 17, (238, 224, 190),
    )
    pygame.draw.rect(surf, (48, 32, 18), rect, border_radius=14)
    inner = rect.inflate(-8, -8)
    pygame.draw.rect(surf, (92, 70, 44), inner, border_radius=10)

    fill_w = int(inner.width * waves.progress)
    if fill_w > 0:
        fill = pygame.Rect(inner.x, inner.y, fill_w, inner.height)
        pygame.draw.rect(surf, (142, 200, 82), fill, border_radius=10)
        pygame.draw.rect(surf, (188, 230, 128), (fill.x, fill.y + 2, fill.width, 6), border_radius=4)

    # 每波结束处的旗帜
    for mark in waves.marks[:-1]:
        x = inner.x + inner.width * mark
        pygame.draw.line(surf, (54, 38, 22), (x, inner.y - 7), (x, inner.bottom + 7), 2)
        pygame.draw.polygon(surf, (214, 78, 62), [(x, inner.y - 9), (x + 11, inner.y - 5), (x, inner.y - 1)])
        pygame.draw.polygon(surf, (150, 44, 36), [(x, inner.y - 9), (x + 11, inner.y - 5), (x, inner.y - 1)], 1)

    # 进度指示的僵尸头
    hx = inner.x + fill_w
    hy = inner.centery
    pygame.draw.circle(surf, (250, 246, 232), (int(hx), int(hy)), 12)
    pygame.draw.circle(surf, (132, 158, 102), (int(hx), int(hy)), 10)
    pygame.draw.circle(surf, (44, 46, 38), (int(hx - 3), int(hy - 2)), 2)
    pygame.draw.circle(surf, (44, 46, 38), (int(hx + 3), int(hy - 2)), 2)
    pygame.draw.rect(surf, (52, 40, 32), (hx - 4, hy + 4, 8, 3), border_radius=1)


# ---------------- 底栏 ----------------
def hovered_key(game) -> str | None:
    for i, key in enumerate(C.PLANT_ORDER):
        if seed_rect(i).collidepoint(game.mouse_pos):
            return key
    if SHOVEL_RECT.collidepoint(game.mouse_pos):
        return "shovel"
    return None


def draw_hint_bar(surf, game):
    y = C.SCREEN_H - 24
    key = game.selected or hovered_key(game)
    if key in C.PLANTS:
        spec = C.PLANTS[key]
        text = f"{assets.plant_name(spec)} · {spec.cost} · {assets.plant_desc(spec)}"
    elif key == "shovel":
        text = f"{assets.tr('shovel')} · {assets.tr('shovel_desc')}"
    else:
        text = f"{assets.tr('ctrl1')}    ·    {assets.tr('ctrl2')}"
    assets.draw_text(surf, text, (C.SCREEN_W // 2, y), 17, (214, 230, 206))

    assets.draw_text(surf, assets.tr("score", n=game.score), (24, y), 17, (196, 216, 186),
                     anchor="midleft")
    if game.audio.muted:
        assets.draw_text(surf, "MUTE", (C.SCREEN_W - 24, y), 16, (220, 140, 130),
                         anchor="midright", bold=True)


# ---------------- 菜单 ----------------
def draw_menu(surf, game):
    surf.blit(tinted((C.SCREEN_W, C.SCREEN_H), (8, 22, 10), 148), (0, 0))
    t = game.menu_time

    assets.draw_plant(surf, "peashooter", 296, 492, t)
    assets.draw_plant(surf, "sunflower", 982, 330, t * 0.8)
    assets.draw_plant(surf, "wallnut", 1000, 652, t * 0.5)
    assets.draw_zombie(surf, 1092, 566, "cone", t, eating=False)
    assets.draw_zombie(surf, 170, 596, "normal", t * 1.1)
    assets.draw_sun_icon(surf, 330, 580, t, 20)

    title_size = 76 if assets.LANG == "zh" else 54
    assets.draw_text(surf, assets.tr("title"), (C.SCREEN_W // 2, 198), title_size, C.GOLD,
                     bold=True, shadow=(4, 5, (24, 44, 18)))
    assets.draw_text(surf, assets.tr("subtitle"), (C.SCREEN_W // 2, 268), 24, (206, 226, 196))
    pygame.draw.line(surf, (120, 170, 96), (C.SCREEN_W // 2 - 180, 306),
                     (C.SCREEN_W // 2 + 180, 306), 2)
    assets.draw_text(surf, assets.tr("menu_hint"), (C.SCREEN_W // 2, 346), 24, (244, 240, 218))

    draw_button(surf, START_BUTTON, assets.tr("start"), START_BUTTON.collidepoint(game.mouse_pos))

    assets.draw_text(surf, assets.tr("ctrl1"), (C.SCREEN_W // 2, 588), 18, (196, 214, 188))
    assets.draw_text(surf, assets.tr("ctrl2"), (C.SCREEN_W // 2, 620), 18, (196, 214, 188))
    if game.audio.muted:
        assets.draw_text(surf, "MUTE", (C.SCREEN_W - 24, C.SCREEN_H - 20), 16,
                         (220, 140, 130), anchor="midright", bold=True)


def draw_pause(surf, game):
    surf.blit(tinted((C.SCREEN_W, C.SCREEN_H), (6, 18, 8), 150), (0, 0))
    assets.draw_text(surf, assets.tr("paused"), (C.SCREEN_W // 2, 320), 64, C.GOLD,
                     bold=True, shadow=(3, 4, (20, 36, 14)))
    assets.draw_text(surf, assets.tr("resume"), (C.SCREEN_W // 2, 396), 24, (232, 238, 220))
    assets.draw_text(surf, assets.tr("ctrl2"), (C.SCREEN_W // 2, 448), 18, (188, 206, 180))


def draw_end(surf, game, victory: bool):
    surf.blit(tinted((C.SCREEN_W, C.SCREEN_H), (8, 16, 10), 168), (0, 0))
    color = C.GOLD if victory else (255, 132, 112)
    size = 64 if assets.LANG == "zh" else 50
    assets.draw_text(surf, assets.tr("victory" if victory else "defeat"),
                     (C.SCREEN_W // 2, 248), size, color, bold=True, shadow=(4, 5, (18, 26, 12)))
    sub = assets.tr("victory_sub" if victory else "defeat_sub")
    assets.draw_text(surf, sub, (C.SCREEN_W // 2, 320), 24, (232, 238, 220))
    assets.draw_text(surf, assets.tr("score", n=game.score), (C.SCREEN_W // 2, 376), 26,
                     (206, 226, 196), bold=True)
    waves = game.waves
    assets.draw_text(surf, assets.tr("wave", n=waves.wave_number, total=waves.wave_count),
                     (C.SCREEN_W // 2, 412), 18, (176, 196, 172))
    draw_button(surf, RESTART_BUTTON, assets.tr("restart"),
                RESTART_BUTTON.collidepoint(game.mouse_pos), size=26)
