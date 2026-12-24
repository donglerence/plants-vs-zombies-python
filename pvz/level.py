"""波次与关卡进度管理：冒险、泳池、黑夜、无尽与传送带共用同一个波次管理器。"""

from __future__ import annotations

import random

from . import assets, config as C

PREP_TIME = 14.0        # 第一波前的准备时间
CONVEYOR_PREP_TIME = 6.0  # 传送带模式开局无需攒阳光，准备时间更短
REST_TIME = 8.0         # 两波之间的间隔
SPAWN_INTERVAL = 2.4    # 普通波次里僵尸的出没间隔
FLAG_SPAWN_INTERVAL = 1.1  # 大波僵尸的出没间隔

MODES = ("adventure", "endless", "conveyor", "pool", "night")

# 冒险模式：12 波，第 5、9、11、12 波是带旗帜的大波
ADVENTURE_WAVES = [
    {"zombies": ["normal"]},
    {"zombies": ["normal"] * 2},
    {"zombies": ["normal"] * 3},
    {"zombies": ["normal"] * 3 + ["cone"]},
    {"zombies": ["normal"] * 3 + ["cone", "flag"], "flag": True},
    {"zombies": ["normal"] * 3 + ["cone"] * 2 + ["pole"]},
    {"zombies": ["normal"] * 2 + ["paper"] * 2 + ["bucket"] + ["cone"] * 2},
    {"zombies": ["normal"] * 4 + ["pole"] * 3 + ["bucket"] * 2},
    {"zombies": ["paper"] * 3 + ["bucket"] * 3 + ["pole"] * 3 + ["flag"], "flag": True},
    {"zombies": ["cone"] * 3 + ["bucket"] * 4 + ["paper"] * 3 + ["pole"] * 2},
    {"zombies": ["normal"] * 6 + ["cone"] * 3 + ["pole"] * 3 + ["paper"] * 3 + ["giant"] + ["flag"],
     "flag": True},
    {"zombies": ["giant"] * 2 + ["bucket"] * 4 + ["paper"] * 4 + ["pole"] * 4 + ["cone"] * 4
     + ["normal"] * 6 + ["flag"], "flag": True},
]
WAVES = ADVENTURE_WAVES
ADVENTURE_GAPS = (8, 6, 5, 4.4, 3.8, 3.3, 3, 2.6, 2.3, 2, 1.65, 1.4)


def adventure_wave(stage: int, index: int, base: dict) -> dict:
    """Keep a gentle opening, then mix in each stage's featured enemy."""
    spec = C.STAGES[stage - 1]
    chapter, local = divmod(stage - 1, C.CHAPTER_SIZE)
    zombies = list(base["zombies"])
    final = index == spec.waves - 1
    if index == 0:
        if stage >= 3:
            zombies.append("normal")
    else:
        zombies.append("cone" if index >= 2 or stage >= 5 else "normal")
        if index >= 2 and stage >= 3:
            zombies.append(spec.focus)
        if index >= 3 and (chapter or local >= 4):
            zombies.append("pole" if index % 2 == 0 else "cone")
        if index >= 3 and local >= 6:
            zombies.append("bucket" if index % 2 else "paper")
        if chapter == 1:
            zombies += ["snorkel"] * (1 + int(index >= 4) + int(index >= 7))
        if chapter == 2 and index >= 2:
            zombies.append("paper" if index % 2 else "bucket")
        if final:
            # Consecutive stages with the same wave count get a larger finale.
            repeats = sum(C.STAGES[stage - 1 - n].waves == spec.waves for n in (1, 2) if n <= local)
            zombies += [spec.focus] * (2 * repeats)
        if final and stage % 5 == 0 and "flag" not in zombies:
            zombies.append("flag")
        if final and stage % C.CHAPTER_SIZE == 0:
            zombies += ["giant"] * (1 + int(stage == len(C.STAGES)))
    # The first two waves are staggered even at the end of a chapter.
    limit = min(len(zombies), 10, 1 + index + min(3, (stage - 1) // 2))
    gap = max(1.15, ADVENTURE_GAPS[index] * (1 - 0.012 * min(stage - 1, 14) - 0.006 * max(0, stage - 15)))
    return {"zombies": zombies, "flag": "flag" in zombies, "limit": limit, "gap": gap}


# 泳池关卡：10 波后院泳池攻防，潜水僵尸会从水面下潜行接近
POOL_WAVES = [
    {"zombies": ["normal"], "limit": 1, "gap": 10},
    {"zombies": ["normal", "snorkel"], "limit": 1, "gap": 9},
    {"zombies": ["normal", "cone", "snorkel"], "limit": 2, "gap": 8},
    {"zombies": ["normal", "cone", "pole", "snorkel"], "limit": 2, "gap": 7},
    {"zombies": ["normal", "cone", "snorkel", "snorkel", "flag"], "flag": True, "limit": 3, "gap": 6},
    {"zombies": ["paper"] * 2 + ["bucket"] * 3 + ["snorkel"] * 3, "limit": 4, "gap": 4},
    {"zombies": ["pole"] * 3 + ["paper"] * 2 + ["cone"] * 3 + ["snorkel"] * 3, "limit": 5, "gap": 3.5},
    {"zombies": ["bucket"] * 3 + ["paper"] * 2 + ["snorkel"] * 3 + ["giant"] + ["flag"], "flag": True},
    {"zombies": ["giant"] + ["bucket"] * 3 + ["pole"] * 3 + ["snorkel"] * 4 + ["cone"] * 3},
    {"zombies": ["giant"] * 2 + ["bucket"] * 4 + ["paper"] * 3 + ["snorkel"] * 5 + ["pole"] * 3
     + ["normal"] * 5 + ["flag"], "flag": True},
]

# 传送带模式：没有阳光，波次略短一些，但僵尸更密
CONVEYOR_WAVES = [
    {"zombies": ["normal"] * 3},
    {"zombies": ["normal"] * 3 + ["cone"] * 2},
    {"zombies": ["normal"] * 2 + ["cone"] * 2 + ["pole"] * 2},
    {"zombies": ["paper"] * 2 + ["cone"] * 3 + ["flag"], "flag": True},
    {"zombies": ["bucket"] * 3 + ["pole"] * 3 + ["normal"] * 2},
    {"zombies": ["paper"] * 3 + ["bucket"] * 3 + ["cone"] * 3},
    {"zombies": ["giant"] + ["pole"] * 3 + ["cone"] * 3 + ["normal"] * 3 + ["flag"], "flag": True},
    {"zombies": ["giant"] * 2 + ["bucket"] * 4 + ["paper"] * 3 + ["pole"] * 3 + ["normal"] * 4
     + ["flag"], "flag": True},
]


def endless_wave(index: int) -> dict:
    """无尽模式：按波数生成僵尸，越往后越多、越硬。"""
    n = index
    pool: list[tuple[str, int]] = [("normal", 6)]
    if n >= 1:
        pool.append(("cone", 4))
    if n >= 2:
        pool.append(("pole", 3))
    if n >= 3:
        pool.append(("paper", 3))
    if n >= 4:
        pool.append(("bucket", 4))
    kinds = [k for k, _ in pool]
    weights = [w for _, w in pool]
    count = 3 + int(n * 1.5)
    huge = n % 5 == 4
    if huge:
        count = int(count * 1.5)
    zombies = random.choices(kinds, weights, k=count)
    if huge:
        zombies.append("flag")
    if n % 10 == 9:
        zombies += ["giant"] * (1 + n // 20)
    elif n >= 14 and n % 4 == 3:
        zombies.append("giant")
    return {"zombies": zombies, "flag": huge or n % 10 == 9}


class WaveManager:
    def __init__(self, mode: str = "adventure", wave_count: int | None = None, stage: int = 1):
        self.mode = mode
        self.campaign = mode in ("adventure", "night")
        if mode == "night":
            stage = C.NIGHT_TRIAL
        self.stage = stage
        self.combat_time = 0.0
        self.endless = mode == "endless"
        if mode == "conveyor":
            self.table = CONVEYOR_WAVES
        elif mode == "pool":
            self.table = POOL_WAVES
        elif self.campaign:
            wave_count = C.STAGES[stage - 1].waves if wave_count is None else wave_count
            self.table = [adventure_wave(stage, i, wave) for i, wave in enumerate(ADVENTURE_WAVES[:wave_count])]
        else:
            self.table = ADVENTURE_WAVES
        self.index = -1                 # -1 表示还在准备阶段
        self.snorkel_announced = False
        if self.campaign:
            self.timer = C.STAGES[stage - 1].prep
        else:
            self.timer = {"pool": 45, "conveyor": CONVEYOR_PREP_TIME}.get(mode, PREP_TIME)
        self.queue: list[str] = []
        self.spawn_timer = 0.0
        self.rest = 0.0
        self.spawned = 0
        self.current: dict = {"zombies": []}
        self.current_size = 1
        self.finished = False

        self.total = 0 if self.endless else sum(len(w["zombies"]) for w in self.table)
        total = 0
        self.marks: list[float] = []        # 每波结束处在进度条上的位置
        self.flag_marks: list[float] = []   # 其中带旗帜的大波
        if not self.endless:
            for wave in self.table:
                total += len(wave["zombies"])
                self.marks.append(total / self.total)
                if wave.get("flag"):
                    self.flag_marks.append(total / self.total)

    # ---------------- 查询 ----------------
    @property
    def opening(self) -> bool:
        return (self.campaign and self.index < 2) or (self.mode == "pool" and self.index < 5)

    @property
    def pressure(self) -> float:
        return min(1.0, self.combat_time / 180) if self.campaign else 0.0

    @property
    def wave_number(self) -> int:
        return max(1, self.index + 1)

    @property
    def wave_count(self) -> int:
        return 0 if self.endless else len(self.table)

    @property
    def hp_mult(self) -> float:
        if self.campaign:
            return 1 + 0.01 * (self.stage - 1) + 0.15 * self.pressure
        return 1.0 + 0.05 * max(0, self.index) if self.endless else 1.0

    @property
    def progress(self) -> float:
        if self.endless:  # 无尽模式：显示当前这一波的出怪进度
            if self.index < 0:
                return 0.0
            return 1.0 - len(self.queue) / max(1, self.current_size)
        return min(1.0, self.spawned / self.total)

    def _wave(self, index: int) -> dict:
        return self.current if self.endless else self.table[index]

    def _is_flag_wave(self, index: int) -> bool:
        return bool(self._wave(index).get("flag"))

    # ---------------- 更新 ----------------
    def update(self, dt: float, game) -> None:
        if self.finished:
            return

        if self.index < 0:
            self.timer -= dt
            if self.timer <= 0:
                self._begin_wave(game)
            return

        self.combat_time += dt
        if self.queue:
            wave = self._wave(self.index)
            if "limit" in wave:
                self.spawn_timer = max(0, self.spawn_timer - dt)
                if self.spawn_timer == 0 and len(game.live_zombies()) < wave["limit"]:
                    game.spawn_zombie(self.queue.pop(0))
                    self.spawned += 1
                    self.spawn_timer = wave["gap"] * (1 - 0.18 * self.pressure)
                return
            self.spawn_timer -= dt
            while self.queue and self.spawn_timer <= 0:
                kind = self.queue.pop(0)
                game.spawn_zombie(kind)
                self.spawned += 1
                base = FLAG_SPAWN_INTERVAL if self._is_flag_wave(self.index) else SPAWN_INTERVAL
                self.spawn_timer += base * random.uniform(0.78, 1.22)
            return

        if not self.endless and self.index >= len(self.table) - 1:
            if not game.live_zombies():
                self.finished = True
            return

        # 提前清光本波僵尸时自动加速衔接下一波，兼顾节奏紧凑与向日葵产阳
        if self.opening:
            if game.live_zombies():
                return
        elif not game.live_zombies() and self.rest > 3.2:
            self.rest = 3.2
        self.rest -= dt
        if self.rest <= 0:
            self._begin_wave(game)

    def _begin_wave(self, game) -> None:
        self.index += 1
        if self.endless:
            self.current = endless_wave(self.index)
        self.queue = list(self._wave(self.index)["zombies"])
        self.current_size = max(1, len(self.queue))
        random.shuffle(self.queue)
        self.spawn_timer = 0.25
        if self.campaign:
            self.rest = max(3, 8 - 0.25 * ((self.stage - 1) % C.CHAPTER_SIZE) - self.index)
        else:
            self.rest = 12.0 if self.opening else REST_TIME
        if self._is_flag_wave(self.index):
            last = not self.endless and self.index == len(self.table) - 1
            if last:
                game.announce(assets.tr("final_wave"), (255, 128, 96))
            else:
                game.announce(assets.tr("huge_wave"), (255, 196, 96))
            game.audio.play("wave", 0.85)
        elif "giant" in self.queue:
            game.announce(assets.tr("gargantuar"), (255, 150, 110))
            game.audio.play("wave", 0.85)
        elif "snorkel" in self.queue and not self.snorkel_announced:
            self.snorkel_announced = True
            game.announce(assets.tr("snorkel_wave"), (140, 218, 255))
            game.audio.play("wave", 0.6)
        else:
            game.audio.play("wave", 0.2)
