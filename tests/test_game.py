"""核心玩法测试：使用 SDL dummy 驱动，无需打开窗口。"""

from __future__ import annotations

import os
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

from pvz import config as C  # noqa: E402
from pvz.entities import Sun, Zombie  # noqa: E402
from pvz.game import Game  # noqa: E402


class GameTestCase(unittest.TestCase):
    game: Game

    @classmethod
    def setUpClass(cls) -> None:
        cls.game = Game()

    def setUp(self) -> None:
        self.g = self.game
        self.g.start()
        self.g.announce_timer = 0.0

    def tick(self, seconds: float, fps: int = 60) -> None:
        for _ in range(int(seconds * fps)):
            self.g.update(1 / fps)

    def plant(self, col: int, row: int, key: str) -> bool:
        self.g.sun = 9999
        self.g.cooldowns[key] = 0.0
        self.g.selected = key
        return self.g.try_plant(col, row)

    def test_planting_costs_sun_and_uses_cooldown(self) -> None:
        g = self.g
        g.sun = 200
        g.selected = "sunflower"
        self.assertTrue(g.try_plant(0, 0))
        self.assertEqual(g.sun, 150)
        self.assertIsNotNone(g.grid[0][0])
        self.assertGreater(g.cooldowns["sunflower"], 0.0)

        # 冷却中不能再次种植
        g.selected = "sunflower"
        self.assertFalse(g.try_plant(1, 0))
        self.assertIsNone(g.grid[0][1])

        # 阳光不足
        g.cooldowns["peashooter"] = 0.0
        g.sun = 10
        g.selected = "peashooter"
        self.assertFalse(g.try_plant(1, 0))

    def test_zombie_eats_plant_and_resumes_walking(self) -> None:
        g = self.g
        self.assertTrue(self.plant(0, 0, "wallnut"))
        wallnut = g.grid[0][0]
        zombie = Zombie(g, "normal", 0)
        zombie.x = 330.0
        g.zombies.append(zombie)

        start_hp = wallnut.hp
        self.tick(2.0)
        self.assertLess(wallnut.hp, start_hp)
        self.assertTrue(zombie.eating)

        # 植物被啃光后僵尸继续前进
        wallnut.take_damage(wallnut.hp)
        self.tick(0.2)
        x_before = zombie.x
        self.tick(1.0)
        self.assertFalse(zombie.eating)
        self.assertLess(zombie.x, x_before)

    def test_cherry_bomb_only_hits_nearby_zombies(self) -> None:
        g = self.g
        self.assertTrue(self.plant(3, 2, "cherrybomb"))
        near = []
        for i in range(3):
            z = Zombie(g, "normal", 2)
            z.x = C.BOARD_X + 3 * C.CELL_W + 40 + i * 20
            g.zombies.append(z)
            near.append(z)
        far = Zombie(g, "normal", 2)
        far.x = C.BOARD_X + 8 * C.CELL_W
        g.zombies.append(far)

        self.tick(1.5)
        self.assertTrue(all(z.dead for z in near))
        self.assertFalse(far.dead)

    def test_mower_stops_zombie_before_it_enters_house(self) -> None:
        g = self.g
        zombie = Zombie(g, "normal", 2)
        zombie.x = 300.0
        g.zombies.append(zombie)

        self.tick(8.0)
        self.assertNotEqual(g.mowers[2].state, "idle")
        self.assertTrue(zombie.dead)
        self.assertEqual(g.state, "playing")

    def test_game_over_when_mower_already_used(self) -> None:
        g = self.g
        g.mowers[3].state = "done"
        zombie = Zombie(g, "normal", 3)
        zombie.x = 260.0
        g.zombies.append(zombie)

        self.tick(10.0)
        self.assertEqual(g.state, "lost")

    def test_collect_sun_adds_resource(self) -> None:
        g = self.g
        sun = Sun(400, 300, 300)
        g.suns.append(sun)
        before = g.sun
        g.collect_sun(sun)
        self.assertEqual(g.sun, before + C.SUN_VALUE)

    def test_surviving_all_waves_wins(self) -> None:
        g = self.g
        g.sun = 99999
        for _ in range(20 * 400):
            for zombie in list(g.zombies):
                if not zombie.dead:
                    zombie.take_damage(9999)
            if g.state != "playing":
                break
            g.update(1 / 20)

        self.assertTrue(g.waves.finished)
        self.assertEqual(g.state, "won")


if __name__ == "__main__":
    unittest.main()
