"""全局常量、数值表与界面文案。"""

from __future__ import annotations

from dataclasses import dataclass

# ---------------- 窗口与帧率 ----------------
SCREEN_W = 1200
SCREEN_H = 760
FPS = 60
HUD_H = 116

# ---------------- 草坪网格 ----------------
COLS = 9
ROWS = 5
CELL_W = 96
CELL_H = 112
BOARD_X = 240
BOARD_Y = 140
BOARD_W = COLS * CELL_W
BOARD_H = ROWS * CELL_H
BOARD_RIGHT = BOARD_X + BOARD_W
BOARD_BOTTOM = BOARD_Y + BOARD_H

# 僵尸从屏幕右侧进入，走到房屋位置就算失败
ZOMBIE_SPAWN_X = SCREEN_W + 40
MOWER_X = BOARD_X - 34
MOWER_TRIGGER_X = BOARD_X - 6
HOUSE_X = BOARD_X - 84

# ---------------- 阳光 ----------------
START_SUN = 100
SUN_VALUE = 25
SUN_FALL_INTERVAL = (6.5, 9.5)
SUN_LIFETIME = 10.0
SUN_FALL_SPEED = 55.0

# ---------------- 战斗数值 ----------------
ZOMBIE_ATTACK_DPS = 40.0
PEA_SPEED = 430.0
SLOW_DURATION = 3.0
SLOW_FACTOR = 0.45
CHERRY_DAMAGE = 1800.0
CHERRY_RADIUS = CELL_W * 1.55

# ---------------- 颜色 ----------------
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
TEXT_DARK = (46, 34, 22)

LAWN_LIGHT = (116, 186, 74)
LAWN_DARK = (102, 170, 64)
LAWN_EDGE = (72, 122, 46)
GROUND_DARK = (52, 88, 46)
HUD_WOOD = (92, 62, 38)
HUD_WOOD_DARK = (58, 38, 22)
HUD_WOOD_LIGHT = (128, 92, 56)
CARD_BG = (236, 222, 182)
CARD_BG_DIM = (150, 140, 116)
CARD_BORDER = (108, 78, 46)
SUN_YELLOW = (255, 206, 56)
SUN_TEXT = (60, 44, 20)
GOLD = (255, 214, 92)
DANGER = (216, 70, 58)
HP_GREEN = (96, 196, 72)
HP_RED = (206, 66, 54)


def cell_center(col: int, row: int) -> tuple[int, int]:
    """返回某格中心的像素坐标。"""
    return BOARD_X + col * CELL_W + CELL_W // 2, BOARD_Y + row * CELL_H + CELL_H // 2


def lane_center(row: int) -> int:
    return BOARD_Y + row * CELL_H + CELL_H // 2


def col_at(x: float) -> int:
    """像素 x 落在第几列（可能越界，调用方需自行检查）。"""
    return int((x - BOARD_X) // CELL_W)


def row_at(y: float) -> int:
    return int((y - BOARD_Y) // CELL_H)


def in_board(x: float, y: float) -> bool:
    return BOARD_X <= x < BOARD_RIGHT and BOARD_Y <= y < BOARD_BOTTOM


# ---------------- 植物 ----------------
@dataclass(frozen=True)
class PlantSpec:
    key: str
    name: str
    name_en: str
    desc: str
    desc_en: str
    cost: int
    cooldown: float
    hp: int
    fire_interval: float = 0.0
    damage: float = 0.0
    burst: int = 1
    sun_interval: float = 0.0
    sun_amount: int = 0


PLANT_ORDER = ("sunflower", "peashooter", "wallnut", "snowpea", "repeater", "cherrybomb")

PLANTS: dict[str, PlantSpec] = {
    "sunflower": PlantSpec(
        "sunflower", "太阳大肥鱼", "Sunny Fat Fish", "头顶太阳，定时吐出阳光", "Balances the sun and drops sun over time",
        cost=50, cooldown=7.0, hp=300, sun_interval=10.0, sun_amount=25,
    ),
    "peashooter": PlantSpec(
        "peashooter", "泡泡大肥鱼", "Bubble Fat Fish", "鼓起腮帮喷射泡泡", "Spits bubbles along its lane",
        cost=100, cooldown=7.0, hp=300, fire_interval=1.4, damage=20,
    ),
    "wallnut": PlantSpec(
        "wallnut", "鼓鼓大肥鱼", "Puffy Fat Fish", "把自己吹成圆球挡住僵尸", "Puffs up into a bouncy shield",
        cost=50, cooldown=20.0, hp=4000,
    ),
    "snowpea": PlantSpec(
        "snowpea", "冰霜大肥鱼", "Frost Fat Fish", "吐出冰泡泡，冻慢僵尸", "Icy bubbles slow zombies down",
        cost=175, cooldown=8.0, hp=300, fire_interval=1.5, damage=20,
    ),
    "repeater": PlantSpec(
        "repeater", "双泡大肥鱼", "Twin Bubble Fish", "左右开弓，一次两颗泡泡", "Fires two bubbles per volley",
        cost=200, cooldown=8.0, hp=300, fire_interval=1.5, damage=20, burst=2,
    ),
    "cherrybomb": PlantSpec(
        "cherrybomb", "河豚大肥鱼", "Puffer Bomb Fish", "气成河豚，炸飞周围僵尸", "Inflates and blows up nearby zombies",
        cost=150, cooldown=35.0, hp=300,
    ),
}


# ---------------- 僵尸 ----------------
@dataclass(frozen=True)
class ZombieSpec:
    key: str
    name: str
    name_en: str
    hp: int
    speed: float
    score: int = 10


ZOMBIES: dict[str, ZombieSpec] = {
    "normal": ZombieSpec("normal", "普通僵尸", "Zombie", hp=200, speed=20.0),
    "cone": ZombieSpec("cone", "路障僵尸", "Conehead Zombie", hp=350, speed=20.0, score=15),
    "bucket": ZombieSpec("bucket", "铁桶僵尸", "Buckethead Zombie", hp=550, speed=18.0, score=20),
    "flag": ZombieSpec("flag", "旗帜僵尸", "Flag Zombie", hp=220, speed=26.0, score=15),
}


# ---------------- 文案 ----------------
# 中文 / English，若系统缺少中文字体会自动使用英文
TEXTS: dict[str, tuple[str, str]] = {
    "title": ("大肥鱼大战僵尸", "FAT FISH vs ZOMBIES"),
    "subtitle": ("DeepSeek 大肥鱼 · Python 版", "DeepSeek fat fish · Python · pygame"),
    "start": ("开始游戏", "START GAME"),
    "menu_hint": ("守住草坪，别让僵尸走进房子！", "Defend the lawn. Don't let them in!"),
    "ctrl1": ("点击阳光收集 · 点击卡片选大肥鱼 · 点击草坪种下", "Click sun to collect · pick a fish · click a tile"),
    "ctrl2": ("空格 暂停    M 静音    R 重开    Esc 取消选择", "SPACE pause    M mute    R restart    ESC cancel"),
    "paused": ("游戏暂停", "PAUSED"),
    "resume": ("按 空格 继续", "Press SPACE to resume"),
    "victory": ("胜利！", "VICTORY!"),
    "victory_sub": ("你守住了房子，僵尸们被击退了！", "You defended the house. The zombies are gone!"),
    "defeat": ("僵尸吃掉了你的大肥鱼！", "THE ZOMBIES ATE YOUR FAT FISH!"),
    "defeat_sub": ("别灰心，再试一次吧。", "Don't give up. Try again."),
    "restart": ("重新开始", "PLAY AGAIN"),
    "wave": ("第 {n} 波 / 共 {total} 波", "Wave {n} / {total}"),
    "huge_wave": ("一大波僵尸即将来袭！", "A huge wave of zombies is coming!"),
    "final_wave": ("最后一波！全力防守！", "Final wave! Hold the line!"),
    "prep": ("准备防守！", "Get ready!"),
    "shovel": ("铲子", "Shovel"),
    "shovel_desc": ("移除一只大肥鱼", "Remove one fat fish"),
    "score": ("得分 {n}", "Score {n}"),
    "sun": ("阳光", "SUN"),
    "hint_sun": ("阳光不足", "Not enough sun"),
    "hint_cd": ("冷却中", "Cooling down"),
    "hint_occupied": ("这里已经有大肥鱼了", "Tile is occupied"),
}


def text(key: str, lang: str = "zh", **kwargs) -> str:
    zh, en = TEXTS[key]
    raw = zh if lang == "zh" else en
    return raw.format(**kwargs) if kwargs else raw
