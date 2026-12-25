"""核心玩法测试：使用 SDL dummy 驱动，无需打开窗口。"""

from __future__ import annotations

import os
import unittest
import tempfile
from pathlib import Path
from unittest.mock import patch

import pygame

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
os.environ.setdefault("PVZ_NO_SAVE", "1")

from pvz import config as C, ui  # noqa: E402
from pvz.entities import Pea, Sun, Zombie  # noqa: E402
from pvz.game import Game  # noqa: E402
from pvz.level import ADVENTURE_WAVES, POOL_WAVES, WaveManager, endless_wave  # noqa: E402


class GameTestCase(unittest.TestCase):
    game: Game

    @classmethod
    def setUpClass(cls) -> None:
        cls.game = Game()

    def setUp(self) -> None:
        self.g = self.game
        self.g.save = {}
        self.g.cleared = 7
        self.battle("adventure")
        self.g.announce_timer = 0.0

    def battle(self, mode):
        self.g.start(mode)
        self.g.pick_action("recommend")
        self.g.begin_battle()

    def tick(self, seconds: float, fps: int = 60) -> None:
        for _ in range(int(seconds * fps)):
            self.g.update(1 / fps)

    def plant(self, col: int, row: int, key: str) -> bool:
        self.g.sun = 9999
        self.g.cooldowns[key] = 0.0
        # Individual plant tests exercise all species, including non-default picks.
        if key not in self.g.deck and key in self.g.unlocked:
            self.g.deck[-1] = key
        self.g.selected = key
        return self.g.try_plant(col, row)

    def test_picker_freezes_timer_and_enforces_order(self):
        g = self.g
        g.cleared = 0
        g.to_menu()
        g.on_key(pygame.K_1)
        self.assertEqual(g.state, "choosing")
        self.assertEqual(g.capacity, 3)
        self.tick(23)
        self.assertEqual(g.waves.timer, 36)
        g.on_key(pygame.K_RETURN)
        self.assertEqual(g.state, "choosing")
        g.toggle_card("mine")
        self.assertEqual(g.cards(), [])
        g.on_mouse_down(ui.pick_rect(1).center, 1)
        self.assertFalse(g.cards())
        g.on_mouse_down(ui.pick_buttons(g)["toggle"].center, 1)
        g.on_key(pygame.K_1)
        g.on_key(pygame.K_3)
        g.on_mouse_down(ui.slot_rect(2, 3).center, 1)
        self.assertEqual(g.cards(), ["peashooter", "sunflower"])
        g.draw()
        g.on_mouse_down(ui.pick_buttons(g)["go"].center, 1)
        self.assertEqual(g.state, "playing")
        g.on_key(pygame.K_1)
        self.assertEqual(g.selected, "peashooter")
        g.selected = "wallnut"
        self.assertFalse(g.try_plant(0, 0))
        g.lose()
        g.on_key(pygame.K_RETURN)
        self.assertEqual((g.state, g.stage, g.cleared), ("choosing", 1, 0))
        self.assertEqual(g.cards(), ["peashooter", "sunflower"])

    def test_adventure_unlock_persistence_and_replay(self):
        with (
            tempfile.TemporaryDirectory() as folder,
            patch("pvz.game.SAVE_PATH", Path(folder) / "game.json"),
            patch.dict(os.environ, {"PVZ_NO_SAVE": ""}),
        ):
            g = self.g
            g.save = {"endless_score": 99}
            g.cleared = 0
            self.battle("adventure")
            self.assertEqual(g.waves.wave_count, 2)
            g.win()
            g.draw()
            self.assertEqual(g.reward, "mine")
            self.assertEqual(Game._load_save(), {"cleared": 1, "endless_score": 99})
            g.start()
            self.assertEqual(g.stage, 2)
            self.assertIn("mine", g.unlocked)
            g.on_key(pygame.K_LEFT)
            g.begin_battle()
            g.win()
            self.assertIsNone(g.reward)
            self.assertEqual(g.cleared, 1)
            for stage in range(2, 9):
                g.start()
                self.assertEqual(g.stage, stage)
                g.pick_action("recommend")
                self.assertIn(C.REWARDS[stage - 2], g.cards())
                g.begin_battle()
                g.win()
            self.assertEqual(Game._load_save()["cleared"], 8)
            restored = Game()
            restored.start("adventure")
            self.assertEqual(restored.stage, 9)
            self.assertEqual(restored.cleared, 8)
            self.assertEqual(restored.save["endless_score"], 99)
            self.assertEqual(set(g.unlocked), set(C.LAND_PLANT_ORDER))
            g.start()
            self.assertEqual(g.stage, 9)

    def test_picker_limits_and_mode_isolation(self):
        g = self.g
        g.cleared = 0
        for mode, cap in [("pool", 8), ("night", 8), ("endless", 6)]:
            g.start(mode)
            for key in g.catalog:
                g.toggle_card(key)
            self.assertEqual(len(g.cards()), cap)
            g.on_key(pygame.K_c)
            self.assertFalse(g.cards())
            g.on_key(pygame.K_a)
            self.assertEqual(len(g.cards()), cap)
            g.begin_battle()
            g.win()
            self.assertEqual(g.cleared, 0)
        g.start("conveyor")
        self.assertEqual(g.state, "playing")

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

    # ---------------- 新植物 ----------------
    def test_mine_arms_then_explodes_on_contact(self) -> None:
        g = self.g
        self.assertTrue(self.plant(4, 2, "mine"))
        mine = g.grid[2][4]
        z = Zombie(g, "normal", 2)
        z.x = mine.cx + 75
        g.zombies.append(z)
        self.tick(1.0)
        self.assertFalse(z.dead, "unarmed mine must not explode")

        # 装填完成后，僵尸自然走近（哪怕原本会停在 +62px 处啃植物）必须立刻引爆，
        # 且上下左右一格内（包含巨人僵尸）100% 清空，两格外的僵尸不受影响
        mine.dead = False
        mine.arm, mine.armed = 1.0, True
        z.x = mine.cx + 75
        up = Zombie(g, "giant", 1)
        up.x = mine.cx
        down = Zombie(g, "bucket", 3)
        down.x = mine.cx + 10
        left = Zombie(g, "cone", 2)
        left.x = mine.cx - C.CELL_W
        right = Zombie(g, "normal", 2)
        right.x = mine.cx + C.CELL_W
        far = Zombie(g, "normal", 2)
        far.x = mine.cx + C.CELL_W * 2.5
        far_row = Zombie(g, "normal", 0)
        far_row.x = mine.cx
        g.zombies += [up, down, left, right, far, far_row]

        self.tick(1.2)
        self.assertTrue(mine.dead)
        self.assertTrue(z.dead, "walking zombie must trigger armed mine")
        self.assertTrue(up.dead, "zombie 1 tile above (even giant) must be cleared")
        self.assertTrue(down.dead, "zombie 1 tile below must be cleared")
        self.assertTrue(left.dead, "zombie 1 tile left must be cleared")
        self.assertTrue(right.dead, "zombie 1 tile right must be cleared")
        self.assertFalse(far.dead, "zombie >2 tiles away must survive")
        self.assertFalse(far_row.dead, "zombie 2 rows away must survive")

    def test_chomper_swallows_then_chews(self) -> None:
        g = self.g
        self.assertTrue(self.plant(2, 3, "chomper"))
        chomper = g.grid[3][2]
        first = Zombie(g, "bucket", 3)
        first.x = chomper.cx + 60
        second = Zombie(g, "normal", 3)
        second.x = chomper.cx + 70
        g.zombies += [first, second]
        self.tick(0.2)
        self.assertTrue(first.dead)
        self.assertGreater(chomper.chew, 0.0)
        self.assertTrue(first.swallowed)
        self.tick(1.0)
        self.assertFalse(second.dead, "chomper is chewing and can't bite")

    def test_chomper_cannot_swallow_giant(self) -> None:
        g = self.g
        self.assertTrue(self.plant(2, 3, "chomper"))
        chomper = g.grid[3][2]
        giant = Zombie(g, "giant", 3)
        giant.x = chomper.cx + 60
        g.zombies.append(giant)
        self.tick(0.2)
        self.assertFalse(giant.dead)
        self.assertLess(giant.hp, giant.max_hp)

    def test_jalapeno_burns_the_whole_lane_only(self) -> None:
        g = self.g
        self.assertTrue(self.plant(0, 2, "jalapeno"))
        same = [Zombie(g, "cone", 2) for _ in range(3)]
        for i, z in enumerate(same):
            z.x = C.BOARD_X + (3 + i * 2) * C.CELL_W
        other = Zombie(g, "normal", 1)
        other.x = C.BOARD_X + 3 * C.CELL_W
        g.zombies += same + [other]
        self.tick(2.0)
        self.assertTrue(all(z.dead for z in same))
        self.assertFalse(other.dead)

    def test_threepeater_covers_three_lanes(self) -> None:
        g = self.g
        self.assertTrue(self.plant(1, 2, "threepeater"))
        plant = g.grid[2][1]
        self.assertEqual(plant.lanes(), (1, 2, 3))
        z = Zombie(g, "normal", 3)
        z.x = C.BOARD_X + 6 * C.CELL_W
        g.zombies.append(z)
        self.tick(3.0)
        self.assertLess(z.hp, z.max_hp)
        edge = self.plant(1, 0, "threepeater")
        self.assertTrue(edge)
        self.assertEqual(g.grid[0][1].lanes(), (0, 1))

    # ---------------- 新僵尸 ----------------
    def test_pole_zombie_jumps_over_first_plant_only(self) -> None:
        g = self.g
        self.assertTrue(self.plant(3, 0, "wallnut"))
        self.assertTrue(self.plant(1, 0, "wallnut"))
        first, second = g.grid[0][3], g.grid[0][1]
        z = Zombie(g, "pole", 0)
        z.x = first.cx + 120
        g.zombies.append(z)
        self.tick(2.5)
        self.assertFalse(z.pole)
        self.assertEqual(first.hp, first.max_hp)
        self.assertLess(z.x, first.cx)
        self.tick(6.0)
        self.assertLess(second.hp, second.max_hp, "after the vault it eats normally")

    def test_newspaper_zombie_rages_and_speeds_up(self) -> None:
        g = self.g
        z = Zombie(g, "paper", 0)
        z.x = 900.0
        g.zombies.append(z)
        calm = z.speed
        z.take_damage(z.max_hp - z.rage_hp + 1)
        self.assertTrue(z.raged)
        x0 = z.x
        self.tick(1.0)
        self.assertGreater(x0 - z.x, calm * 1.5)

    def test_gargantuar_smashes_plants_in_one_hit(self) -> None:
        g = self.g
        self.assertTrue(self.plant(1, 4, "peashooter"))
        plant = g.grid[4][1]
        giant = Zombie(g, "giant", 4)
        giant.x = plant.cx + 30
        giant.smash_timer = 0.05
        g.zombies.append(giant)
        self.tick(0.3)
        self.assertTrue(plant.dead)

    # ---------------- 鱼食 ----------------
    def test_fish_food_boosts_a_plant(self) -> None:
        g = self.g
        self.assertTrue(self.plant(0, 0, "peashooter"))
        plant = g.grid[0][0]
        g.food = 1
        g.selected = "food"
        g.use_food(0, 0)
        self.assertEqual(g.food, 0)
        self.assertGreater(plant.boost, 0.0)

        # 没有植物的格子不会消耗鱼食
        g.food = 1
        g.selected = "food"
        g.use_food(5, 4)
        self.assertEqual(g.food, 1)

    def test_fish_food_pickup_is_capped(self) -> None:
        g = self.g
        for _ in range(C.FOOD_MAX + 2):
            pickup = Sun(300, 300, 300, 1, falling=False, kind="food")
            g.suns.append(pickup)
            g.collect_sun(pickup)
        self.assertEqual(g.food, C.FOOD_MAX)

    # ---------------- 模式 ----------------
    def test_conveyor_mode_uses_belt_cards_and_no_sun(self) -> None:
        g = self.g
        g.start("conveyor")
        self.assertEqual(g.sun, 0)
        self.assertEqual(len(g.belt), 3)
        card = g.belt[0]
        before = len(g.belt)
        g.select_seed(card, slot=0)
        self.assertTrue(g.try_plant(2, 2))
        self.assertEqual(len(g.belt), before - 1)
        self.assertEqual(g.sun, 0)

        sky_before = len(g.suns)
        self.tick(12.0)
        self.assertEqual(len(g.suns), sky_before, "no sky sun in conveyor mode")
        self.assertGreater(len(g.belt), before - 1)

    def test_endless_mode_never_finishes_and_records_best(self) -> None:
        g = self.g
        self.battle("endless")
        self.assertTrue(g.waves.endless)
        g.waves.index = 4
        g.score = 300
        g.lose()
        self.assertEqual(g.state, "lost")
        self.assertTrue(g.new_record)
        self.assertEqual(g.save.get("endless_wave"), 4)
        g.save.clear()

    def test_wave_tables_are_valid(self) -> None:
        for wave in ADVENTURE_WAVES:
            for kind in wave["zombies"]:
                self.assertIn(kind, C.ZOMBIES)
        hard = endless_wave(19)
        self.assertIn("giant", hard["zombies"])
        self.assertGreater(len(endless_wave(12)["zombies"]), len(endless_wave(1)["zombies"]))
        mgr = WaveManager("endless")
        self.assertEqual(mgr.progress, 0.0)
        self.assertEqual(mgr.wave_count, 0)

    def test_inspect_all_seeds_and_unlock_without_switching_pages(self):
        g = self.g
        g.start("pool")
        self.assertEqual(len(g.catalog), 43)
        self.assertEqual(set(C.PLANT_ORDER), set(C.GUIDE))
        self.assertEqual(set(g.catalog), set(C.LAND_PLANT_ORDER + C.WATER_PLANTS))
        for i, key in enumerate(g.catalog):
            rect = ui.pick_rect(i)
            self.assertTrue(g.screen.get_rect().contains(rect))
            self.assertFalse(any(rect.colliderect(ui.pick_rect(j)) for j in range(i)))
            g.on_mouse_down(rect.center, 1)
            self.assertEqual(g.inspect_key, key)
            self.assertEqual(len(C.GUIDE[key]), 3)
            self.assertTrue(all(C.GUIDE[key]))
            self.assertFalse(g.cards())
            g.draw()
        g.cleared = 0
        g.start("adventure")
        g.toggle_card("sunflower")
        for key in ("needle", "briar"):
            g.on_mouse_down(ui.pick_rect(g.catalog.index(key)).center, 1)
            self.assertEqual(g.inspect_key, key)
            g.on_mouse_down(ui.pick_buttons(g)["toggle"].center, 1)
        self.assertEqual(g.cards(), ["sunflower", "needle"])
        g.begin_battle()
        g.win()
        g.start()
        self.assertIn("briar", g.unlocked)
        self.assertNotIn("frostbell", g.unlocked)

    def land_shots(self):
        # Isolate one volley, advancing its flights without firing the next one.
        self.g.shots = [s for s in self.g.shots if s.advance(2)]
        self.assertFalse(self.g.shots)

    def test_point_blank_from_both_sides(self):
        g = self.g
        for key in (*C.GARDEN, "peashooter", "repeater", "snowpea", "threepeater", "chomper"):
            if C.PLANTS[key].sun_interval:
                continue
            for dx in (-32, -18, 0, 62):
                with self.subTest(key=key, dx=dx):
                    g.start("pool")
                    g.toggle_card(key)
                    g.begin_battle()
                    row = 2 if key in C.WATER_PLANTS else 0
                    self.assertTrue(self.plant(3, row, key))
                    plant = g.grid[row][3]
                    z = Zombie(g, "snorkel" if row else "normal", row)
                    z.x = plant.cx + dx
                    g.zombies.append(z)
                    self.tick(1, fps=20)
                    self.assertTrue(z.dead or z.hp < z.max_hp)
                    if key in C.GARDEN:
                        self.tick(11, fps=20)
                        self.assertTrue(z.dead)
                        self.assertFalse(plant.dead)

    def test_bloom_unlock_tiers(self):
        g = self.g
        self.assertEqual(len(C.BLOOMS), 20)
        for cleared in range(9):
            g.cleared = cleared
            g.start("adventure")
            self.assertEqual(len(g.unlocked), min(34, 6 + cleared * 4))
            self.assertIn("clover", g.unlocked)
            self.assertNotIn("coral", g.unlocked)

    def test_bubble_surfaces_divers_for_land_shooters(self):
        g = self.g
        self.battle("pool")
        self.assertTrue(self.plant(2, 2, "lilypad"))
        self.assertTrue(self.plant(2, 2, "peashooter"))
        self.assertTrue(self.plant(3, 2, "bubble"))
        z = Zombie(g, "snorkel", 2)
        z.x = g.grid[2][3].cx + 220
        g.zombies.append(z)
        self.assertTrue(z.submerged)
        self.tick(1.2)
        self.assertFalse(z.submerged)
        self.assertGreaterEqual(z.max_hp - z.hp, 60)
        g.food = 1
        g.use_food(3, 2)
        self.tick(0.1)
        self.assertGreater(z.surfaced, 5)
        g.use_shovel(3, 2)
        g.use_shovel(2, 2)
        self.tick(6)
        self.assertTrue(z.submerged)

    def test_bloom_burst_retargets_and_blade_returns(self):
        g = self.g
        for key in ("flurry", "blade"):
            self.battle("endless")
            self.assertTrue(self.plant(3, 0, key))
            first, other = Zombie(g, "normal", 0), Zombie(g, "normal", 0)
            first.hp = 10
            first.x, other.x = 700, 770
            g.zombies.extend((first, other))
            self.tick(0.65)
            self.assertTrue(first.dead)
            self.assertEqual(other.max_hp - other.hp, 48 if key == "flurry" else 84)

    def test_bloom_combos_and_plant_food(self):
        g = self.g
        self.battle("endless")
        for i, key in enumerate(("acid", "velvet", "medic", "clover", "ivy")):
            self.assertTrue(self.plant(i, 0, key))
        z = Zombie(g, "bucket", 0)
        z.x = 880
        g.zombies.append(z)
        acid, velvet, medic, clover, ivy = g.grid[0][:5]
        velvet.hp = 150
        medic.update(0.05)
        self.assertEqual(velvet.hp, 195)
        self.land_shots()
        acid.feed()
        velvet.feed()
        self.assertEqual(z.marked, 6)
        before = z.hp
        velvet.update(0.05)
        self.land_shots()
        self.assertEqual(before - z.hp, 125)
        ivy.update(0.05)
        z.update(0.1)
        self.assertEqual(z.x, 880)
        clover.update(7)
        self.assertEqual([s.value for s in g.suns], [25, 25])
        clover.feed()
        self.assertEqual(len(g.suns), 6)

    def test_garden_attack_patterns(self):
        g = self.g
        cases = {
            "twin": [36, 0, 0, 0],
            "medic": [36, 0, 0, 0],
            "gust": [52, 0, 0, 0],
            "flurry": [24, 0, 0, 0],
            "drum": [40, 0, 0, 0],
            "scout": [96, 0, 0, 0],
            "ivy": [60, 0, 0, 0],
            "velvet": [36, 0, 0, 0],
            "comet": [45, 0, 90, 0],
            "acid": [36, 0, 0, 0],
            "quake": [56, 56, 0, 0],
            "lance": [30, 0, 0, 0],
            "hive": [48, 0, 0, 0],
            "blade": [42, 42, 42, 0],
            "moss": [40, 40, 0, 0],
            "bubble": [40, 0, 0, 0],
            "whirl": [65, 65, 0, 65],
            "coral": [96, 0, 0, 96],
            "anchor": [55, 55, 0, 0],
            "needle": [16, 0, 0, 0], "briar": [40, 40, 0, 0],
            "frostbell": [32, 32, 0, 0], "ember": [65, 65, 0, 65],
            "prism": [38, 38, 38, 0], "siphon": [42, 0, 0, 0],
            "fan": [35, 0, 0, 35], "hammer": [170, 0, 0, 0],
            "tide": [36, 0, 0, 36], "pearl": [55, 55, 55, 0],
        }
        for key, expected in cases.items():
            with self.subTest(key=key):
                self.battle("pool")
                row = 2 if key in C.WATER_PLANTS else 0
                self.assertTrue(self.plant(3, row, key))
                p = g.grid[row][3]
                p.hp -= 50
                for lane, dx in [(row, 70), (row, 90), (row, 240), (row + 1, 120)]:
                    z = Zombie(g, "snorkel" if row else "cone", lane)
                    z.x = p.cx + dx
                    g.zombies.append(z)
                p.update(0.05)
                g.draw()
                self.land_shots()
                self.assertEqual([z.max_hp - z.hp for z in g.zombies], expected)
                self.assertEqual(p.hp, p.max_hp - {"siphon": 30, "medic": 5}.get(key, 50))
                self.assertEqual(g.zombies[0].slow > 0, key in ("tide", "frostbell", "quake"))
                g.draw()

    def test_every_plant_can_be_planted_and_updated(self) -> None:
        g = self.g
        for mode, keys in (("pool", C.WATER_PLANTS), ("endless", C.LAND_PLANT_ORDER)):
            self.battle(mode)
            for i, key in enumerate(keys):
                row = 2 if g.pool else i // C.COLS
                self.assertTrue(self.plant(i % C.COLS, row, key), key)
            z = Zombie(g, "snorkel" if g.pool else "normal", row)
            z.x = C.BOARD_X + 8 * C.CELL_W
            g.zombies.append(z)
            self.tick(3.0)
            g.draw()

    def test_top_menu_and_pause_dialog_buttons(self) -> None:
        g = self.g
        g.on_mouse_down(ui.TOP_MENU_BUTTON.center, 1)
        self.assertEqual(g.state, "paused")
        g.on_mouse_down(ui.PAUSE_RESUME_BTN.center, 1)
        self.assertEqual(g.state, "playing")
        g.on_mouse_down(ui.TOP_MENU_BUTTON.center, 1)
        g.on_mouse_down(ui.PAUSE_MENU_BTN.center, 1)
        self.assertEqual(g.state, "menu")

    def test_chilled_zombie_eats_slower(self) -> None:
        g = self.g
        self.assertTrue(self.plant(2, 0, "wallnut"))
        self.assertTrue(self.plant(2, 1, "wallnut"))
        w_norm, w_slow = g.grid[0][2], g.grid[1][2]
        z_norm = Zombie(g, "normal", 0)
        z_slow = Zombie(g, "normal", 1)
        z_norm.x = w_norm.cx + 40
        z_slow.x = w_slow.cx + 40
        z_slow.slow = 3.0
        g.zombies += [z_norm, z_slow]
        self.tick(1.0)
        dmg_norm = w_norm.max_hp - w_norm.hp
        dmg_slow = w_slow.max_hp - w_slow.hp
        self.assertGreater(dmg_norm, 20.0)
        self.assertLess(dmg_slow, dmg_norm * 0.6)

    def test_jalapeno_burns_both_left_and_right_and_melts_chill(self) -> None:
        g = self.g
        self.assertTrue(self.plant(5, 2, "jalapeno"))
        left_z = Zombie(g, "cone", 2)
        left_z.x = C.BOARD_X + 60
        right_z = Zombie(g, "giant", 2)
        right_z.x = C.BOARD_X + 7 * C.CELL_W
        right_z.slow = 3.0
        g.zombies += [left_z, right_z]
        self.tick(1.6)
        self.assertTrue(left_z.dead, "Jalapeno must burn zombies to its left too")
        self.assertLess(right_z.hp, right_z.max_hp)
        self.assertEqual(right_z.slow, 0.0, "fire must melt chill slow")

    def test_cone_and_bucket_armor_breaks_visually(self) -> None:
        g = self.g
        cone = Zombie(g, "cone", 0)
        bucket = Zombie(g, "bucket", 1)
        g.zombies += [cone, bucket]
        self.assertEqual(cone.visual_kind, "cone")
        cone.take_damage(160)
        self.assertTrue(cone.armor_broken)
        self.assertEqual(cone.visual_kind, "normal")
        bucket.take_damage(360)
        self.assertTrue(bucket.armor_broken)
        self.assertEqual(bucket.visual_kind, "normal")

    def test_shooter_waits_to_fire_until_jumper_lands(self):
        g = self.g
        self.assertTrue(self.plant(1, 0, "repeater"))
        shooter = g.grid[0][1]
        shooter.timer = 0
        z = Zombie(g, "pole", 0)
        z.x = shooter.cx + 200
        g.zombies.append(z)
        z.jumping = True
        shooter.update(0.05)
        self.assertFalse(g.peas)
        z.jumping = False
        shooter.update(0.05)
        self.assertEqual([pea.source for pea in g.peas], ["repeater"])

    def test_shooter_ignores_offscreen_zombies(self) -> None:
        g = self.g
        self.assertTrue(self.plant(1, 0, "peashooter"))
        shooter = g.grid[0][1]
        z = Zombie(g, "normal", 0)
        z.x = C.SCREEN_W + 40
        g.zombies.append(z)
        self.assertFalse(shooter.has_target())
        z.x = C.SCREEN_W - 20
        self.assertTrue(shooter.has_target())

    def test_cherry_bomb_hits_diagonal_3x3_corners(self) -> None:
        g = self.g
        self.assertTrue(self.plant(4, 2, "cherrybomb"))
        center_x = g.grid[2][4].cx
        corner = Zombie(g, "cone", 1)
        corner.x = center_x + C.CELL_W + 30  # 对角格偏右
        g.zombies.append(corner)
        self.tick(1.4)
        self.assertTrue(corner.dead)

    def test_conveyor_starts_with_guaranteed_shooter(self) -> None:
        g = self.g
        g.start("conveyor")
        self.assertIn("peashooter", g.belt)

    def test_cannot_select_unaffordable_or_cooling_seed(self) -> None:
        g = self.g
        g.sun = 25
        g.select_seed("peashooter")
        self.assertIsNone(g.selected, "unaffordable seed must not be selected")
        g.sun = 500
        g.cooldowns["peashooter"] = 5.0
        g.select_seed("peashooter")
        self.assertIsNone(g.selected, "recharging seed must not be selected")

    def test_drag_shovel_and_food_and_cancel_outside_board(self) -> None:
        g = self.g
        self.assertTrue(self.plant(1, 1, "peashooter"))
        # 点击草坪外自动取消选卡
        g.sun = 500
        g.cooldowns["sunflower"] = 0.0
        g.select_seed("sunflower")
        self.assertEqual(g.selected, "sunflower")
        g.on_mouse_down((40, 300), 1)  # 左侧房屋区
        self.assertIsNone(g.selected)

        # 拖拽能量豆到植物松手生效
        g.food = 1
        g.on_mouse_down(ui.FOOD_PANEL.center, 1)
        self.assertEqual(g.selected, "food")
        g.on_mouse_up(C.cell_center(1, 1), 1)
        self.assertEqual(g.food, 0)
        self.assertGreater(g.grid[1][1].boost, 0.0)

        # 拖拽铁铲到植物松手铲除
        g.on_mouse_down(ui.SHOVEL_RECT.center, 1)
        self.assertEqual(g.selected, "shovel")
        g.on_mouse_up(C.cell_center(1, 1), 1)
        self.assertIsNone(g.grid[1][1])

    def test_full_food_does_not_waste_ground_pickup(self) -> None:
        g = self.g
        g.food = C.FOOD_MAX
        pickup = Sun(400, 400, 400, 1, falling=False, kind="food")
        g.suns.append(pickup)
        g.collect_sun(pickup)
        self.assertEqual(g.food, C.FOOD_MAX)
        self.assertEqual(pickup.state, "idle", "ground plant food should stay available when full")

    def test_mower_sweep_never_misses_zombie_on_lag_frame(self) -> None:
        g = self.g
        z = Zombie(g, "paper", 1)
        z.x = 160.0  # 已经冲到房屋门口（割草机左侧）
        g.zombies.append(z)
        g.mowers[1].trigger()
        g.mowers[1].update(0.05)  # 模拟 20fps 卡顿大步长
        self.assertTrue(z.dead)

    def test_chomper_plant_food_devours_ahead(self) -> None:
        g = self.g
        self.assertTrue(self.plant(1, 2, "chomper"))
        ch = g.grid[2][1]
        z1 = Zombie(g, "cone", 2); z1.x = ch.cx + C.CELL_W * 1.5
        z2 = Zombie(g, "bucket", 2); z2.x = ch.cx + C.CELL_W * 2.2
        g.zombies += [z1, z2]
        g.food = 1
        g.use_food(1, 2)
        self.assertTrue(z1.dead and z2.dead)

    def test_armed_mine_plant_food_spawns_bonus_mine(self) -> None:
        g = self.g
        self.assertTrue(self.plant(2, 2, "mine"))
        m = g.grid[2][2]
        m.arm, m.armed = 1.0, True
        before = len([p for p in g.plants if p.kind == "mine"])
        g.food = 1
        g.use_food(2, 2)
        after = len([p for p in g.plants if p.kind == "mine"])
        self.assertEqual(after, before + 1)

    # ---------------- 泳池关卡 ----------------
    def test_pool_mode_has_water_lanes_lily_card_and_pool_cleaners(self) -> None:
        g = self.g
        self.battle("pool")
        self.assertEqual(len(g.catalog), 43)
        self.assertEqual(len(g.cards()), 8)
        self.assertIn("lilypad", g.cards())
        self.assertTrue(g.is_water(2) and g.is_water(3))
        self.assertFalse(g.is_water(0))
        self.assertTrue(g.mowers[2].pool and g.mowers[3].pool)
        self.assertFalse(g.mowers[0].pool)
        self.assertEqual(g.waves.wave_count, len(POOL_WAVES))

        self.battle("adventure")
        self.assertEqual(len(g.catalog), 34)
        self.assertEqual(len(g.cards()), 6)
        self.assertNotIn("lilypad", g.cards())

    def test_aquatic_cards_and_diver_combat(self):
        g = self.g
        self.battle("pool")
        self.assertLess(ui.seed_rect(len(g.cards()) - 1, len(g.cards())).right, ui.FOOD_PANEL.left)
        for col, key in enumerate(("sparkreed", "shellroot")):
            self.assertFalse(self.plant(col, 0, key))
            self.assertTrue(self.plant(col, 2, key))
            self.assertIsNone(g.lily_grid[2][col])
            self.assertFalse(self.plant(col, 2, "lilypad"))
        z = Zombie(g, "snorkel", 2)
        z.x = C.BOARD_X + 6 * C.CELL_W
        g.zombies.append(z)
        self.tick(0.2)
        self.assertTrue(z.submerged)
        self.assertEqual(z.hp, z.max_hp - 50)
        z.x = g.grid[2][1].cx + 15
        self.tick(0.2)
        self.assertTrue(z.eating)
        self.assertLess(g.grid[2][1].hp, 3200)
        g.draw()

    def test_water_attackers_can_fight_when_bitten_from_left(self):
        g = self.g
        for key, damage in (("shellroot", 25), ("sparkreed", 50)):
            self.battle("pool")
            self.assertTrue(self.plant(3, 2, key))
            plant = g.grid[2][3]
            z = Zombie(g, "snorkel", 2)
            z.x = plant.cx - 18
            g.zombies.append(z)
            self.tick(0.1)
            self.assertTrue(z.eating)
            self.assertEqual(z.hp, z.max_hp - damage)
            g.draw()
            self.tick(12)
            self.assertTrue(z.dead)
            self.assertFalse(plant.dead)

    def test_pool_opening_resources_and_limits(self):
        g = self.g
        self.assertEqual(g.sun, 200)
        self.battle("pool")
        self.assertEqual(g.sun, 250)
        self.assertEqual(g.waves.timer, 45)
        self.tick(44)
        self.assertFalse(g.zombies)
        self.assertLessEqual(g.sky_sun_timer, 5)
        self.tick(2)
        self.assertEqual(len(g.zombies), 1)
        self.tick(14)
        self.assertEqual(g.waves.index, 0)
        self.assertEqual([len(w["zombies"]) for w in POOL_WAVES[:5]], [1, 2, 3, 4, 5])
        self.assertEqual([w["limit"] for w in POOL_WAVES[:5]], [1, 1, 2, 2, 3])

    def test_pool_land_specialists_stay_on_land(self):
        g = self.g
        self.battle("pool")
        for kind in ("pole", "giant", "paper", "flag") * 10:
            g.spawn_zombie(kind)
            self.assertFalse(g.zombies[-1].water)

    def test_adventure_stage_pacing_and_spawn_limits(self):
        g = self.g
        previous = None
        self.assertEqual(len(C.STAGES), 45)
        for stage in range(1, 46):
            g.cleared = stage - 1
            self.battle("adventure")
            if stage in (1, 16, 31):
                previous = None
            self.assertEqual(g.pool, 16 <= stage <= 30)
            self.assertEqual(g.night, stage >= 31)
            self.assertEqual(any("snorkel" in w["zombies"] for w in g.waves.table), g.pool)
            self.assertEqual(g.is_water(2), g.pool)
            self.assertEqual(g.sun, 250 if g.pool else 300 if g.night else 200)
            w = g.waves
            self.assertEqual(w.wave_count, C.STAGE_WAVES[stage - 1])
            if previous:
                self.assertLessEqual(w.timer, previous[0])
                self.assertGreater(w.total, previous[1])
                self.assertLess(w.table[1]["gap"], previous[2])
            previous = (w.timer, w.total, w.table[1]["gap"])
            w.update(w.timer, g)
            self.assertEqual(w.combat_time, 0)
            self.assertEqual(len(w.queue), 1 if stage <= 2 else 2)
            for i, wave in enumerate(w.table):
                self.assertEqual(w.index, i)
                self.assertGreater(wave["gap"], 0)
                for _ in range(wave["limit"]):
                    w.update(10, g)
                w.update(1, g)
                self.assertEqual(len(g.live_zombies()), wave["limit"])
                self.assertLessEqual(wave["limit"], 10)
                while w.queue:
                    g.zombies.clear()
                    w.update(10, g)
                    self.assertEqual(len(g.live_zombies()), 1)
                if i < 2:
                    w.update(10, g)
                    self.assertEqual(w.index, i)
                g.zombies.clear()
                w.update(w.rest, g)
            self.assertTrue(w.finished)
            self.assertEqual(w.progress, 1)

    def test_campaign_rewards_and_chapter_transitions(self):
        g = self.g
        g.cleared = 0
        g.start("adventure")
        for stage in range(1, 46):
            self.assertEqual((g.stage, g.cleared), (stage, stage - 1))
            self.assertTrue(set(g.cards()).issubset(g.unlocked))
            if stage == 16:
                self.assertEqual(set(g.unlocked) - set(C.LAND_PLANT_ORDER), {"lilypad", "sparkreed", "shellroot"})
                self.assertIn("sparkreed", g.cards())
            if stage == 31:
                self.assertEqual(set(g.unlocked) - set(C.LAND_PLANT_ORDER), {"moonbud", "stardust", "dreambell"})
                self.assertIn("moonbud", g.cards())
                g.toggle_card("starfall")
                self.assertNotIn("starfall", g.cards())
            if stage in (30, 45):
                self.assertEqual(set(g.unlocked), set(g.catalog))
            g.pick_action("recommend")
            g.begin_battle()
            g.win()
            self.assertEqual(g.save["cleared"], stage)
            if stage in (15, 30, 45):
                g.draw()
            g.start()
        self.assertEqual((g.stage, g.latest_stage), (45, 45))
        g.choose_stage(15)
        g.begin_battle()
        g.win()
        self.assertIsNone(g.reward)
        self.assertEqual(g.cleared, 45)

    def test_stage_map_locks_and_remembers_chapter_decks(self):
        g = self.g
        g.cleared = 30
        g.start("adventure")
        g.toggle_card("moonbud")
        g.on_key(pygame.K_g)
        g.draw()
        g.on_mouse_down(ui.stage_rect(32).center, 1)
        self.assertTrue(g.map_open)
        self.assertEqual(g.stage, 31)
        for stage, scene in ((16, "pool"), (1, "lawn"), (31, "night")):
            g.on_mouse_down(ui.stage_rect(stage).center, 1)
            self.assertFalse(g.map_open)
            self.assertEqual((g.stage, g.scene), (stage, scene))
            self.assertTrue(set(g.cards()).issubset(g.unlocked))
            if stage != 31:
                g.on_mouse_down(ui.pick_buttons(g)["map"].center, 1)
        self.assertEqual(g.cards(), ["moonbud"])
        self.assertEqual(g.cleared, 30)

    def night_plant(self, key):
        g = self.g
        g.start("night")
        g.toggle_card(key)
        g.begin_battle()
        g.select_seed(key)
        self.assertTrue(g.try_plant(3, 2))
        return g.grid[2][3]

    def test_night_plants_fight_at_all_biting_offsets(self):
        g = self.g
        for key in C.NIGHT_PLANTS:
            if C.PLANTS[key].sun_interval:
                continue
            for dx in (-32, -18, 0, 62):
                with self.subTest(key=key, dx=dx):
                    p = self.night_plant(key)
                    z = Zombie(g, "normal", 2, hp_mult=1.59)
                    z.x = p.cx + dx
                    g.zombies.append(z)
                    self.tick(1, fps=20)
                    self.assertLess(z.hp, z.max_hp)
                    self.tick(19, fps=20)
                    self.assertTrue(z.dead)
                    self.assertFalse(p.dead)

    def test_producers_harvest_without_combat_and_never_attack(self):
        g = self.g
        for key, wait, count, bonus in (("moonbud", 4, 1, 3), ("clover", 7, 2, 4), ("sunflower", 5.5, 1, 3)):
            with self.subTest(key=key):
                p = self.night_plant(key)
                self.assertFalse(p.spec.belt_weight or p.spec.damage or p.spec.fire_interval)
                self.tick(wait - 0.25, fps=4)
                self.assertFalse(g.suns)
                g.update(0.25)
                self.assertEqual(len(g.suns), count)
                self.assertTrue(all(s.value == 25 for s in g.suns))
                g.suns.clear()
                z = Zombie(g, "normal", 2)
                z.x = p.cx + 10
                g.zombies.append(z)
                g.food = 1
                g.elapsed = 24
                before = p.timer
                g.use_food(3, 2)
                g.use_food(3, 2)
                self.assertEqual((g.food, p.timer, len(g.suns)), (0, before, bonus))
                self.tick(2, fps=20)
                self.assertLess(p.hp, p.max_hp)
                self.assertEqual(z.hp, z.max_hp)
                self.assertFalse(g.shots or g.peas or g.moonlit(p))
                self.assertEqual(len(set(round(s.x) for s in g.suns)), bonus)
                g.use_shovel(3, 2)
                p.update(20)
                self.assertEqual(len(g.suns), bonus)

    def test_starfall_locks_positions_at_launch_and_counts_overlaps_once(self):
        g = self.g
        p = self.night_plant("starfall")
        g.elapsed = 11.9
        for dx in (200, 230):
            z = Zombie(g, "normal", 0)
            z.x = p.cx + dx
            g.zombies.append(z)
        g.update(0.05)
        first, second = g.zombies
        first.x += 150
        newcomer = Zombie(g, "normal", 0)
        newcomer.x = p.cx + 215
        g.zombies.append(newcomer)
        g.state = "paused"
        g.update(5)
        self.assertEqual(g.shots[0].elapsed, 0)
        g.state = "playing"
        self.tick(0.4, fps=20)
        self.assertEqual(g.moon_row, 1)
        self.assertEqual(second.hp, second.max_hp)
        g.update(0.05)
        self.assertEqual([z.max_hp - z.hp for z in g.zombies], [0, 76, 76])
        self.assertFalse(g.shots)

    def test_chain_switches_targets_after_kill_and_does_not_repeat(self):
        g = self.g
        p = self.night_plant("firefly")
        for row, dx in ((2, 120), (2, 180), (3, 130), (3, 220), (2, 510)):
            z = Zombie(g, "normal", row)
            z.x = p.cx + dx
            g.zombies.append(z)
        p.update(0.05)
        self.assertTrue(all(z.hp == z.max_hp for z in g.zombies))
        self.assertTrue(g.shots[0].advance(0.18))
        self.assertEqual(g.zombies[0].hp, 140)
        g.zombies[1].take_damage(500)
        self.assertTrue(g.shots[0].advance(0.01))
        self.land_shots()
        self.assertEqual([z.hp for z in g.zombies[2:]], [140, 140, 200])

    def test_eclipse_ticks_cancel_when_uprooted_and_new_round_clears_shots(self):
        g = self.g
        p = self.night_plant("eclipse")
        z = Zombie(g, "giant", 2)
        z.x = p.cx + 200
        g.zombies.append(z)
        g.update(0.05)
        self.assertEqual(z.hp, z.max_hp)
        g.update(0.2)
        self.assertEqual(z.max_hp - z.hp, 66)
        g.use_shovel(3, 2)
        g.update(0.5)
        self.assertEqual(z.max_hp - z.hp, 66)
        self.assertFalse(g.shots)
        self.assertTrue(self.plant(3, 2, "needle"))
        g.update(0.05)
        self.assertTrue(g.shots)
        g.start("pool")
        self.assertFalse(g.shots)

    def test_coverage_follows_moon_and_clips_at_edges(self):
        g = self.g
        self.battle("night")
        self.assertEqual(g.coverage("moonbud", 1, 1), [])
        self.assertEqual(g.coverage("glowlamp", 8, 0), [(0, 7, 8), (1, 7, 8)])
        self.assertEqual(g.coverage("starfall", 3, 2), [(2, 3, 8), (0, 3, 8)])
        g.elapsed = 24
        self.assertEqual(g.coverage("starfall", 3, 2), [(2, 3, 8)])
        self.assertEqual(g.coverage("watchvine", 0, 0), [(0, 0, 1)])
        self.assertEqual(set(C.PLANTS), set(C.PLANT_ROLES))

    def test_night_production_and_moonlight(self):
        g = self.g
        g.to_menu()
        g.on_key(pygame.K_5)
        self.assertEqual(g.catalog, C.NIGHT_CATALOG)
        g.pick_action("recommend")
        g.begin_battle()
        self.tick(12, fps=4)
        self.assertFalse(g.suns)
        self.assertEqual(g.moon_row, 1)
        g.state = "paused"
        self.tick(12, fps=4)
        self.assertEqual(g.moon_row, 1)
        p = self.night_plant("moonbud")
        self.tick(4, fps=4)
        self.assertEqual(len(g.suns), 1)
        g.collect_sun(g.suns[0])
        self.assertEqual(g.sun, 275)
        self.tick(8, fps=4)
        self.assertEqual(len(g.suns), 1)
        g.food = 1
        g.use_food(p.col, p.row)
        self.assertEqual(len(g.suns), 4)
        self.assertEqual(p.boost, 1.2)

    def test_night_hits_and_special_effects(self):
        g = self.g
        patterns = {
            "stardust": [13, 0, 0, 0, 0],
            "dreambell": [36, 18, 0, 18, 0],
            "glowlamp": [66, 66, 0, 0, 0],
            "duskfern": [16, 16, 16, 0, 0],
            "watchvine": [44, 44, 0, 0, 0],
            "firefly": [60, 60, 0, 60, 0],
            "eclipse": [0, 0, 200, 0, 0],
            "starfall": [76, 76, 0, 0, 76],
        }
        for key, damage in patterns.items():
            with self.subTest(key=key):
                p = self.night_plant(key)
                p.hp -= 100
                for dx, row in ((70, 2), (90, 2), (240, 2), (120, 3), (180, 0)):
                    z = Zombie(g, "giant" if dx == 240 else "normal", row)
                    z.x = p.cx + dx
                    g.zombies.append(z)
                p.update(0.05)
                g.draw()
                self.land_shots()
                self.assertEqual([z.max_hp - z.hp for z in g.zombies], damage)
                self.assertEqual(g.zombies[0].slow > 0, key == "duskfern")
                self.assertEqual(p.hp, p.max_hp - (40 if key == "watchvine" else 100))
                g.food = 1
                g.use_food(p.col, p.row)
                p.update(0.05)
                self.land_shots()
                self.assertEqual(g.zombies[0].rooted > 0, key == "dreambell")
                if key == "stardust":
                    self.assertLess(g.zombies[2].hp, g.zombies[2].max_hp)
                g.draw()

    def test_lamp_and_moonlight_do_not_stack(self):
        g = self.g
        p = self.night_plant("stardust")
        self.assertTrue(self.plant(2, 1, "glowlamp"))
        z = Zombie(g, "normal", p.row)
        z.x = p.cx + 130
        g.zombies.append(z)
        p.update(0.05)
        self.land_shots()
        self.assertEqual(z.max_hp - z.hp, 19)
        g.elapsed = 24
        p.update(0.15)
        self.land_shots()
        self.assertEqual(z.max_hp - z.hp, 38)
        g.elapsed = 60
        self.assertEqual(g.moon_row, 0)
        self.assertTrue(self.plant(0, 4, "eclipse"))
        self.assertTrue(self.plant(1, 4, "moonbud"))
        self.assertFalse(g.moonlit(g.grid[4][0]))
        g.food = 1
        g.use_food(2, 1)
        self.assertTrue(g.moonlit(g.grid[4][0]))
        self.assertFalse(g.moonlit(g.grid[4][1]))

    def test_adventure_pressure_pauses_and_caps(self):
        g = self.g
        w = g.waves
        w.update(w.timer, g)
        initial = w.hp_mult
        w.update(0.25, g)
        first = g.zombies[0]
        hp = first.max_hp
        g.state = "paused"
        self.tick(5)
        self.assertEqual(w.combat_time, 0.25)
        g.state = "playing"
        w.update(89.75, g)
        self.assertAlmostEqual(w.hp_mult - initial, 0.075)
        self.assertGreater(g.zombies[-1].max_hp, hp)
        self.assertEqual(first.max_hp, hp)
        self.assertAlmostEqual(w.spawn_timer, w.table[0]["gap"] * 0.91)
        w.update(190, g)
        self.assertAlmostEqual(w.hp_mult - initial, 0.15)
        g.start()
        self.assertEqual(g.waves.combat_time, 0)

    def test_pool_water_requires_lilypad_and_shovel_layers(self) -> None:
        g = self.g
        self.battle("pool")
        g.sun = 9999
        g.selected = "peashooter"
        self.assertFalse(g.try_plant(2, 2), "water needs a lily pad first")
        self.assertIsNone(g.lily_grid[2][2])

        g.selected = "lilypad"
        self.assertFalse(g.try_plant(2, 0), "lily pad cannot be planted on land")
        self.assertTrue(g.try_plant(2, 2))
        lily = g.lily_grid[2][2]
        self.assertIsNotNone(lily)
        self.assertIsNone(g.grid[2][2])
        self.assertIn(lily, g.lilies)

        self.assertTrue(self.plant(2, 2, "peashooter"))
        carrot = g.grid[2][2]
        self.assertIsNotNone(carrot)
        self.assertIs(g.lily_grid[2][2], lily)

        # 铲除上方植物时保留睡莲，再铲一次才移走睡莲
        g.use_shovel(2, 2)
        self.assertIsNone(g.grid[2][2])
        self.assertIs(g.lily_grid[2][2], lily)
        g.use_shovel(2, 2)
        self.assertIsNone(g.lily_grid[2][2])
        self.assertNotIn(lily, g.lilies)

        # 上方植物被啃死后睡莲仍在，僵尸会接着啃睡莲
        g.cooldowns["wallnut"] = 0.0
        self.assertTrue(self.plant(3, 3, "lilypad"))
        g.cooldowns["wallnut"] = 0.0
        self.assertTrue(self.plant(3, 3, "wallnut"))
        wall = g.grid[3][3]
        z = Zombie(g, "normal", 3)
        z.x = wall.cx + 40
        g.zombies.append(z)
        wall.take_damage(wall.hp)
        self.tick(0.2)
        self.assertIsNone(g.grid[3][3])
        lily3 = g.lily_grid[3][3]
        self.assertIsNotNone(lily3)
        self.tick(2.0)
        self.assertLess(lily3.hp, lily3.max_hp, "zombie keeps eating the lily pad")

    def test_pool_lilypad_plant_food_fills_empty_water_in_lane(self) -> None:
        g = self.g
        self.battle("pool")
        self.assertTrue(self.plant(0, 2, "lilypad"))
        lily = g.lily_grid[2][0]
        g.food = 1
        g.use_food(0, 2)
        self.assertEqual(g.food, 0)
        for col in range(C.COLS):
            self.assertIsNotNone(g.lily_grid[2][col], f"row 2 col {col} should be covered")
        self.assertIsNone(g.lily_grid[3][0], "other water lane is untouched")
        self.assertGreater(lily.boost, 0.0)

    def test_pool_snorkel_submerged_until_eating(self) -> None:
        g = self.g
        self.battle("pool")
        self.assertTrue(self.plant(0, 2, "lilypad"))
        self.assertTrue(self.plant(0, 2, "peashooter"))
        self.assertTrue(self.plant(4, 2, "lilypad"))
        self.assertTrue(self.plant(4, 2, "wallnut"))
        wall = g.grid[2][4]

        z = Zombie(g, "snorkel", 2)
        z.x = C.BOARD_X + 6 * C.CELL_W
        g.zombies.append(z)
        self.assertTrue(z.submerged)
        self.assertFalse(g.grid[2][0].has_target(), "submerged snorkel should not be targeted")

        # 豌豆会从潜行中的潜水僵尸身上穿过
        pea = Pea(g, z.x - 20, C.lane_center(2) - 16, 2, 20)
        pea.update(0.01)
        self.assertFalse(pea.dead)
        self.assertEqual(z.hp, z.max_hp)

        # 靠近植物浮出水面啃食后，才会受到射手攻击
        z.x = wall.cx + 40
        self.tick(0.2)
        self.assertTrue(z.eating)
        self.assertFalse(z.submerged)
        self.assertTrue(g.grid[2][0].has_target())
        self.tick(2.0)
        self.assertLess(z.hp, z.max_hp, "surfaced snorkel can be shot")

    def test_pool_snorkel_spawns_only_in_water_rows(self) -> None:
        g = self.g
        self.battle("pool")
        for _ in range(20):
            g.spawn_zombie("snorkel")
        snorkels = [z for z in g.zombies if z.kind == "snorkel"]
        self.assertEqual(len(snorkels), 20)
        self.assertTrue(all(z.row in C.WATER_ROWS for z in snorkels))
        self.assertTrue(all(z.submerged for z in snorkels))

    def test_pool_wave_table_is_valid(self) -> None:
        for wave in POOL_WAVES:
            for kind in wave["zombies"]:
                self.assertIn(kind, C.ZOMBIES)
        self.assertTrue(any("snorkel" in w["zombies"] for w in POOL_WAVES))
        self.assertTrue(any(w.get("flag") for w in POOL_WAVES))
        mgr = WaveManager("pool")
        self.assertIs(mgr.table, POOL_WAVES)
        self.assertEqual(mgr.wave_count, len(POOL_WAVES))

    def test_pool_mode_can_be_cleared(self) -> None:
        g = self.g
        self.battle("pool")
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
