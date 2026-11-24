"""美术冒烟测试：六种大肥鱼姿势都能正常绘制且彼此不同。"""

from __future__ import annotations

import os
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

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


if __name__ == "__main__":
    unittest.main()
