"""游戏主循环：状态机、输入处理、世界更新与绘制。"""

from __future__ import annotations

import json
import math
import os
import random
from pathlib import Path

import pygame

from . import assets
from . import audio
from . import ui
from . import config as C
from .entities import (PLANT_CLASSES, Corpse, FireWave, FloatingText, GardenPlant, LawnMower, Particle,
                       Sun, Zombie)
from .level import MODES, WaveManager

SAVE_PATH = Path(os.environ.get("PVZ_SAVE_PATH", Path.home() / ".fat_fish_pvz.json"))

# 数字键 1~9、0 对应前十张卡片
_SEED_KEYS = (pygame.K_1, pygame.K_2, pygame.K_3, pygame.K_4, pygame.K_5,
                pygame.K_6, pygame.K_7, pygame.K_8, pygame.K_9, pygame.K_0,
                pygame.K_MINUS, pygame.K_EQUALS, pygame.K_b)


class Game:
    def __init__(self):
        pygame.init()
        assets.init_fonts()
        self.screen = pygame.display.set_mode((C.SCREEN_W, C.SCREEN_H))
        title = "植物大战僵尸 · Python 2.5D 重制版" if assets.LANG == "zh" else "Plants vs. Zombies · Python 2.5D"
        pygame.display.set_caption(title)
        icon = pygame.Surface((32, 32), pygame.SRCALPHA)
        assets.draw_window_icon(icon, 16, 16, 12)
        pygame.display.set_icon(icon)

        self.clock = pygame.time.Clock()
        self.audio = audio.Audio()
        self.background = assets.make_background()
        self.pool_background: pygame.Surface | None = None
        self.night_background: pygame.Surface | None = None
        self.mouse_pos = (0, 0)
        self.running = True
        self.time = 0.0
        self.menu_time = 0.0
        self.save = self._load_save()
        self.mode = "adventure"
        cleared = self.save.get("cleared", 0)
        self.cleared = min(len(C.STAGE_WAVES), max(0, cleared)) if type(cleared) is int else 0
        self.stage = self.latest_stage
        self.deck = []
        self.reward = None
        self.new_record = False

        self.reset_round()
        self.state = "menu"

    # ---------------- 存档 ----------------
    @staticmethod
    def _load_save() -> dict:
        try:
            data = json.loads(SAVE_PATH.read_text(encoding="utf-8"))
            return data if isinstance(data, dict) else {}
        except (OSError, ValueError):
            return {}

    def _write_save(self) -> None:
        if os.environ.get("PVZ_NO_SAVE"):
            return
        try:
            SAVE_PATH.write_text(json.dumps(self.save), encoding="utf-8")
        except OSError:
            pass

    def _record_endless(self) -> None:
        waves = max(0, self.waves.index)
        best_w = self.save.get("endless_wave", 0)
        best_s = self.save.get("endless_score", 0)
        self.new_record = waves > best_w or (waves == best_w and self.score > best_s)
        if self.new_record:
            self.save["endless_wave"] = waves
            self.save["endless_score"] = self.score
            self._write_save()

    # ---------------- 回合初始化 ----------------
    def is_water(self, row: int) -> bool:
        return self.pool and row in C.WATER_ROWS

    def reset_round(self) -> None:
        self.scene = C.chapter(self.stage) if self.mode == "adventure" else self.mode
        self.pool = self.scene == "pool"
        self.night = self.scene == "night"
        self.sun = {"conveyor": 0, "lawn": 200, "pool": 250, "night": 300}.get(self.scene, C.START_SUN)
        self.map_open = False
        self.food = 0
        self.score = 0
        self.elapsed = 0.0
        self.new_record = False
        self.grid = [[None] * C.COLS for _ in range(C.ROWS)]
        self.lily_grid = [[None] * C.COLS for _ in range(C.ROWS)]
        self.plants = []
        self.lilies = []
        self.zombies = []
        self.peas = []
        self.shots = []
        self.suns = []
        self.particles = []
        self.texts = []
        self.corpses = []
        self.fires = []
        self.mowers = [LawnMower(self, row, pool=self.is_water(row)) for row in range(C.ROWS)]
        self.waves = WaveManager(self.mode, stage=self.stage)
        self.enemies = list(dict.fromkeys(z for wave in self.waves.table for z in wave["zombies"]))
        self.cooldowns = {key: 0.0 for key in C.PLANT_ORDER}
        self.belt: list[str] = []
        self.belt_timer = 1.0

        self.selected: str | None = None
        self.selected_slot: int | None = None
        self.dragging = False
        self.sky_sun_timer = 3.0
        self.win_delay = 0.0
        self.shake = 0.0
        self.sun_pulse = 0.0
        self.announce_text = ""
        self.announce_color = C.WHITE
        self.announce_timer = 0.0
        self.announce_max = 1.0
        self.recent_rows: list[int] = []
        self.recent_giant_rows: list[int] = []

    @property
    def latest_stage(self):
        return min(self.cleared + 1, len(C.STAGE_WAVES))

    @property
    def catalog(self):
        if self.night:
            return C.NIGHT_CATALOG
        return C.POOL_CATALOG if self.pool else C.LAND_PLANT_ORDER

    @property
    def moon_row(self):
        return int(self.elapsed / C.MOON_PERIOD) % C.ROWS if self.night else -1

    def moonlit(self, plant):
        if not self.night or plant.kind not in C.NIGHT_PLANTS or not plant.spec.damage:
            return False
        return plant.row == self.moon_row or any(
            p.kind == "glowlamp" and not p.dead and
            (p.boost > 0 or (abs(p.col - plant.col) <= 1 and abs(p.row - plant.row) <= 1))
            for p in self.plants)

    @property
    def unlocked(self):
        if self.mode == "adventure":
            return tuple(k for k in self.catalog if C.UNLOCK_STAGE.get(k, 0) <= self.cleared)
        return self.catalog

    @property
    def capacity(self):
        if self.pool or self.night:
            return 8
        return min(3 + self.cleared, 6) if self.mode == "adventure" else 6

    def recommended(self):
        unlocked = self.unlocked
        if self.night:
            seeds = C.NIGHT_PICKS
        elif self.pool:
            seeds = C.ADVENTURE_POOL_PICKS if self.mode == "adventure" else C.POOL_RECOMMENDED
        elif self.mode == "adventure":
            last = min(self.cleared, len(C.REWARDS))
            seeds = unlocked[:3] + tuple(k for i in range(last, 0, -1) for k in (C.REWARDS[i-1], C.GARDEN[i]))
        else:
            seeds = unlocked
        return [k for k in seeds if k in unlocked][:self.capacity]

    def choose_stage(self, stage):
        if self.mode != "adventure" or self.state != "choosing" or not 1 <= stage <= self.latest_stage:
            return
        self.stage = stage
        self._prepare_picker()

    def _prepare_picker(self):
        previous = self.scene
        self.reset_round()
        if self.mode == "adventure" and self.scene != previous:
            self.lineups[previous] = self.deck
            self.deck = self.lineups.get(self.scene, self.recommended())
        self.inspect_key = self.deck[0] if self.deck else ("moonbud" if self.night else "sunflower")
        self.pick_hint = ""
        self.state = "choosing"

    def start(self, mode: str | None = None) -> None:
        self.reward = None
        if mode in MODES:
            self.mode = mode
            self.stage = self.latest_stage
            self.deck = []
            self.lineups = {}
            self.scene = C.chapter(self.stage) if mode == "adventure" else mode
        elif self.state == "won" and self.mode == "adventure":
            self.stage = min(self.stage + 1, self.latest_stage)
        self._prepare_picker()
        if self.mode == "conveyor":
            self.begin_battle()

    def toggle_card(self, key):
        if self.state != "choosing" or key not in self.catalog:
            return
        self.inspect_key = key
        self.pick_hint = ""
        if key in self.deck:
            self.deck.remove(key)
        elif key not in self.unlocked:
            n = C.UNLOCK_STAGE[key]
            self.pick_hint = f"通过冒险第 {n} 关解锁" if assets.LANG == "zh" else f"Clear stage {n} to unlock"
        elif len(self.deck) >= self.capacity:
            self.pick_hint = "卡槽已满，点击上方卡槽移除" if assets.LANG == "zh" else "Full. Click a top slot to remove it."
        else:
            self.deck.append(key)

    def pick_action(self, action):
        if self.state != "choosing":
            return
        self.pick_hint = ""
        if action == "toggle":
            self.toggle_card(self.inspect_key)
        elif action == "back":
            self.to_menu()
        elif action == "clear":
            self.deck.clear()
        elif action == "recommend":
            self.deck = self.recommended()
        elif action == "go":
            self.begin_battle()
        elif action == "map" and self.mode == "adventure":
            self.map_open = not self.map_open
        elif action in ("prev", "next"):
            self.choose_stage(self.stage + (1 if action == "next" else -1))

    def begin_battle(self):
        if self.mode != "conveyor":
            if self.state != "choosing":
                return
            if not self.deck:
                self.pick_hint = "请先选择植物" if assets.LANG == "zh" else "Choose a plant first"
                return
        else:
            # 开局保底发 1 张豌豆射手，避免纯防御卡开局卡死
            self.belt.append("peashooter")
            for _ in range(2):
                self.belt.append(self._roll_belt())
        self.state = "playing"
        if self.mode == "conveyor":
            prompt = assets.tr("belt_hint")
        elif self.night:
            prompt = assets.tr("night_prep")
        elif self.pool:
            prompt = assets.tr("pool_prep")
        else:
            prompt = assets.tr("prep")
        self.announce(prompt, (228, 240, 206))
        self.audio.play("plant", 0.6)

    def to_menu(self) -> None:
        self.state = "menu"
        self.menu_time = 0.0
        self.selected = None
        self.dragging = False

    # ---------------- 主循环 ----------------
    def run(self) -> None:
        while self.running:
            dt = min(0.05, self.clock.tick(C.FPS) / 1000.0)
            self.handle_events()
            self.update(dt)
            self.draw()
        pygame.quit()

    # ---------------- 卡片 ----------------
    def cards(self) -> list[str]:
        return list(self.belt if self.mode == "conveyor" else self.deck)

    def _roll_belt(self) -> str:
        keys = [k for k in C.PLANT_ORDER if C.PLANTS[k].belt_weight > 0]
        weights = [C.PLANTS[k].belt_weight for k in keys]
        return random.choices(keys, weights)[0]

    # ---------------- 输入 ----------------
    def handle_events(self) -> None:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            elif event.type == pygame.KEYDOWN:
                self.on_key(event.key)
            elif event.type == pygame.MOUSEMOTION:
                self.mouse_pos = event.pos
            elif event.type == pygame.MOUSEBUTTONDOWN:
                self.mouse_pos = event.pos
                self.on_mouse_down(event.pos, event.button)
            elif event.type == pygame.MOUSEBUTTONUP:
                self.mouse_pos = event.pos
                self.on_mouse_up(event.pos, event.button)

    def on_key(self, key: int) -> None:
        if key == pygame.K_m:
            muted = self.audio.toggle_mute()
            if assets.LANG == "zh":
                self.toast("已静音" if muted else "已开启声音")
            else:
                self.toast("Muted" if muted else "Sound on")
            return

        if self.state == "menu":
            if key in (pygame.K_1, pygame.K_KP1, pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
                self.start("adventure")
            elif key in (pygame.K_2, pygame.K_KP2):
                self.start("endless")
            elif key in (pygame.K_3, pygame.K_KP3):
                self.start("conveyor")
            elif key in (pygame.K_4, pygame.K_KP4):
                self.start("pool")
            elif key in (pygame.K_5, pygame.K_KP5):
                self.start("night")
            return

        if self.state == "choosing":
            if self.map_open:
                if key in (pygame.K_ESCAPE, pygame.K_g, pygame.K_q):
                    self.map_open = False
                return
            actions = {pygame.K_g: "map", pygame.K_ESCAPE: "back", pygame.K_q: "back", pygame.K_RETURN: "go",
                       pygame.K_KP_ENTER: "go", pygame.K_SPACE: "go", pygame.K_c: "clear",
                       pygame.K_a: "recommend",  pygame.K_LEFT: "prev", pygame.K_RIGHT: "next"}
            if key in actions:
                self.pick_action(actions[key])
            elif key in _SEED_KEYS and _SEED_KEYS.index(key) < len(self.catalog):
                self.toggle_card(self.catalog[_SEED_KEYS.index(key)])
            return

        if key == pygame.K_r:
            self.start()
            return

        if key == pygame.K_q and self.state in ("playing", "paused", "won", "lost"):
            self.to_menu()
            return

        if self.state in ("won", "lost"):
            if key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
                self.start()
            elif key == pygame.K_ESCAPE:
                self.to_menu()
            return

        if key == pygame.K_ESCAPE:
            if self.state == "playing":
                if self.selected is not None:
                    self.deselect()
                else:
                    self.state = "paused"
            elif self.state == "paused":
                self.state = "playing"
            return

        if key == pygame.K_SPACE:
            if self.state == "playing":
                self.state = "paused"
            elif self.state == "paused":
                self.state = "playing"
            return

        if self.state != "playing":
            return

        if key == pygame.K_f:
            self.select_food()
        elif key in _SEED_KEYS:
            index = _SEED_KEYS.index(key)
            cards = self.cards()
            if index < len(cards):
                self.select_seed(cards[index], slot=index)

    def deselect(self) -> None:
        self.selected = None
        self.selected_slot = None
        self.dragging = False

    def on_mouse_down(self, pos, button: int) -> None:
        if self.state == "choosing":
            if button == 1:
                if self.map_open:
                    if ui.MAP_BACK.collidepoint(pos):
                        self.map_open = False
                    for stage in range(1, len(C.STAGES) + 1):
                        if ui.stage_rect(stage).collidepoint(pos):
                            self.choose_stage(stage)
                            break
                    return
                for action, rect in ui.pick_buttons(self).items():
                    if rect.collidepoint(pos):
                        self.pick_action(action)
                        return
                for i, key in enumerate(self.catalog):
                    if ui.pick_rect(i).collidepoint(pos):
                        self.inspect_key = key
                        self.pick_hint = ""
                        return
                for i, key in enumerate(self.deck):
                    if ui.slot_rect(i, self.capacity).collidepoint(pos):
                        self.toggle_card(key)
                        return
            return
        if self.state == "menu":
            if button == 1:
                for mode, rect in ui.MODE_BUTTONS.items():
                    if rect.collidepoint(pos):
                        self.start(mode)
                        break
            return

        if self.state == "paused":
            if button == 1:
                if ui.PAUSE_RESUME_BTN.collidepoint(pos):
                    self.state = "playing"
                elif ui.PAUSE_RESTART_BTN.collidepoint(pos):
                    self.start()
                elif ui.PAUSE_MENU_BTN.collidepoint(pos):
                    self.to_menu()
            return

        if self.state in ("won", "lost"):
            if button == 1:
                if ui.RESTART_BUTTON.collidepoint(pos):
                    self.start()
                elif ui.MENU_BUTTON.collidepoint(pos):
                    self.to_menu()
            return

        if self.state != "playing":
            return

        if button == 3:
            self.deselect()
            return
        if button != 1:
            return

        # 阳光 / 鱼食优先级最高
        for sun in reversed(self.suns):
            if sun.contains(pos):
                self.collect_sun(sun)
                return

        if pos[1] < C.HUD_H:
            cards = self.cards()
            for i, key in enumerate(cards):
                if ui.seed_rect(i, len(cards)).collidepoint(pos):
                    self.select_seed(key, drag=True, slot=i)
                    return
            if ui.SHOVEL_RECT.collidepoint(pos):
                if self.selected == "shovel":
                    self.deselect()
                else:
                    self.deselect()
                    self.selected = "shovel"
                    self.dragging = True
            elif ui.FOOD_PANEL.collidepoint(pos):
                self.select_food(drag=True)
            elif ui.TOP_MENU_BUTTON.collidepoint(pos):
                self.deselect()
                self.state = "paused"
            return

        cell = self.cell_at(pos)
        if cell is not None and self.selected is not None:
            if self.selected == "shovel":
                self.use_shovel(*cell)
            elif self.selected == "food":
                self.use_food(*cell)
            else:
                self.try_plant(*cell)
        elif cell is None and self.selected is not None:
            # 点击草坪外任意非按钮空白区域，立即取消手持卡片/铲子/能量豆
            self.deselect()

    def on_mouse_up(self, pos, button: int) -> None:
        if self.state != "playing" or button != 1:
            return
        if self.dragging and self.selected is not None:
            cell = self.cell_at(pos)
            if cell is not None:
                if self.selected == "shovel":
                    self.use_shovel(*cell)
                elif self.selected == "food":
                    self.use_food(*cell)
                elif self.selected in C.PLANTS:
                    self.try_plant(*cell)
        self.dragging = False

    def cell_at(self, pos) -> tuple[int, int] | None:
        if C.in_board(pos[0], pos[1]):
            return C.col_at(pos[0]), C.row_at(pos[1])
        return None

    # ---------------- 种植 ----------------
    def select_seed(self, key: str, drag: bool = False, slot: int | None = None) -> None:
        if self.state != "playing" or key not in self.cards():
            return
        if self.selected == key and self.selected_slot == slot:
            self.deselect()
            return
        if self.mode != "conveyor" and key in C.PLANTS:
            spec = C.PLANTS[key]
            if self.cooldowns[spec.key] > 0:
                self.toast(assets.tr("hint_cd"))
                self.audio.play("error", 0.5)
                return
            if self.sun < spec.cost:
                self.toast(assets.tr("hint_sun"))
                self.audio.play("error", 0.5)
                return
        self.selected = key
        self.selected_slot = slot
        self.dragging = drag

    def select_food(self, drag: bool = False) -> None:
        if self.selected == "food":
            self.deselect()
        elif self.food <= 0:
            self.toast(assets.tr("hint_nofood"))
            self.audio.play("error", 0.5)
        else:
            self.deselect()
            self.selected = "food"
            self.dragging = drag
            self.toast(assets.tr("hint_food"))

    def can_place(self, col: int, row: int) -> bool:
        if self.state != "playing" or self.selected not in self.cards():
            return False
        spec = C.PLANTS[self.selected]
        water = self.is_water(row)
        if spec.key in C.WATER_PLANTS:
            if not water or self.lily_grid[row][col] is not None or self.grid[row][col] is not None:
                return False
        elif water:
            if self.grid[row][col] is not None or self.lily_grid[row][col] is None:
                return False
        elif self.grid[row][col] is not None:
            return False
        if self.mode == "conveyor":
            return True
        return self.sun >= spec.cost and self.cooldowns[spec.key] <= 0

    def try_plant(self, col: int, row: int) -> bool:
        if self.state != "playing" or self.selected not in self.cards():
            return False
        spec = C.PLANTS[self.selected]
        belt = self.mode == "conveyor"
        water = self.is_water(row)
        if spec.key in C.WATER_PLANTS:
            if not water:
                self.toast(assets.tr("hint_lily_only"))
                self.audio.play("error", 0.5)
                return False
            if self.lily_grid[row][col] is not None or self.grid[row][col] is not None:
                self.toast(assets.tr("hint_occupied"))
                self.audio.play("error", 0.5)
                return False
        elif water:
            if self.grid[row][col] is not None:
                self.toast(assets.tr("hint_occupied"))
                self.audio.play("error", 0.5)
                return False
            if self.lily_grid[row][col] is None:
                self.toast(assets.tr("hint_need_lily"))
                self.audio.play("error", 0.5)
                return False
        elif self.grid[row][col] is not None:
            self.toast(assets.tr("hint_occupied"))
            self.audio.play("error", 0.5)
            return False
        if not belt:
            if self.cooldowns[spec.key] > 0:
                self.toast(assets.tr("hint_cd"))
                self.audio.play("error", 0.5)
                return False
            if self.sun < spec.cost:
                self.toast(assets.tr("hint_sun"))
                self.audio.play("error", 0.5)
                return False

        plant = PLANT_CLASSES[spec.key](self, col, row)
        if spec.key == "lilypad":
            self.lily_grid[row][col] = plant
            self.lilies.append(plant)
        else:
            self.grid[row][col] = plant
            self.plants.append(plant)
        if belt:
            slot = self.selected_slot
            if slot is not None and 0 <= slot < len(self.belt) and self.belt[slot] == spec.key:
                self.belt.pop(slot)
            elif spec.key in self.belt:
                self.belt.remove(spec.key)
        else:
            self.sun -= spec.cost
            self.cooldowns[spec.key] = spec.cooldown
        self.deselect()
        self.audio.play("plant", 0.75)
        if spec.key == "lilypad":
            self.burst(plant.cx, plant.cy + 26, 8, (150, 222, 248), spread=80, size=2.6)
            self.burst(plant.cx, plant.cy + 20, 5, (116, 204, 96), spread=60, size=2.2)
        else:
            self.burst(plant.cx, plant.cy + 36, 8, (132, 90, 48), spread=76, size=2.6)
            self.burst(plant.cx, plant.cy + 32, 5, (108, 196, 56), spread=64, size=2.2)
        return True

    def use_shovel(self, col: int, row: int) -> None:
        plant = self.grid[row][col]
        if plant is None and self.is_water(row):
            plant = self.lily_grid[row][col]
            if plant is not None:
                self.lily_grid[row][col] = None
                if plant in self.lilies:
                    self.lilies.remove(plant)
                plant.dead = True
                self.burst(plant.cx, plant.cy + 22, 10, (150, 222, 248), spread=90)
                self.audio.play("plant", 0.5)
                self.deselect()
                return
        if plant is None:
            self.audio.play("error", 0.5)
            return
        self.grid[row][col] = None
        if plant in self.plants:
            self.plants.remove(plant)
        plant.dead = True
        self.burst(plant.cx, plant.cy + 22, 10, (134, 92, 48), spread=90)
        self.audio.play("plant", 0.5)
        self.deselect()

    def use_food(self, col: int, row: int) -> None:
        if self.food <= 0 or self.state != "playing":
            return
        plant = self.grid[row][col]
        if plant is None and self.is_water(row):
            plant = self.lily_grid[row][col]
        if plant is None or plant.dead:
            self.audio.play("error", 0.5)
            return
        self.food -= 1
        plant.feed()
        self.audio.play("food", 0.8)
        self.burst(plant.cx, plant.cy, 14, (150, 255, 170), spread=120, size=3)
        self.texts.append(FloatingText("MAX!", plant.cx, plant.cy - 50, (170, 255, 190), 24, 0.9, -48))
        if self.food <= 0:
            self.deselect()

    # ---------------- 世界事件 ----------------
    def collect_sun(self, sun: Sun) -> None:
        if sun.state in ("collect", "gone"):
            return
        if sun.kind == "food":
            if self.food >= C.FOOD_MAX:
                sun.life = max(sun.life, 6.0)
                self.toast(assets.tr("hint_food_full"))
                self.audio.play("error", 0.45)
                return
            sun.collect()
            self.food += 1
            self.audio.play("food", 0.7)
            self.burst(sun.x, sun.y, 10, (150, 255, 170), spread=90, size=3)
            self.texts.append(FloatingText("+" + assets.tr("food"), sun.x, sun.y - 16,
                                           (180, 255, 196), 20, 0.9, -46))
            return
        sun.collect()
        self.sun += sun.value
        self.sun_pulse = 1.0
        self.audio.play("sun", 0.7)
        self.burst(sun.x, sun.y, 10, (255, 238, 150), spread=90, size=3)
        self.texts.append(FloatingText(f"+{sun.value}", sun.x, sun.y - 16,
                                       (255, 240, 170), 22, 0.8, -46))

    def spawn_sun_from_plant(self, plant, count=1) -> None:
        # Fan out multiple drops so each can be tapped even beside the fence.
        first = max(C.BOARD_X + 22, min(plant.cx - (count - 1) * 21, C.BOARD_RIGHT - 22 - (count - 1) * 42))
        for i in range(count):
            sun = Sun(plant.cx + random.uniform(-6, 6), plant.cy - 10, plant.cy + 28, plant.spec.sun_amount, hop=True)
            if count > 1:
                sun.vx = (first + 42 * i - sun.x) / 0.86
            self.suns.append(sun)

    def spawn_zombie(self, kind: str) -> None:
        avoid = set(self.recent_rows[-2:])
        if kind == "giant":
            avoid.update(self.recent_giant_rows[-2:])
        if kind == "snorkel" and self.pool:
            water = [r for r in C.WATER_ROWS if r not in avoid]
            row = random.choice(water or list(C.WATER_ROWS))
        else:
            lanes = [r for r in range(C.ROWS)
                     if not self.is_water(r) or kind in ("normal", "cone", "bucket")]
            choices = [r for r in lanes if r not in avoid]
            if not choices and kind == "giant":
                choices = [r for r in lanes if r not in self.recent_giant_rows[-1:]]
            row = random.choice(choices or lanes)
        self.recent_rows.append(row)
        if kind == "giant":
            self.recent_giant_rows.append(row)
        self.zombies.append(Zombie(self, kind, row, self.waves.hp_mult))

    def on_zombie_rage(self, zombie: Zombie) -> None:
        self.burst(zombie.x - 20, zombie.y - 6, 10, (236, 230, 208), spread=100, size=2.6)
        self.texts.append(FloatingText("!!", zombie.x, zombie.y - 70, (255, 120, 96), 28, 0.9, -40))
        self.audio.play("wave", 0.25)

    def swallow(self, zombie: Zombie) -> None:
        zombie.swallowed = True
        self.burst(zombie.x, zombie.y - 10, 12, (200, 150, 240), spread=120, size=3)
        zombie.kill()

    def on_zombie_killed(self, zombie: Zombie) -> None:
        self.score += zombie.spec.score
        if not zombie.swallowed:
            self.burst(zombie.x, zombie.y - 4, 14, (136, 158, 108), spread=150, size=3)
            self.burst(zombie.x, zombie.y - 22, 5, (92, 110, 76), spread=100, size=2)
            corpse = Corpse(zombie.visual_kind, zombie.x, zombie.y + 40, zombie.raged, zombie.row)
            self.corpses.append(corpse)
        self.texts.append(FloatingText(f"+{zombie.spec.score}", zombie.x,
                                       zombie.y - 46, (255, 236, 150), 18, 0.7, -40))
        always = zombie.kind in ("flag", "giant")
        if always or random.random() < C.FOOD_DROP_CHANCE:
            x = min(max(zombie.x, C.BOARD_X + 20), C.BOARD_RIGHT - 20)
            self.suns.append(Sun(x, zombie.y - 20, zombie.y + 30, 1, falling=False,
                                 lifetime=14.0, kind="food"))

    def explode_mine(self, plant) -> None:
        """土豆地雷引爆：100% 清空自身及上下左右一格内的所有僵尸。"""
        for z in self.zombies:
            if z.dead:
                continue
            dr = abs(z.row - plant.row)
            dx = abs(z.x - plant.cx)
            if (dr == 0 and dx <= C.CELL_W * 1.55) or (dr == 1 and dx <= C.CELL_W * 0.95):
                z.kill()
        self.audio.play("explode", 0.9)
        self.shake = max(self.shake, 0.42)
        for _ in range(38):
            a = random.uniform(0, 6.283)
            speed = random.uniform(70, 380)
            color = random.choice(((255, 214, 92), (255, 148, 56), (224, 70, 52), (146, 98, 52)))
            self.particles.append(Particle(plant.cx, plant.cy + 12, math.cos(a) * speed,
                                           math.sin(a) * speed - 40, random.uniform(0.3, 0.78),
                                           color, random.uniform(2.8, 6.0), 260))
        self.texts.append(FloatingText("SPUDOW!", plant.cx, plant.cy - 40, (255, 226, 130), 28, 0.95, -48))

    def explode(self, x: float, y: float, radius: float, damage: float, small: bool = False,
                row: int | None = None) -> None:
        for z in self.zombies:
            if z.dead:
                continue
            if row is not None:
                # 樱桃炸弹：精准 3x3 网格判定，不漏对角格边缘僵尸
                hit = abs(z.row - row) <= 1 and abs(z.x - x) <= C.CELL_W * 1.65
            else:
                dx, dy = z.x - x, z.y - y
                hit = dx * dx + dy * dy <= radius * radius
            if hit:
                z.take_damage(damage)
        self.audio.play("explode", 0.7 if small else 1.0)
        self.shake = max(self.shake, 0.28 if small else 0.5)
        for _ in range(26 if small else 46):
            a = random.uniform(0, 6.283)
            speed = random.uniform(60, 300 if small else 460)
            color = random.choice(((255, 214, 92), (255, 150, 60), (224, 70, 52), (120, 40, 30)))
            self.particles.append(Particle(x, y, math.cos(a) * speed, math.sin(a) * speed,
                                           random.uniform(0.3, 0.8), color,
                                           random.uniform(2.5, 6.0), 260))
        self.texts.append(FloatingText("BOOM!", x, y - 40, (255, 226, 150), 24 if small else 30, 0.9, -50))

    def fire_lane(self, row: int, x: float) -> None:
        self.fires.append(FireWave(self, row, x))
        self.audio.play("fire", 1.0)
        self.shake = max(self.shake, 0.3)
        self.burst(x, C.lane_center(row), 20, (255, 170, 60), spread=200, size=4)

    def burst(self, x: float, y: float, count: int, color, spread: float = 120.0,
              size: float = 3.0) -> None:
        for _ in range(count):
            a = random.uniform(0, 6.283)
            speed = random.uniform(20, spread)
            self.particles.append(Particle(x, y, math.cos(a) * speed, math.sin(a) * speed - 30,
                                           random.uniform(0.25, 0.6), color,
                                           size * random.uniform(0.7, 1.3), 180))

    def announce(self, content: str, color=C.WHITE) -> None:
        self.announce_text = content
        self.announce_color = color
        self.announce_max = 3.0
        self.announce_timer = 3.0

    def toast(self, content: str) -> None:
        x, y = self.mouse_pos
        self.texts.append(FloatingText(content, x, max(C.HUD_H + 24, y - 30),
                                       (255, 214, 170), 18, 0.9, -26))

    def live_zombies(self) -> list[Zombie]:
        return [z for z in self.zombies if not z.dead]

    def lose(self) -> None:
        if self.state != "playing":
            return
        self.state = "lost"
        self.shake = 0.6
        self.audio.play("lose", 1.0)
        if self.mode == "endless":
            self._record_endless()

    def win(self) -> None:
        if self.state != "playing":
            return
        self.state = "won"
        if self.mode == "adventure" and self.stage > self.cleared:
            self.cleared = self.stage
            self.save["cleared"] = self.cleared
            rewards = C.stage_rewards(self.stage)
            self.reward = rewards[0] if rewards else None
            self._write_save()
        self.audio.play("win", 1.0)

    # ---------------- 更新 ----------------
    def update(self, dt: float) -> None:
        self.time += dt
        self.sun_pulse = max(0.0, self.sun_pulse - dt * 2.5)
        self.shake = max(0.0, self.shake - dt)
        if self.announce_timer > 0:
            self.announce_timer = max(0.0, self.announce_timer - dt)

        if self.state == "menu":
            self.menu_time += dt
            return

        if self.state in ("paused", "choosing"):
            return

        if self.state in ("won", "lost"):
            self._update_effects(dt)
            return

        self.elapsed += dt
        for key in self.cooldowns:
            if self.cooldowns[key] > 0:
                self.cooldowns[key] = max(0.0, self.cooldowns[key] - dt)

        self.waves.update(dt, self)

        if self.mode == "conveyor":
            self.belt_timer -= dt
            if self.belt_timer <= 0:
                self.belt_timer = C.BELT_INTERVAL
                if len(self.belt) < C.BELT_MAX:
                    self.belt.append(self._roll_belt())
                    self.audio.play("plant", 0.25)
        elif not self.night:
            self.sky_sun_timer -= dt
            if self.sky_sun_timer <= 0:
                self.sky_sun_timer = random.uniform(4, 5) if self.waves.opening else random.uniform(*C.SUN_FALL_INTERVAL)
                x = random.uniform(C.BOARD_X + 30, C.BOARD_RIGHT - 30)
                target = random.uniform(C.BOARD_Y + 70, C.BOARD_BOTTOM - 40)
                self.suns.append(Sun(x, C.HUD_H + 8, target))

        self.shots = [s for s in self.shots if s.advance(dt)]
        for plant in self.plants:
            plant.update(dt)
        for zombie in self.zombies:
            zombie.update(dt)
        for pea in self.peas:
            pea.update(dt)
        for mower in self.mowers:
            mower.update(dt)
        for fire in self.fires:
            fire.update(dt)
        for sun in self.suns:
            sun.update(dt)
        self._update_effects(dt)

        self._cleanup()

        # 僵尸闯进房屋
        for zombie in self.zombies:
            if zombie.x < C.MOWER_TRIGGER_X:
                mower = self.mowers[zombie.row]
                if mower.state == "idle":
                    mower.trigger()
                elif zombie.x < C.HOUSE_X:
                    self.lose()
                    return

        if self.waves.finished and not self.live_zombies():
            self.win_delay += dt
            if self.win_delay >= 1.2:
                self.win()

    def _update_effects(self, dt: float) -> None:
        for particle in self.particles:
            particle.update(dt)
        for text in self.texts:
            text.update(dt)
        for corpse in self.corpses:
            corpse.update(dt)

    def _cleanup(self) -> None:
        for plant in self.plants:
            if plant.dead and self.grid[plant.row][plant.col] is plant:
                self.grid[plant.row][plant.col] = None
        for lily in self.lilies:
            if lily.dead and self.lily_grid[lily.row][lily.col] is lily:
                self.lily_grid[lily.row][lily.col] = None
        self.plants = [p for p in self.plants if not p.dead]
        self.lilies = [l for l in self.lilies if not l.dead]
        self.zombies = [z for z in self.zombies if not z.dead]
        self.peas = [p for p in self.peas if not p.dead]
        self.suns = [s for s in self.suns if s.state != "gone"]
        self.fires = [f for f in self.fires if not f.dead]
        self.particles = [p for p in self.particles if p.life > 0]
        self.texts = [t for t in self.texts if t.life > 0]
        self.corpses = [c for c in self.corpses if c.life > 0]

    # ---------------- 绘制 ----------------
    def _current_background(self) -> pygame.Surface:
        if self.night:
            if self.night_background is None:
                self.night_background = assets.make_night_background(self.background)
            return self.night_background
        if self.pool:
            if self.pool_background is None:
                self.pool_background = assets.make_pool_background()
            return self.pool_background
        return self.background

    def draw(self) -> None:
        self.screen.blit(self._current_background(), (0, 0))
        if self.state == "menu":
            ui.draw_menu(self.screen, self)
        elif self.state == "choosing":
            if self.map_open:
                ui.draw_stage_map(self.screen, self)
            else:
                ui.draw_picker(self.screen, self)
        else:
            self.draw_world(self.screen)
            ui.draw_hud(self.screen, self)
            ui.draw_hint_bar(self.screen, self)
            if self.state == "paused":
                ui.draw_pause(self.screen, self)
            elif self.state == "won":
                ui.draw_end(self.screen, self, True)
            elif self.state == "lost":
                ui.draw_end(self.screen, self, False)

        if self.shake > 0:
            snapshot = self.screen.copy()
            dx = random.randint(-6, 6)
            dy = random.randint(-6, 6)
            self.screen.fill((0, 0, 0))
            self.screen.blit(snapshot, (dx, dy))

        pygame.display.flip()

    def draw_world(self, surf) -> None:
        if self.night:
            assets.draw_moonlight(surf, self.moon_row, self.elapsed)
        elif self.pool:
            assets.draw_pool_water(surf, self.time)
        for mower in self.mowers:
            mower.draw(surf)
        # 按行从上到下绘制，下面的行盖住上面的行，巨人等高个子才不会穿帮
        for row in range(C.ROWS):
            for lily in self.lilies:
                if lily.row == row:
                    lily.draw(surf)
            for plant in self.plants:
                if plant.row == row:
                    plant.draw(surf)
            for corpse in self.corpses:
                if corpse.row == row:
                    corpse.draw(surf)
            for zombie in self.zombies:
                if zombie.row == row:
                    zombie.draw(surf)
        for plant in self.plants:
            if isinstance(plant, GardenPlant):
                plant.draw_cast(surf)
        for shot in self.shots:
            shot.draw(surf)
        for fire in self.fires:
            fire.draw(surf)
        for pea in self.peas:
            pea.draw(surf)
        for sun in self.suns:
            sun.draw(surf)
        self.draw_placement(surf)
        for particle in self.particles:
            particle.draw(surf)
        for text in self.texts:
            text.draw(surf)
        self.draw_announcement(surf)

    def coverage(self, key, col, row):
        """Grid cells for direct targeting or a fixed area. Splash and bounces depend on enemies."""
        if C.PLANTS[key].sun_interval or key in ("wallnut", "lilypad"):
            return []
        rows, first, last = (row,), col, C.COLS - 1
        if key in ("glowlamp", "quake", "cherrybomb", "mine"):
            rows, first, last = (row - 1, row, row + 1), col - 1, col + 1
        elif key in ("twin", "jalapeno"):
            first = 0
        elif key == "watchvine":
            first, last = col - 1, col + 1
        elif key in ("briar", "moss", "anchor", "shellroot", "chomper"):
            last = col + 1
        elif key in ("stardust", "duskfern"):
            last = col + (3 if key == "stardust" else 4)
        elif key in ("fan", "threepeater", "scout", "hive"):
            rows = (row - 1, row, row + 1)
        elif key in ("coral", "tide", "whirl", "pearl"):
            rows = C.WATER_ROWS
        elif key == "starfall" and row != self.moon_row:
            rows = (row, self.moon_row)
        return [(r, max(0, first), min(C.COLS - 1, last)) for r in rows if 0 <= r < C.ROWS]

    def draw_placement(self, surf) -> None:
        if self.state != "playing" or self.selected is None:
            return
        cell = self.cell_at(self.mouse_pos)
        if cell is None:
            return
        col, row = cell
        x = C.BOARD_X + col * C.CELL_W
        y = C.BOARD_Y + row * C.CELL_H
        if self.selected in ("shovel", "food"):
            plant = self.grid[row][col]
            if plant is None and self.is_water(row):
                plant = self.lily_grid[row][col]
            if plant is not None:
                shovel = self.selected == "shovel"
                pygame.draw.rect(surf, (255, 154, 120) if shovel else (140, 255, 170),
                                 (x + 3, y + 3, C.CELL_W - 6, C.CELL_H - 6), 3, border_radius=8)
                surf.blit(ui.tinted((C.CELL_W, C.CELL_H), (255, 120, 90) if shovel else (120, 255, 150), 46),
                          (x, y))
            return

        valid = self.can_place(col, row)
        if valid:
            for r, first, last in self.coverage(self.selected, col, row):
                rect = pygame.Rect(C.BOARD_X + first * C.CELL_W, C.BOARD_Y + r * C.CELL_H,
                                   (last - first + 1) * C.CELL_W, C.CELL_H).inflate(-6, -6)
                surf.blit(ui.tinted(rect.size, (169, 255, 202), 38), rect)
                pygame.draw.rect(surf, (161, 252, 196), rect, 2, border_radius=8)
        surf.blit(ui.tinted((C.CELL_W, C.CELL_H), (240, 255, 210) if valid else (230, 84, 72), 44),
                  (x, y))
        img = assets.plant_sprite(self.selected, 1.0, shadow=False).copy()
        img.set_alpha(150 if valid else 85)
        surf.blit(img, img.get_rect(center=(x + C.CELL_W // 2, y + C.CELL_H // 2)))

    def draw_announcement(self, surf) -> None:
        if self.announce_timer <= 0 or not self.announce_text:
            return
        fade_in = min(1.0, (self.announce_max - self.announce_timer) / 0.22)
        fade_out = min(1.0, self.announce_timer / 0.55)
        alpha = int(255 * min(fade_in, fade_out))
        size = 44 if assets.LANG == "zh" else 36
        f = assets.font(size, True)
        fg = f.render(self.announce_text, True, self.announce_color)
        outline_img = f.render(self.announce_text, True, (36, 14, 10))
        pad = 8
        box = pygame.Surface((fg.get_width() + pad * 2, fg.get_height() + pad * 2), pygame.SRCALPHA)
        for ox in (-3, 0, 3):
            for oy in (-3, 0, 3):
                if ox or oy:
                    box.blit(outline_img, (pad + ox, pad + oy))
        box.blit(fg, (pad, pad))
        box.set_alpha(alpha)
        rect = box.get_rect(center=(C.BOARD_X + C.BOARD_W // 2, C.BOARD_Y + C.BOARD_H // 2 - 20))
        bar = ui.tinted((rect.width + 56, rect.height + 14), (18, 28, 12), int(alpha * 0.52))
        surf.blit(bar, bar.get_rect(center=rect.center))
        surf.blit(box, rect)
