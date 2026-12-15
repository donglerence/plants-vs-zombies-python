"""核心玩法测试：使用 SDL dummy 驱动，无需打开窗口。"""

from __future__ import annotations

import os
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
os.environ.setdefault("PVZ_NO_SAVE", "1")

from pvz import config as C, ui  # noqa: E402
from pvz.entities import Sun, Zombie  # noqa: E402
from pvz.game import Game  # noqa: E402
from pvz.level import ADVENTURE_WAVES, WaveManager, endless_wave  # noqa: E402


class GameTestCase(unittest.TestCase):
    game: Game

    @classmethod
    def setUpClass(cls) -> None:
        cls.game = Game()

    def setUp(self) -> None:
        self.g = self.game
        self.g.start("adventure")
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
        g.start("endless")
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

    def test_every_plant_can_be_planted_and_updated(self) -> None:
        g = self.g
        for i, key in enumerate(C.PLANT_ORDER):
            self.assertTrue(self.plant(i % C.COLS, i // C.COLS, key), key)
        z = Zombie(g, "normal", 4)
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


if __name__ == "__main__":
    unittest.main()
