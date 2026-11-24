"""波次与关卡进度管理。"""

from __future__ import annotations

import random

from . import assets

PREP_TIME = 18.0        # 第一波前的准备时间
REST_TIME = 8.0         # 两波之间的间隔
SPAWN_INTERVAL = 2.4    # 普通波次里僵尸的出没间隔
FLAG_SPAWN_INTERVAL = 1.1  # 大波僵尸的出没间隔

WAVES = [
    {"zombies": ["normal"] * 2},
    {"zombies": ["normal"] * 3},
    {"zombies": ["normal"] * 2 + ["cone"] * 2},
    {"zombies": ["normal"] * 3 + ["cone"] * 2},
    {"zombies": ["normal"] * 4 + ["cone"] * 2 + ["flag"], "flag": True},
    {"zombies": ["normal"] * 2 + ["cone"] * 2 + ["bucket"] * 2},
    {"zombies": ["cone"] * 3 + ["bucket"] * 2},
    {"zombies": ["normal"] * 4 + ["cone"] * 3},
    {"zombies": ["cone"] * 3 + ["bucket"] * 3},
    {"zombies": ["normal"] * 6 + ["cone"] * 4 + ["bucket"] * 3 + ["flag"], "flag": True},
]


class WaveManager:
    def __init__(self):
        self.index = -1                 # -1 表示还在准备阶段
        self.timer = PREP_TIME
        self.queue: list[str] = []
        self.spawn_timer = 0.0
        self.rest = 0.0
        self.spawned = 0
        self.total = sum(len(w["zombies"]) for w in WAVES)
        self.finished = False

        total = 0
        self.marks: list[float] = []
        for wave in WAVES:
            total += len(wave["zombies"])
            self.marks.append(total / self.total)

    @property
    def wave_number(self) -> int:
        return max(1, self.index + 1)

    @property
    def wave_count(self) -> int:
        return len(WAVES)

    @property
    def progress(self) -> float:
        return min(1.0, self.spawned / self.total)

    def _is_flag_wave(self, index: int) -> bool:
        return bool(WAVES[index].get("flag"))

    def update(self, dt: float, game) -> None:
        if self.finished:
            return

        if self.index < 0:
            self.timer -= dt
            if self.timer <= 0:
                self._begin_wave(game)
            return

        if self.queue:
            self.spawn_timer -= dt
            while self.queue and self.spawn_timer <= 0:
                kind = self.queue.pop(0)
                game.spawn_zombie(kind)
                self.spawned += 1
                base = FLAG_SPAWN_INTERVAL if self._is_flag_wave(self.index) else SPAWN_INTERVAL
                self.spawn_timer += base * random.uniform(0.78, 1.22)
            return

        if self.index >= len(WAVES) - 1:
            if not game.live_zombies():
                self.finished = True
            return

        self.rest -= dt
        if self.rest <= 0:
            self._begin_wave(game)

    def _begin_wave(self, game) -> None:
        self.index += 1
        self.queue = list(WAVES[self.index]["zombies"])
        random.shuffle(self.queue)
        self.spawn_timer = 0.25
        self.rest = REST_TIME
        if self._is_flag_wave(self.index):
            if self.index == len(WAVES) - 1:
                game.announce(assets.tr("final_wave"), (255, 128, 96))
            else:
                game.announce(assets.tr("huge_wave"), (255, 196, 96))
            game.audio.play("wave", 0.85)
        else:
            game.audio.play("wave", 0.2)
