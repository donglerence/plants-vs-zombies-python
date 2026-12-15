"""美术冒烟测试：十种经典植物、七种僵尸与 UI 图标都能正常 2.5D 绘制且彼此不同。"""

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


if __name__ == "__main__":
    unittest.main()
