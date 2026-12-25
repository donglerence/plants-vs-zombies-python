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

# 泳池关卡：中间两行为水面，其余为草坪
WATER_ROWS = (2, 3)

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
MINE_ARM_TIME = 7.0          # 土豆地雷破土装填时间
MINE_DAMAGE = 1800.0
MINE_RADIUS = CELL_W * 0.95
CHOMP_RANGE = CELL_W * 1.15  # 食人鱼的咬合距离
CHOMP_TIME = 16.0            # 吞下普通僵尸后的消化时间
CHOMP_VS_GIANT = 900.0       # 咬巨人只能造成伤害，吞不下
FIRE_DAMAGE = 1800.0
FOOD_MAX = 3                 # 鱼食最多存几份
FOOD_DROP_CHANCE = 0.09      # 普通僵尸死亡掉鱼食的概率
BOOST_TIME = 6.0             # 鱼食加持时长
BELT_INTERVAL = 4.2          # 传送带出卡间隔
BELT_MAX = 10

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
    belt_weight: int = 0     # 传送带模式里出现的权重（0 表示不出现）


BLOOMS = (
    "clover", "twin", "medic", "gust", "flurry", "drum", "scout", "ivy",
    "velvet", "comet", "acid", "quake", "lance", "hive", "blade", "moss",
    "bubble", "whirl", "coral", "anchor",
)
GARDEN = ("needle", "briar", "frostbell", "ember", "prism", "siphon", "fan", "hammer", "tide", "pearl") + BLOOMS
NIGHT_PLANTS = ("moonbud", "stardust", "dreambell", "glowlamp", "duskfern", "watchvine", "firefly", "eclipse", "starfall")
GARDEN_COLORS = {
    "moonbud": (255, 228, 149),
    "stardust": (163, 244, 237),
    "dreambell": (199, 157, 255),
    "glowlamp": (255, 176, 93),
    "duskfern": (125, 199, 252),
    "watchvine": (128, 208, 152),
    "firefly": (222, 246, 115),
    "eclipse": (242, 133, 175),
    "starfall": (142, 156, 255),
    "clover": (139, 200, 71),
    "twin": (146, 175, 247),
    "medic": (255, 229, 135),
    "gust": (126, 227, 204),
    "flurry": (244, 119, 156),
    "drum": (255, 149, 88),
    "scout": (255, 199, 76),
    "ivy": (135, 191, 101),
    "velvet": (170, 223, 255),
    "comet": (250, 105, 74),
    "acid": (211, 232, 81),
    "quake": (189, 151, 123),
    "lance": (190, 153, 244),
    "hive": (255, 172, 41),
    "blade": (79, 212, 171),
    "moss": (117, 155, 178),
    "bubble": (101, 221, 243),
    "whirl": (99, 145, 235),
    "coral": (255, 135, 120),
    "anchor": (151, 162, 234),
    "needle": (101, 205, 100),
    "briar": (223, 102, 125),
    "frostbell": (102, 218, 250),
    "ember": (255, 128, 54),
    "prism": (176, 136, 253),
    "siphon": (237, 66, 113),
    "fan": (36, 200, 149),
    "hammer": (242, 182, 55),
    "tide": (33, 188, 217),
    "pearl": (239, 162, 244),
}
WATER_PLANTS = ("lilypad", "sparkreed", "bubble", "shellroot", "anchor", "tide", "coral", "pearl", "whirl")
LAND_PLANT_ORDER = (
    "sunflower", "peashooter", "wallnut", "needle", "briar", "mine", "clover", "twin",
    "medic", "gust", "snowpea", "frostbell", "velvet", "repeater", "flurry", "drum",
    "hammer", "moss", "chomper", "ivy", "siphon", "quake", "lance", "acid",
    "cherrybomb", "ember", "comet", "prism", "blade", "jalapeno", "threepeater", "fan",
    "scout", "hive",
)
POOL_CATALOG = LAND_PLANT_ORDER + WATER_PLANTS
NIGHT_CATALOG = LAND_PLANT_ORDER + NIGHT_PLANTS
PLANT_ORDER = POOL_CATALOG + NIGHT_PLANTS

# Keep existing save progress. Two additional land plants per tier, starting at tier zero.
REWARDS = ("mine", "snowpea", "cherrybomb", "repeater", "chomper", "threepeater", "jalapeno")
UNLOCK_STAGE = {key: i for i, key in enumerate(REWARDS, 1)}
UNLOCK_STAGE.update({key: i for i, key in enumerate(GARDEN[:8])})
UNLOCK_STAGE.update({key: i // 2 for i, key in enumerate(BLOOMS) if key not in WATER_PLANTS})

UNLOCK_STAGE.update({
    "lilypad": 15,
    "sparkreed": 15,
    "shellroot": 15,
    "bubble": 16,
    "tide": 18,
    "anchor": 20,
    "pearl": 22,
    "coral": 25,
    "whirl": 28,
    "moonbud": 30,
    "stardust": 30,
    "dreambell": 30,
    "glowlamp": 31,
    "duskfern": 33,
    "watchvine": 35,
    "firefly": 37,
    "eclipse": 39,
    "starfall": 42,
})


def stage_rewards(stage):
    return [key for key, tier in UNLOCK_STAGE.items() if tier == stage]


@dataclass(frozen=True)
class Stage:
    name: str
    waves: int
    prep: int
    focus: str  # Enemy that reinforces later waves


STAGES = (
    # 1–15 常规
    Stage("篱笆初守", 2, 36, "normal"),
    Stage("岔路来客", 3, 34, "normal"),
    Stage("橙帽小队", 4, 33, "cone"),
    Stage("越过篱笆", 5, 32, "pole"),
    Stage("纸上风暴", 5, 31, "paper"),
    Stage("铁桶上阵", 6, 30, "bucket"),
    Stage("撑杆接力", 6, 29, "pole"),
    Stage("街口急报", 7, 28, "paper"),
    Stage("路障方阵", 7, 28, "cone"),
    Stage("铁皮先锋", 8, 27, "bucket"),
    Stage("疾跑小队", 8, 27, "pole"),
    Stage("碎报追击", 9, 26, "paper"),
    Stage("重甲压境", 9, 26, "bucket"),
    Stage("跨栏冲刺", 10, 25, "pole"),
    Stage("庭院巨影", 10, 25, "bucket"),
    # 16–30 泳池
    Stage("初入浅水", 5, 42, "snorkel"),
    Stage("浮板来客", 5, 40, "cone"),
    Stage("水下伏击", 6, 39, "snorkel"),
    Stage("两岸飞跃", 6, 38, "pole"),
    Stage("铁桶渡口", 7, 37, "bucket"),
    Stage("潜流突袭", 7, 36, "snorkel"),
    Stage("岸边急报", 8, 35, "paper"),
    Stage("泳道接力", 8, 34, "pole"),
    Stage("暗礁潮声", 9, 33, "snorkel"),
    Stage("铠甲渡河", 9, 32, "bucket"),
    Stage("水花四溅", 10, 31, "cone"),
    Stage("雨中狂奔", 10, 30, "paper"),
    Stage("深水潜航", 11, 29, "snorkel"),
    Stage("池畔重围", 11, 28, "bucket"),
    Stage("潮汐决战", 12, 28, "snorkel"),
    # 31–45 黑夜
    Stage("月光初照", 6, 42, "normal"),
    Stage("林间夜跑", 6, 40, "pole"),
    Stage("灯下急报", 7, 39, "paper"),
    Stage("星光路障", 7, 38, "cone"),
    Stage("午夜铁骑", 8, 37, "bucket"),
    Stage("翻墙夜客", 8, 36, "pole"),
    Stage("风吹残页", 9, 35, "paper"),
    Stage("微光迷阵", 9, 34, "cone"),
    Stage("流星之夜", 10, 33, "pole"),
    Stage("暮色重甲", 10, 32, "bucket"),
    Stage("残月追击", 10, 31, "paper"),
    Stage("巨影叩门", 11, 30, "bucket"),
    Stage("极夜冲锋", 11, 29, "pole"),
    Stage("破晓之前", 12, 28, "paper"),
    Stage("守到天明", 12, 27, "bucket"),
)
STAGE_WAVES = tuple(stage.waves for stage in STAGES)
CHAPTER_SIZE = 15
NIGHT_TRIAL = 34
MOON_PERIOD = 12


def chapter(stage: int) -> str:
    return ("lawn", "pool", "night")[(stage - 1) // CHAPTER_SIZE]



POOL_RECOMMENDED = ("sunflower", "peashooter", "wallnut", "lilypad", "sparkreed", "shellroot", "snowpea", "cherrybomb")

NIGHT_PICKS = ("moonbud", "stardust", "dreambell", "glowlamp", "eclipse", "starfall", "firefly", "watchvine", "duskfern", "needle", "wallnut", "hammer", "cherrybomb", "frostbell")
ADVENTURE_POOL_PICKS = ("sunflower", "needle", "wallnut", "sparkreed", "shellroot", "lilypad", "coral", "tide", "pearl", "cherrybomb", "hammer")

PLANTS: dict[str, PlantSpec] = {
    "moonbud": PlantSpec(
        "moonbud", "月酿花", "Moon Nectar", "只产阳光。首颗等4秒，之后每8秒产25。",
        "25 sun after 4s, then every 8s. No attack.", cost=50, cooldown=6, hp=660,
        sun_interval=8, sun_amount=25,
    ),
    "stardust": PlantSpec(
        "stardust", "星屑草", "Star Grass", "每0.95秒抛两枚星镖，各打13，射程3格。",
        "Two 13-damage stars within 3 tiles.", cost=0, cooldown=9, hp=520,
        fire_interval=0.95, damage=13,
    ),
    "dreambell": PlantSpec(
        "dreambell", "眠铃兰", "Dream Bells", "每1.8秒鸣铃打36，周围一格打18。每第三击定身。",
        "36 on target, 18 nearby. Every third bell roots.", cost=100, cooldown=7, hp=640,
        fire_interval=1.8, damage=36,
    ),
    "glowlamp": PlantSpec(
        "glowlamp", "夜灯笼", "Lamp Bloom", "照亮九宫格，每1.65秒闪光打44，自身也享受月光加成。",
        "Lights its 3x3 area and flashes for 44 before bonus.", cost=100, cooldown=9, hp=700,
        fire_interval=1.65, damage=44,
    ),
    "duskfern": PlantSpec(
        "duskfern", "暮雾蕨", "Mist Fern", "前方4格持续起雾，每0.5秒打16，减速3秒。",
        "Mist deals 16 every 0.5s and slows for 3s.", cost=125, cooldown=9, hp=560,
        fire_interval=0.5, damage=16,
    ),
    "watchvine": PlantSpec(
        "watchvine", "夜巡藤", "Watch Vine", "每1.1秒扫击前后各一格，每命中一只打44并回血30。",
        "Hits both sides and heals 30 per foe.", cost=150, cooldown=14, hp=2000,
        fire_interval=1.1, damage=44,
    ),
    "firefly": PlantSpec(
        "firefly", "流萤兰", "Glow Orchid", "每1.5秒放出一只萤虫，命中后就近跳转，最多3只各60。",
        "A wisp jumps between 3 foes, 60 per hit.", cost=175, cooldown=10, hp=460,
        fire_interval=1.5, damage=60,
    ),
    "eclipse": PlantSpec(
        "eclipse", "蚀月葵", "Eclipse", "每2秒锁定强敌，分3段打50加当前生命6%，额外上限150。",
        "Three pulses deal 50 plus 6% HP, bonus capped at 150.", cost=175, cooldown=10, hp=520,
        fire_interval=2, damage=50,
    ),
    "starfall": PlantSpec(
        "starfall", "星瀑莲", "Starfall", "每1.9秒标记同行首敌和月光行前敌，0.45秒后落星打76。",
        "Marks ground in own and moonlit lanes. Stars hit after 0.45s.", cost=225, cooldown=12, hp=480,
        fire_interval=1.9, damage=76,
    ),
    "clover": PlantSpec(
        "clover", "追光草", "Sun Clover", "只产阳光。7秒后产两颗，之后每14秒产50。",
        "50 sun after 7s, then every 14s. No attack.", cost=100, cooldown=7, hp=550,
        sun_interval=14, sun_amount=25,
    ),
    "twin": PlantSpec(
        "twin", "双月豆", "Moon Twins", "每秒向前后各打一个目标，各36伤害。",
        "Fires in both directions in its lane.", cost=100, cooldown=6, hp=460,
        fire_interval=1, damage=36, belt_weight=1,
    ),
    "medic": PlantSpec(
        "medic", "蜜药菊", "Honey Medic", "每1.2秒治疗九宫格内一株植物45点，有敌人时另投花粉打36。",
        "Heals 45 even out of combat. Fires pollen for 36.", cost=125, cooldown=9, hp=520,
        fire_interval=1.2, damage=36, belt_weight=1,
    ),
    "gust": PlantSpec(
        "gust", "风车草", "Windmill", "每2秒打52并击退半格，巨人只退八分之一格。",
        "Pushes foes back, less for giants.", cost=125, cooldown=9, hp=500,
        fire_interval=2, damage=52, belt_weight=1,
    ),
    "flurry": PlantSpec(
        "flurry", "连星莓", "Star Berry", "每1.8秒连打三发，每发24。目标倒下后自动换敌。",
        "Three shots retarget after a kill.", cost=125, cooldown=8, hp=450,
        fire_interval=1.8, damage=24, belt_weight=1,
    ),
    "drum": PlantSpec(
        "drum", "战鼓瓜", "Drum Squash", "每1.2秒打40，第三击改为震伤目标周围一格各80。",
        "Every third hit blasts nearby foes for 80.", cost=150, cooldown=9, hp=550,
        fire_interval=1.2, damage=40, belt_weight=1,
    ),
    "scout": PlantSpec(
        "scout", "鹰眼葵", "Hawk Bloom", "每2.2秒从相邻三路中狙击当前生命最高者，打96。",
        "Snipes the healthiest foe in three lanes.", cost=175, cooldown=10, hp=480,
        fire_interval=2.2, damage=96, belt_weight=1,
    ),
    "ivy": PlantSpec(
        "ivy", "缚足藤", "Binding Ivy", "每2.4秒打60，定身0.9秒。巨人只停0.3秒。",
        "Briefly stops movement and bites.", cost=150, cooldown=10, hp=720,
        fire_interval=2.4, damage=60, belt_weight=1,
    ),
    "velvet": PlantSpec(
        "velvet", "雪绒球", "Snow Puff", "每1.2秒打36，目标已减速时额外造成64伤害。",
        "Deals 64 extra damage to slowed targets.", cost=125, cooldown=8, hp=480,
        fire_interval=1.2, damage=36, belt_weight=1,
    ),
    "comet": PlantSpec(
        "comet", "彗尾椒", "Comet Chili", "每1.9秒打同行最远者90，同时灼伤最近的另一只45。",
        "Hits the last foe for 90 and first for 45.", cost=150, cooldown=8, hp=480,
        fire_interval=1.9, damage=90, belt_weight=1,
    ),
    "acid": PlantSpec(
        "acid", "酸浆草", "Sour Lantern", "每1.4秒打36，标记3秒。后续受到的伤害增加25%。",
        "Marks a foe for 25% more damage for 3s.", cost=150, cooldown=10, hp=550,
        fire_interval=1.4, damage=36, belt_weight=1,
    ),
    "quake": PlantSpec(
        "quake", "震地芋", "Quake Taro", "每1.6秒震击自身九宫格，各打56并减速3秒。",
        "Slows and hits all foes in a 3 by 3 area.", cost=175, cooldown=13, hp=1900,
        fire_interval=1.6, damage=56, belt_weight=1,
    ),
    "lance": PlantSpec(
        "lance", "长矛兰", "Lance Orchid", "每1.1秒打30，连续刺同一只每次多15，最高90。",
        "Focus fire ramps from 30 to 90 damage.", cost=175, cooldown=9, hp=490,
        fire_interval=1.1, damage=30, belt_weight=1,
    ),
    "hive": PlantSpec(
        "hive", "蜂巢果", "Honey Hive", "每1.4秒追击三路血最少者。打48，目标半血以下打96。",
        "Hunts weak foes, doubles below half HP.", cost=150, cooldown=8, hp=490,
        fire_interval=1.4, damage=48, belt_weight=1,
    ),
    "blade": PlantSpec(
        "blade", "回旋叶", "Boom Leaf", "每2.6秒穿透同行前方，0.45秒后返回，两次各42。",
        "Pierces the lane twice, 0.45s apart.", cost=200, cooldown=12, hp=550,
        fire_interval=2.6, damage=42, belt_weight=1,
    ),
    "moss": PlantSpec(
        "moss", "铁甲苔", "Iron Moss", "每秒重击近敌40。自身生命低于一半时改为100。",
        "Close hits rise to 100 below half HP.", cost=150, cooldown=15, hp=2600,
        fire_interval=1, damage=40, belt_weight=1,
    ),
    "bubble": PlantSpec(
        "bubble", "泡泡莲", "Bubble Lily", "每1.2秒打40，强制潜水目标浮出水面3秒。",
        "Surfaces divers for 3s on hit.", cost=100, cooldown=7, hp=550,
        fire_interval=1.2, damage=40, belt_weight=0,
    ),
    "whirl": PlantSpec(
        "whirl", "漩涡藻", "Whirlpool", "每2秒打65，波及两条水路一格内目标并向中心聚拢。",
        "Pulls nearby swimmers into a cluster.", cost=175, cooldown=10, hp=620,
        fire_interval=2, damage=65, belt_weight=0,
    ),
    "coral": PlantSpec(
        "coral", "珊瑚弓", "Coral Bow", "每1.4秒向两条水路各射一箭，每箭48，潜水时翻倍。",
        "Each water lane takes a hit, double to divers.", cost=150, cooldown=9, hp=600,
        fire_interval=1.4, damage=48, belt_weight=0,
    ),
    "anchor": PlantSpec(
        "anchor", "铁锚藕", "Anchor Root", "每1.4秒横扫同行近敌55，每第三击定身1.5秒。",
        "Sweeps nearby swimmers, roots every third hit.", cost=125, cooldown=13, hp=2200,
        fire_interval=1.4, damage=55, belt_weight=0,
    ),
    "needle": PlantSpec(
        "needle", "飞针松", "Pin Pine", "每 0.4 秒速射一针，造成 16 点伤害",
        "Rapid fire, 16 damage every 0.4 s", cost=75, cooldown=5, hp=350,
        fire_interval=0.4, damage=16, belt_weight=1,
    ),
    "briar": PlantSpec(
        "briar", "荆棘球", "Briar Orb", "扎伤身前一格内所有敌人，每次 40 点",
        "Hits all enemies within one tile for 40", cost=75, cooldown=10, hp=1600,
        fire_interval=1, damage=40, belt_weight=1,
    ),
    "frostbell": PlantSpec(
        "frostbell", "霜铃花", "Frost Bell", "冰铃对前两名敌人造成 32 点伤害并减速",
        "Chills the first two enemies for 32 each", cost=125, cooldown=8, hp=350,
        fire_interval=1.3, damage=32, belt_weight=1,
    ),
    "ember": PlantSpec(
        "ember", "火星果", "Ember Fruit", "爆裂果实对目标及其相邻一格造成 65 点伤害",
        "Blasts the target and nearby foes for 65", cost=150, cooldown=9, hp=400,
        fire_interval=1.8, damage=65, belt_weight=1,
    ),
    "prism": PlantSpec(
        "prism", "虹晶兰", "Prism Orchid", "棱光贯穿同行前方全部目标，每次 38 点",
        "Pierces the whole lane for 38 damage", cost=175, cooldown=10, hp=375,
        fire_interval=1.4, damage=38, belt_weight=1,
    ),
    "siphon": PlantSpec(
        "siphon", "红心藤", "Heart Vine", "吸取 42 点生命，每次命中回复自身 20 点",
        "Deals 42 and restores 20 HP per hit", cost=125, cooldown=8, hp=650,
        fire_interval=1, damage=42, belt_weight=1,
    ),
    "fan": PlantSpec(
        "fan", "扇羽竹", "Fan Bamboo", "同时攻击本行和上下两行各一个目标，造成 35 点伤害",
        "Hits one foe in each of three lanes for 35", cost=200, cooldown=10, hp=400,
        fire_interval=1.2, damage=35, belt_weight=1,
    ),
    "hammer": PlantSpec(
        "hammer", "金锤葵", "Hammer Bloom", "重击 85 点，击中带护甲的目标伤害翻倍",
        "Slams for 85, double against armor", cost=175, cooldown=10, hp=500,
        fire_interval=2, damage=85, belt_weight=1,
    ),
    "tide": PlantSpec(
        "tide", "潮汐藻", "Tide Moss", "水面直种，两条水路各打 36 点并减速，可打潜水目标",
        "Slows one swimmer per water lane for 36, including divers", cost=125, cooldown=7, hp=450,
        fire_interval=1.2, damage=36, belt_weight=0,
    ),
    "pearl": PlantSpec(
        "pearl", "珍珠莲", "Pearl Lotus", "水面直种，珍珠弹跳攻击最多三个水路目标，每次 55 点",
        "Bounces to three swimmers for 55 each, including divers", cost=150, cooldown=8, hp=450,
        fire_interval=1.4, damage=55, belt_weight=0,
    ),
    "sunflower": PlantSpec(
        "sunflower", "向日葵", "Sunflower", "只产阳光。首颗等5.5秒，之后每10秒产25。", "25 sun after 5.5s, then every 10s. No attack.",
        cost=50, cooldown=7.0, hp=300, sun_interval=10.0, sun_amount=25,
    ),
    "peashooter": PlantSpec(
        "peashooter", "豌豆射手", "Peashooter", "向本行僵尸发射豌豆", "Shoots peas at attacking zombies",
        cost=100, cooldown=7.0, hp=300, fire_interval=1.4, damage=20, belt_weight=5,
    ),
    "wallnut": PlantSpec(
        "wallnut", "坚果墙", "Wall-nut", "拥有坚硬外壳，阻挡僵尸前进", "Hard outer shell blocks zombies",
        cost=50, cooldown=20.0, hp=4000, belt_weight=4,
    ),
    "snowpea": PlantSpec(
        "snowpea", "寒冰射手", "Snow Pea", "发射寒冰豌豆，造成伤害并减速", "Fires frozen peas that slow zombies",
        cost=175, cooldown=8.0, hp=300, fire_interval=1.5, damage=20, belt_weight=3,
    ),
    "repeater": PlantSpec(
        "repeater", "双发射手", "Repeater", "每次连续发射两颗豌豆", "Fires two peas at a time",
        cost=200, cooldown=8.0, hp=300, fire_interval=1.5, damage=20, burst=2, belt_weight=2,
    ),
    "cherrybomb": PlantSpec(
        "cherrybomb", "樱桃炸弹", "Cherry Bomb", "引爆周围区域内的所有僵尸", "Blows up all zombies in an area",
        cost=150, cooldown=35.0, hp=300, belt_weight=3,
    ),
    "mine": PlantSpec(
        "mine", "土豆地雷", "Potato Mine", "破土后一碰即炸，清空上下左右一格内所有僵尸", "Arms itself, then clears zombies within 1 tile around",
        cost=25, cooldown=20.0, hp=300, belt_weight=4,
    ),
    "chomper": PlantSpec(
        "chomper", "大嘴花", "Chomper", "一口吞下整只僵尸，咀嚼时脆弱", "Devours a zombie whole, vulnerable while chewing",
        cost=150, cooldown=8.0, hp=300, belt_weight=2,
    ),
    "threepeater": PlantSpec(
        "threepeater", "三线射手", "Threepeater", "同时在三条路线上发射豌豆", "Shoots peas across three lanes",
        cost=325, cooldown=8.0, hp=300, fire_interval=1.5, damage=20, belt_weight=1,
    ),
    "jalapeno": PlantSpec(
        "jalapeno", "火爆辣椒", "Jalapeno", "化作烈焰摧毁整条路线上的僵尸", "Destroys an entire lane of zombies",
        cost=125, cooldown=35.0, hp=300, belt_weight=3,
    ),
    "sparkreed": PlantSpec(
        "sparkreed", "电光芦苇", "Spark Reed", "直接种在水面，电击前方最近的敌人，包括潜水目标",
        "Plant on water to zap the nearest enemy ahead, even underwater",
        cost=100, cooldown=6, hp=400, fire_interval=1, damage=50,
    ),
    "shellroot": PlantSpec(
        "shellroot", "贝壳藻", "Shellroot", "水面直种，挡住敌人并每秒反击近身目标",
        "Blocks enemies and hits nearby swimmers every second",
        cost=50, cooldown=16, hp=3200, fire_interval=1, damage=25,
    ),
    "lilypad": PlantSpec(
        "lilypad", "睡莲", "Lily Pad", "只能种在泳池水面，用来承托其它植物", "Floats on pool water to support other plants",
        cost=25, cooldown=7.5, hp=300,
    ),
}


PLANT_ROLES = {
    "sunflower": "纯生产", "clover": "纯生产", "moonbud": "纯生产",
    "stardust": "连发", "repeater": "连发", "flurry": "连发",
    "dreambell": "范围控制", "frostbell": "范围控制", "quake": "范围控制",
    "glowlamp": "补光闪击",
    "duskfern": "持续减速",
    "watchvine": "近战回血",
    "firefly": "跳转", "pearl": "跳转",
    "eclipse": "重甲克星", "hammer": "重甲克星",
    "starfall": "定点轰击", "ember": "定点轰击",
    "wallnut": "防御",
    "lilypad": "承托",
    "medic": "治疗",
    "peashooter": "直射",
    "snowpea": "冰冻", "velvet": "冰冻",
    "threepeater": "三路", "fan": "三路",
    "cherrybomb": "爆破", "mine": "爆破", "jalapeno": "爆破",
    "chomper": "吞噬",
    "needle": "速射",
    "briar": "近战", "moss": "近战", "shellroot": "近战",
    "prism": "穿透", "blade": "穿透",
    "siphon": "吸血",
    "gust": "击退",
    "twin": "前后夹击", "comet": "前后夹击",
    "drum": "震荡",
    "scout": "狙击", "hive": "狙击",
    "ivy": "定身", "anchor": "定身",
    "acid": "破防",
    "lance": "连刺",
    "bubble": "破潜",
    "whirl": "聚怪",
    "coral": "猎潜", "sparkreed": "猎潜",
    "tide": "双路减速",
}

# 技能、布阵建议、能量豆效果
GUIDE = {
    "moonbud": ["4秒后产25阳光，之后每8秒\n产25。只负责生产。", "后排种两株，前面放星屑草。", "立即产75阳光，不打断生产。"],
    "stardust": ["每0.95秒连发两枚星镖，各打13。\n第一枚击杀后会重新瞄准。", "免费种在前排，射程只有3格。", "6秒三倍攻速，齐射同行前方。"],
    "dreambell": ["每1.8秒鸣铃打36，周围一格打18。\n第三击定身1.2秒，巨人减半。", "瞄准同行前敌，铃声能波及邻行。", "下次鸣铃定身，6秒三倍攻速。"],
    "glowlamp": ["照亮九宫格，每1.65秒闪光\n打44，自身也享受月光加成。", "放在中排，能打身后和两侧。\n多盏灯的加成不叠加。", "6秒全场补光，自身三倍攻速。"],
    "duskfern": ["前方4格起雾，每0.5秒打16，\n减速3秒。新来敌人也会受伤。", "种在中段，配合雪绒球追击。", "6秒三倍频率，雾区覆盖整行前方。"],
    "watchvine": ["每1.1秒扫击前后各一格，\n每命中一只打44并回血30。", "摆在前排，能回头打越过的敌人。", "回复800生命，6秒三倍攻速。"],
    "firefly": ["每1.5秒放出萤虫，命中后跳转。\n最多打3只，每只60。", "同行起飞，相距1.5格内可跨行。", "6秒三倍攻速，可连击6只。"],
    "eclipse": ["锁定同行血量最高者，每2秒\n分3段打50加当前生命6%。", "额外伤害最多150，优先打巨人。", "6秒三倍攻速，同时锁定两只。"],
    "starfall": ["每1.9秒标记首敌和月光行前敌。\n0.45秒后落星，附近各受76。", "命中落点同行约半格内的敌人。\n落点重叠只打一次，搭配减速。", "6秒三倍攻速，额外覆盖自身行。"],
    "clover": ["7秒后产两颗阳光，以后每14秒\n再产两颗，共50。不攻击。", "单格产量高，适合后排空位少时。", "立即产100阳光，不打断生产。"],
    "twin": ["每秒向前后各打一个目标，\n各36伤害。", "种在中段，回头打漏网敌人。", "立即刷新，6秒内三倍攻速。"],
    "medic": ["每1.2秒治疗九宫格内一株45点，\n有敌人时另投花粉打36。", "优先治疗生命比例最低的植物。", "九宫格内各回复200，\n6秒三倍攻速。"],
    "gust": ["每2秒打52并击退半格，\n巨人只退八分之一格。", "配合后排延长射击时间。", "全行击退，巨人少退，\n6秒内三倍攻速。"],
    "flurry": ["每1.8秒连打三发，每发24。\n目标倒下后自动换敌。", "适合连续清理残血敌人。", "立即刷新，6秒内三倍攻速。"],
    "drum": ["每1.2秒打40，第三击改为\n震伤目标周围一格各80。", "放在中间行，让鼓声波及两侧。", "下次必定震击，\n6秒内三倍攻速。"],
    "scout": ["每2.2秒从相邻三路中\n狙击当前生命最高者，打96。", "放在中路，优先消耗大怪。", "立即刷新，6秒内三倍攻速。"],
    "ivy": ["每2.4秒打60，定身0.9秒。\n巨人只停0.3秒。", "放在防线前，打断移动和啃咬。", "同行定身2秒，巨人1秒，\n6秒内三倍攻速。"],
    "velvet": ["每1.2秒打36，目标已减速\n时额外造成64伤害。", "和寒冰射手、霜铃花搭配。", "同行减速6秒，\n6秒内三倍攻速。"],
    "comet": ["每1.9秒打同行最远者90，\n同时灼伤最近的另一只45。", "前后夹击长队，削弱后援。", "立即刷新，6秒内三倍攻速。"],
    "acid": ["每1.4秒打36，标记3秒。\n后续受到的伤害增加25%。", "配合速射，标记可刷新不叠加。", "同行标记6秒，\n6秒内三倍攻速。"],
    "quake": ["每1.6秒震击自身九宫格，\n各打56并减速3秒。", "种在路口，能打身后的敌人。", "自身回复1000生命，\n6秒内三倍攻速。"],
    "lance": ["每1.1秒打30，连续刺同一只\n每次多15，最高90。", "盯住重甲，换目标会重置。", "立即刷新，6秒内三倍攻速。"],
    "hive": ["每1.4秒追击三路血最少者。\n打48，目标半血以下打96。", "搭配鹰眼葵，负责收尾。", "立即刷新，6秒内三倍攻速。"],
    "blade": ["每2.6秒穿透同行前方，\n0.45秒后返回，两次各42。", "对成排目标有效，回程能补刀。", "立即刷新，6秒内三倍攻速。"],
    "moss": ["每秒重击近敌40。自身生命\n低于一半时改为100。", "站在最前面，残血时反击更强。", "自身回复1000生命，\n6秒内三倍攻速。"],
    "bubble": ["每1.2秒打40，强制潜水目标\n浮出水面3秒。", "水面直种，让陆生射手也能打。", "双水路破潜6秒，\n6秒内三倍攻速。"],
    "whirl": ["每2秒打65，波及两条水路\n一格内目标并向中心聚拢。", "水面直种，配合范围攻击。", "立即刷新，6秒内三倍攻速。"],
    "coral": ["每1.4秒向两条水路各射一箭，\n每箭48，潜水时翻倍。", "水面直种，优先猎潜。", "立即刷新，6秒内三倍攻速。"],
    "anchor": ["每1.4秒横扫同行近敌55，\n每第三击定身1.5秒。", "水面直种，挡住成群的泳客。", "下次必定定身，\n6秒内三倍攻速。"],
    "sunflower": ["5.5秒后产25阳光，之后每10秒\n产25。只负责生产。", "后排种植，前方搭配射手。", "立即产75阳光，不打断生产。"],
    "peashooter": ["每1.4秒发射一颗豌豆，\n单发20伤害。", "放在后排，守住一条直线。", "6秒内攻击速度提升至3倍。"],
    "wallnut": ["用高生命值挡住敌人，不攻击。", "放在射手前方，注意撑杆跳。", "恢复至150%生命。"],
    "needle": ["每0.4秒射出一针，\n造成16伤害。", "开局放在后排，快速打单体。", "6秒内攻击速度提升至3倍。"],
    "briar": ["每秒刺伤前方一格内所有敌人，\n各40伤害。", "种在前排，配合减速留住敌人。", "6秒内攻击速度提升至3倍。"],
    "mine": ["埋下7秒后生效，\n接触时炸伤附近敌人1800点。", "提前埋在行进路线上，\n避免贴脸种。", "立即武装，已武装则添一颗雷。"],
    "snowpea": ["每1.5秒打出20伤害，减速3秒。", "放在后排，为同行射手争取时间。", "6秒内攻击速度提升至3倍。"],
    "frostbell": ["每1.3秒打击同行前两个目标，\n各32伤害并减速。", "放在长直道，控制成队敌人。", "6秒内攻击速度提升至3倍。"],
    "repeater": ["每1.5秒连射两发，\n每发20伤害。", "放在坚果后面，集中火力破甲。", "6秒内攻击速度提升至3倍。"],
    "hammer": ["每2秒重击85点，\n打未破的路障和铁桶时翻倍。", "放在重甲敌人多的路线后方。", "6秒内攻击速度提升至3倍。"],
    "chomper": ["吞掉近敌后消化16秒。\n对巨人改为重咬900点。", "前排单挑，后面配射手补伤害。", "结束消化，向前连咬最多3只。"],
    "siphon": ["每秒造成42伤害，\n命中后自身回复20点生命。", "放在中前排，持续攻击能自愈。", "6秒内攻击速度提升至3倍。"],
    "cherrybomb": ["1.1秒后爆炸，\n周围敌人受到1800伤害。", "一次性使用，种在敌群中心。", "立即引爆。"],
    "ember": ["每1.8秒爆裂，\n目标及周围一格各受65伤害。", "瞄准密集队伍，兼顾相邻路线。", "6秒内攻击速度提升至3倍。"],
    "prism": ["每1.4秒贯穿同行前方全部目标，\n各38伤害。", "放在最后排，整条路都能打。", "6秒内攻击速度提升至3倍。"],
    "jalapeno": ["0.9秒后火焰扫过整行，\n造成1800伤害。", "一次性使用，\n可救已被突破的路线。", "立即点燃整行。"],
    "threepeater": ["每1.5秒向三路各射一发，\n每发20伤害。", "避开边路，尽量让三路都能开火。", "6秒内攻击速度提升至3倍。"],
    "fan": ["每1.2秒攻击三路，\n每路命中一人，造成35伤害。", "中间行后排最合适，覆盖三路。", "6秒内攻击速度提升至3倍。"],
    "lilypad": ["在水面承托一株陆生植物，\n自身不攻击。", "先种睡莲，再在同格放陆生植物。", "为同行所有空水面铺满睡莲。"],
    "sparkreed": ["每秒电击同行最近目标50点，\n能击中潜水敌人。", "直接种在水路后排，\n前方放贝壳藻。", "6秒内攻击速度提升至3倍。"],
    "shellroot": ["阻挡水路敌人，\n每秒反击近敌25点。", "直接种在水路前排，\n逼潜水敌人上浮。", "恢复至150%生命。"],
    "tide": ["每1.2秒攻击两条水路，\n每路一人，36伤害并减速。", "直接种在水路后排，\n可打潜水目标。", "6秒内攻击速度提升至3倍。"],
    "pearl": ["每1.4秒弹跳攻击最多3个目标，\n各55伤害。", "直接种在水面，\n优先本行，可打潜水目标。", "6秒内攻击速度提升至3倍。"],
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
    rage_below: float = 0.0    # 血量低于它就暴怒（读报僵尸报纸被打烂）
    rage_speed: float = 1.0
    jumper: bool = False       # 撑杆跳
    run_speed: float = 0.0
    smash: float = 0.0         # >0 表示每次攻击一次性砸下的伤害（巨人）
    smash_interval: float = 1.6
    diver: bool = False        # 潜水僵尸：水面下潜行，浮出啃食时豌豆可命中


ZOMBIES: dict[str, ZombieSpec] = {
    "normal": ZombieSpec("normal", "普通僵尸", "Zombie", hp=200, speed=20.0),
    "cone": ZombieSpec("cone", "路障僵尸", "Conehead Zombie", hp=350, speed=20.0, score=15),
    "bucket": ZombieSpec("bucket", "铁桶僵尸", "Buckethead Zombie", hp=550, speed=18.0, score=20),
    "flag": ZombieSpec("flag", "旗帜僵尸", "Flag Zombie", hp=220, speed=26.0, score=15),
    "pole": ZombieSpec("pole", "撑杆僵尸", "Pole Vaulting Zombie", hp=340, speed=20.0, score=25,
                       jumper=True, run_speed=44.0),
    "paper": ZombieSpec("paper", "读报僵尸", "Newspaper Zombie", hp=360, speed=19.0, score=25,
                        rage_below=210.0, rage_speed=2.5),
    "giant": ZombieSpec("giant", "巨人僵尸", "Gargantuar", hp=3000, speed=13.0, score=150,
                        smash=1100.0, smash_interval=1.7),
    "snorkel": ZombieSpec("snorkel", "潜水僵尸", "Snorkel Zombie", hp=280, speed=24.0, score=30,
                          diver=True),
}


# ---------------- 文案 ----------------
# 中文 / English，若系统缺少中文字体会自动使用英文
TEXTS: dict[str, tuple[str, str]] = {
    "title": ("植物大战僵尸", "PLANTS vs. ZOMBIES"),
    "subtitle": ("庭院 · 泳池 · 月夜  /  45 关冒险", "Lawn · Pool · Night / 45 stages"),
    "start": ("开始游戏", "START GAME"),
    "menu_hint": ("守卫前院与泳池，绝不能让僵尸闯进家门！", "Defend the lawn and pool — don't let the zombies eat your brains!"),
    "ctrl1": ("点击收集阳光 · 选卡种植物 · 右键取消", "Click sun · pick card · plant on lawn"),
    "ctrl2": ("空格 暂停  F 能量豆  R 重开  M 静音  Q 菜单", "SPACE pause  F food  R restart  M mute  Q menu"),
    "paused": ("游戏暂停", "GAME PAUSED"),
    "resume": ("按 空格 继续战斗", "Press SPACE to resume"),
    "victory": ("关卡胜利！", "VICTORY!"),
    "victory_sub": ("你成功守住了庭院，僵尸大军溃不成军！", "You defended the house. The zombies have been repelled!"),
    "defeat": ("僵尸吃掉了你的脑子！", "THE ZOMBIES ATE YOUR BRAINS!"),
    "defeat_sub": ("防线失守了，重整旗鼓再来一局吧。", "NOOOOOO! Regroup and try again."),
    "restart": ("再玩一次", "TRY AGAIN"),
    "wave": ("第 {n} / {total} 波", "Wave {n} / {total}"),
    "huge_wave": ("一大波僵尸正在接近！", "A HUGE WAVE OF ZOMBIES IS APPROACHING!"),
    "final_wave": ("最后一波！死守防线！", "FINAL WAVE! HOLD THE LINE!"),
    "prep": ("准备种植植物！", "Ready... Set... PLANT!"),
    "shovel": ("铁铲", "Shovel"),
    "shovel_desc": ("铲除一株已种下的植物", "Dig up a plant to clear a tile"),
    "score": ("得分 {n}", "Score {n}"),
    "sun": ("阳光", "SUN"),
    "hint_sun": ("阳光不足！", "Not enough sun!"),
    "hint_cd": ("种子还在装填冷却中", "Seed packet is recharging"),
    "hint_occupied": ("这格已经种了植物", "This tile is occupied"),
    "hint_lily_only": ("水生植物只能种在泳池水面上", "Aquatic plants can only be planted on pool water"),
    "hint_need_lily": ("水面上需要先种睡莲", "Plant a Lily Pad on the water first"),
    "mode_adventure": ("冒险模式", "ADVENTURE"),
    "mode_endless": ("无尽生存", "SURVIVAL: ENDLESS"),
    "mode_conveyor": ("传送带关卡", "CONVEYOR-BELT"),
    "mode_night": ("黑夜试炼", "NIGHT TRIAL"),
    "night_prep": ("黑夜没有天降阳光，月光行的夜生植物伤害提升50%", "Plant Moon Nectar. No falling sun. Moonlit night plants deal +50% damage."),
    "mode_pool": ("泳池关卡", "POOL PARTY"),
    "mode_adventure_desc": ("45 关三章冒险\n闯关解锁植物", "45 stages\nUnlock seeds"),
    "mode_endless_desc": ("尸潮逐波强化\n挑战最高纪录", "Relentless waves\nBeat your best record"),
    "mode_conveyor_desc": ("无需阳光\n传送带随机发卡", "No sun needed\nRandom seed packets"),
    "mode_pool_desc": ("后院泳池挑战\n睡莲渡水 · 潜水僵尸", "Backyard pool\nLily Pads · Snorkel Zombies"),
    "pool_prep": ("芦苇远程电击，贝壳藻近身反击，睡莲承托植物", "Spark Reeds hit divers. Shellroots fight back!"),
    "snorkel_wave": ("潜水来袭！用电光芦苇，或等它浮出水面", "Use Spark Reeds or wait for divers to surface"),
    "best": ("最高纪录：第 {wave} 波 · {score} 分", "Best: Wave {wave} · {score} pts"),
    "wave_endless": ("无尽 · 第 {n} 波", "Endless · Wave {n}"),
    "food": ("能量豆", "PLANT FOOD"),
    "food_desc": ("喂给任意植物，激发潜能大招", "Feed any plant to unleash its superpower"),
    "hint_food": ("点击一株植物喂食能量豆", "Click a plant to use Plant Food"),
    "hint_nofood": ("还没有能量豆", "No Plant Food available"),
    "hint_food_full": ("能量豆已满，请先使用！", "Plant Food is full!"),
    "prep_cd": ("准备阶段 · {s}s", "Prep · {s}s"),
    "ctrl3": ("F 能量豆    Q 返回菜单", "F Plant Food    Q Menu"),
    "to_menu": ("返回主菜单", "MAIN MENU"),
    "menu_btn": ("菜单", "MENU"),
    "resume_btn": ("继续游戏", "RESUME"),
    "survived": ("你在尸潮中坚守了 {n} 波", "You survived {n} waves of zombies"),
    "new_best": ("刷新最高纪录！", "NEW SURVIVAL RECORD!"),
    "gargantuar": ("警告：伽刚特尔巨人来袭！", "WARNING: Gargantuar approaching!"),
    "belt_hint": ("传送带已启动！拾取卡包部署防线！", "Conveyor running! Grab seed packets and plant!"),
}


def text(key: str, lang: str = "zh", **kwargs) -> str:
    zh, en = TEXTS[key]
    raw = zh if lang == "zh" else en
    return raw.format(**kwargs) if kwargs else raw

FOOD_EN = {
    "moonbud": "Instantly produces 75 sun.",
    "stardust": "All targets ahead, triple speed for 6s.",
    "dreambell": "Root next hit, triple speed for 6s.",
    "glowlamp": "Light all rows and triple speed for 6s.",
    "duskfern": "Full lane and triple speed for 6s.",
    "watchvine": "Heal 800 and triple speed for 6s.",
    "firefly": "Six targets and triple speed for 6s.",
    "eclipse": "Two targets and triple speed for 6s.",
    "starfall": "Also sweeps own lane at triple speed for 6s.",
    "clover": "Instantly produces 100 sun.",
    "medic": "Heals nearby plants for 200. Triple rate for 6s.",
    "drum": "Next shot blasts. Triple rate for 6s.",
    "anchor": "Next sweep roots. Triple rate for 6s.",
    "moss": "Heals itself for 1000. Triple rate for 6s.",
    "quake": "Heals itself for 1000. Triple rate for 6s.",
    "ivy": "Roots lane for 2s, giants for 1s. Triple rate for 6s.",
    "velvet": "Slows lane for 6s. Triple rate for 6s.",
    "acid": "Marks lane for 6s. Triple rate for 6s.",
    "bubble": "Surfaces all divers for 6s. Triple rate for 6s.",
    "gust": "Pushes back the entire lane. Triple rate for 6s.",
    "sunflower": "Produces three extra suns.",
    "wallnut": "Restores health to 150%.",
    "shellroot": "Restores health to 150%.",
    "cherrybomb": "Detonates immediately.",
    "jalapeno": "Ignites the lane immediately.",
    "mine": "Arms now or plants a second armed mine.",
    "chomper": "Finishes chewing and bites up to three foes.",
    "lilypad": "Fills empty water tiles in this lane.",
}
