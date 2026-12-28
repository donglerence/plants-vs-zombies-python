"""美术冒烟测试：全部植物、八种僵尸、泳池场景与 UI 图标都能正常 2.5D 绘制且彼此不同。"""

from __future__ import annotations

import os
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
os.environ.setdefault("PVZ_NO_SAVE", "1")

import pygame  # noqa: E402

from pvz import assets  # noqa: E402
from pvz import config as C  # noqa: E402


class PlantArtTestCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        pygame.init()
        assets.init_fonts()

    def test_every_plant_has_a_distinct_pose(self) -> None:
        frames: dict[str, bytes] = {}
        for key in C.PLANT_ORDER:
            surf = pygame.Surface((C.CELL_W, C.CELL_H), pygame.SRCALPHA)
            assets.draw_plant(surf, key, C.CELL_W / 2, C.CELL_H / 2, t=1.2)
            self.assertGreater(pygame.mask.from_surface(surf).count(), 500)
            frames[key] = pygame.image.tobytes(surf, "RGBA")

        self.assertEqual(len(frames), len(C.PLANT_ORDER))
        keys = list(frames)
        for i, a in enumerate(keys):
            for b in keys[i + 1:]:
                self.assertNotEqual(frames[a], frames[b], f"{a} and {b} look identical")

    def test_attacks_keep_idle_sprites_and_icons_intact(self) -> None:
        surf = pygame.Surface((144, 144), pygame.SRCALPHA)

        def frame(kind, **options):
            surf.fill((0, 0, 0, 0))
            assets.draw_plant(surf, kind, 72, 72, 0.4, **options)
            return pygame.image.tobytes(surf, "RGBA")

        for kind in ("peashooter", "threepeater", "starfall", "shellroot", "watchvine"):
            idle = frame(kind)
            self.assertNotEqual(frame(kind, kick=1), idle, kind)
            self.assertNotEqual(frame(kind, size=0.86), idle, kind)
            self.assertEqual(frame(kind), idle, kind)
        self.assertNotEqual(frame("wallnut", hp_ratio=1.5), frame("wallnut"))

    def test_garden_idle_poses_loop_without_clipping(self) -> None:
        import math
        surface = pygame.Surface((144, 144), pygame.SRCALPHA)
        cell = pygame.Rect(16, 16, 112, 112)
        for kind in C.GARDEN_COLORS:
            for t in (0.0, 0.51, 1.24, 1.72):
                surface.fill((0, 0, 0, 0))
                assets.draw_plant(surface, kind, 72, 72, t)
                self.assertTrue(cell.contains(surface.get_bounding_rect()), kind)
                before = pygame.image.tobytes(surface, "RGBA")
                surface.fill((0, 0, 0, 0))
                assets.draw_plant(surface, kind, 72, 72, t + math.tau/3)
                self.assertEqual(before, pygame.image.tobytes(surface, "RGBA"), kind)

    def test_vault_clears_top_and_keeps_pole_planted(self) -> None:
        image = pygame.Surface((320, 260), pygame.SRCALPHA)
        for x, jump in ((210, 0), (150, -52), (100, -14)):
            image.fill((0, 0, 0, 0))
            assets.draw_zombie(image, x, 169, "pole", jump=jump, pole_base=210)
            self.assertGreater(image.get_at((148, 207)).a, 160)
            if jump == -52:
                self.assertLess(image.get_bounding_rect().top, 169 + 40 - 130)

    def test_cached_sprite_and_bubble_render(self) -> None:
        sprite = assets.plant_sprite("peashooter", 0.5)
        self.assertEqual(sprite.get_size(), (C.CELL_W // 2, C.CELL_H // 2))

        surf = pygame.Surface((80, 40), pygame.SRCALPHA)
        assets.draw_bubble(surf, 20, 20, 0.5)
        assets.draw_bubble(surf, 50, 20, 0.5, snow=True)
        self.assertGreater(pygame.mask.from_surface(surf).count(), 100)

    def test_every_zombie_has_a_distinct_look(self) -> None:
        frames = {}
        for kind in C.ZOMBIES:
            surf = pygame.Surface((300, 260), pygame.SRCALPHA)
            assets.draw_zombie(surf, 150, 150, kind, t=0.7)
            self.assertGreater(pygame.mask.from_surface(surf).count(), 800, kind)
            frames[kind] = pygame.image.tobytes(surf, "RGBA")
        self.assertEqual(len(set(frames.values())), len(C.ZOMBIES))

    def test_giant_is_bigger_than_a_normal_zombie(self) -> None:
        sizes = {}
        for kind in ("normal", "giant"):
            surf = pygame.Surface((400, 360), pygame.SRCALPHA)
            assets.draw_zombie(surf, 200, 240, kind, t=0.7)
            sizes[kind] = pygame.mask.from_surface(surf).get_bounding_rects()[0].height
        self.assertGreater(sizes["giant"], sizes["normal"] * 1.3)

    def test_icons_render_for_every_plant(self) -> None:
        for key in C.PLANT_ORDER:
            icon = assets.plant_icon(key, 56, 50)
            self.assertLessEqual(icon.get_width(), 56 * 1.2)
            self.assertGreater(pygame.mask.from_surface(icon).count(), 300, key)

        surf = pygame.Surface((200, 120), pygame.SRCALPHA)
        assets.draw_sun_icon(surf, 30, 30, 0.2, 20)
        assets.draw_food_icon(surf, 90, 30, 16)
        assets.draw_shovel_icon(surf, 140, 40)
        assets.draw_zombie_head(surf, 30, 90, 10)
        assets.draw_mower(surf, 100, 90)
        self.assertGreater(pygame.mask.from_surface(surf).count(), 1500)

    def test_antialiasing_leaves_soft_edge_pixels(self) -> None:
        surf = pygame.Surface((120, 120), pygame.SRCALPHA)
        assets.draw_sun_icon(surf, 60, 60, 0.0, 22)
        alphas = {surf.get_at((x, 60))[3] for x in range(0, 120)}
        self.assertTrue(any(0 < a < 255 for a in alphas), "edges should be anti-aliased")

    def test_pool_scene_and_pool_entities_render(self) -> None:
        bg = assets.make_background()
        pool_bg = assets.make_pool_background()
        self.assertEqual(pool_bg.get_size(), (C.SCREEN_W, C.SCREEN_H))
        self.assertNotEqual(pygame.image.tobytes(bg, "RGB"), pygame.image.tobytes(pool_bg, "RGB"))

        water = pygame.Surface((C.SCREEN_W, C.SCREEN_H))
        water.fill((30, 120, 170))
        before = pygame.image.tobytes(water, "RGB")
        assets.draw_pool_water(water, 1.2)
        self.assertNotEqual(pygame.image.tobytes(water, "RGB"), before)

        surf = pygame.Surface((200, 200), pygame.SRCALPHA)
        assets.draw_mower(surf, 60, 100, pool=False)
        mower_pixels = pygame.image.tobytes(surf, "RGBA")
        surf.fill((0, 0, 0, 0))
        assets.draw_mower(surf, 60, 100, pool=True)
        self.assertNotEqual(pygame.image.tobytes(surf, "RGBA"), mower_pixels)

        surf = pygame.Surface((300, 260), pygame.SRCALPHA)
        assets.draw_zombie(surf, 150, 150, "normal", 0.7, ducky=True)
        ducky_pixels = pygame.image.tobytes(surf, "RGBA")
        surf.fill((0, 0, 0, 0))
        assets.draw_zombie(surf, 150, 150, "normal", 0.7)
        self.assertNotEqual(pygame.image.tobytes(surf, "RGBA"), ducky_pixels)

        surf = pygame.Surface((300, 260), pygame.SRCALPHA)
        assets.draw_zombie(surf, 150, 150, "snorkel", 0.7, submerged=True)
        self.assertGreater(pygame.mask.from_surface(surf).count(), 80)
        surf.fill((0, 0, 0, 0))
        assets.draw_zombie(surf, 150, 150, "snorkel", 0.7)
        self.assertGreater(pygame.mask.from_surface(surf).count(), 1500)

        icon = pygame.Surface((80, 80), pygame.SRCALPHA)
        assets.draw_water_icon(icon, 40, 40, 14)
        self.assertGreater(pygame.mask.from_surface(icon).count(), 150)


if __name__ == "__main__":
    unittest.main()
