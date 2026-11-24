"""游戏中的实体：阳光、粒子、大肥鱼、泡泡、僵尸与割草机。"""

from __future__ import annotations

import random

import pygame

from . import assets
from . import config as C


# ---------------- 视觉特效 ----------------
class Particle:
    __slots__ = ("x", "y", "vx", "vy", "life", "max_life", "color", "size", "gravity")

    def __init__(self, x, y, vx, vy, life, color, size=3.0, gravity=0.0):
        self.x, self.y = x, y
        self.vx, self.vy = vx, vy
        self.life = self.max_life = life
        self.color = color
        self.size = size
        self.gravity = gravity

    def update(self, dt):
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.vy += self.gravity * dt
        self.vx *= 0.99
        self.life -= dt

    def draw(self, surf):
        k = max(0.0, self.life / self.max_life)
        r = max(1, int(self.size * (0.4 + 0.6 * k)))
        pygame.draw.circle(surf, self.color, (int(self.x), int(self.y)), r)


class FloatingText:
    def __init__(self, content, x, y, color=C.WHITE, size=22, life=1.0, vy=-34):
        self.img = assets.font(size, True).render(content, True, color)
        self.x, self.y = x, y
        self.life = self.max_life = life
        self.vy = vy

    def update(self, dt):
        self.y += self.vy * dt
        self.vy *= 0.94
        self.life -= dt

    def draw(self, surf):
        alpha = int(255 * max(0.0, min(1.0, self.life / self.max_life * 1.4)))
        self.img.set_alpha(alpha)
        surf.blit(self.img, self.img.get_rect(center=(int(self.x), int(self.y))))


# ---------------- 阳光 ----------------
class Sun:
    def __init__(self, x, y, target_y, value=C.SUN_VALUE, falling=True, lifetime=C.SUN_LIFETIME):
        self.x, self.y = float(x), float(y)
        self.target_y = float(target_y)
        self.value = value
        self.state = "fall" if falling else "idle"
        self.t = random.uniform(0.0, 6.0)
        self.life = lifetime
        self.radius = 22
        self.fly_t = 0.0
        self.origin = (self.x, self.y)
        self.target = (76.0, 58.0)

    def update(self, dt):
        self.t += dt
        if self.state == "fall":
            self.y += C.SUN_FALL_SPEED * dt
            if self.y >= self.target_y:
                self.y = self.target_y
                self.state = "idle"
        elif self.state == "idle":
            self.life -= dt
            if self.life <= 0:
                self.state = "gone"
        elif self.state == "collect":
            self.fly_t += dt / 0.32
            k = min(1.0, self.fly_t)
            ease = 1 - (1 - k) ** 3
            self.x = self.origin[0] + (self.target[0] - self.origin[0]) * ease
            self.y = self.origin[1] + (self.target[1] - self.origin[1]) * ease
            if k >= 1:
                self.state = "gone"

    def contains(self, pos) -> bool:
        if self.state in ("gone", "collect"):
            return False
        dx, dy = pos[0] - self.x, pos[1] - self.y
        return dx * dx + dy * dy <= (self.radius + 10) ** 2

    def collect(self):
        if self.state in ("gone", "collect"):
            return
        self.origin = (self.x, self.y)
        self.state = "collect"
        self.fly_t = 0.0

    def draw(self, surf):
        if self.state == "gone":
            return
        if self.state == "idle" and self.life < 2.0 and int(self.life * 6) % 2 == 0:
            return
        scale = 1.0
        if self.state == "collect":
            scale = max(0.2, 1.0 - self.fly_t * 0.55)
        assets.draw_sun_icon(surf, self.x, self.y, self.t, self.radius, scale)


# ---------------- 植物 ----------------
class Plant:
    kind = ""

    def __init__(self, game, col: int, row: int):
        spec = C.PLANTS[self.kind]
        self.game = game
        self.spec = spec
        self.col, self.row = col, row
        self.cx, self.cy = C.cell_center(col, row)
        self.max_hp = float(spec.hp)
        self.hp = self.max_hp
        self.t = random.uniform(0.0, 3.0)
        self.flash = 0.0
        self.dead = False

    def update(self, dt: float):
        self.t += dt
        if self.flash > 0:
            self.flash = max(0.0, self.flash - dt * 4)

    def take_damage(self, amount: float):
        if self.dead:
            return
        self.hp -= amount
        if self.flash < 0.15:
            self.flash = 1.0
        if self.hp <= 0:
            self.hp = 0.0
            self.dead = True
            self.on_death()

    def on_death(self):
        self.game.burst(self.cx, self.cy, 10, (126, 158, 255), spread=90)

    def draw(self, surf):
        assets.draw_plant(surf, self.kind, self.cx, self.cy, self.t, self.hp / self.max_hp, self.flash)
        if self.hp < self.max_hp:
            bar = pygame.Rect(self.cx - 20, self.cy + 47, 40, 4)
            pygame.draw.rect(surf, (52, 40, 26), bar, border_radius=2)
            fill = bar.copy()
            fill.width = max(1, int(bar.width * self.hp / self.max_hp))
            ratio = self.hp / self.max_hp
            color = C.HP_GREEN if ratio > 0.5 else (C.GOLD if ratio > 0.25 else C.HP_RED)
            pygame.draw.rect(surf, color, fill, border_radius=2)


class Sunflower(Plant):
    kind = "sunflower"

    def __init__(self, game, col, row):
        super().__init__(game, col, row)
        self.timer = self.spec.sun_interval * 0.55

    def update(self, dt):
        super().update(dt)
        self.timer -= dt
        if self.timer <= 0:
            self.timer = self.spec.sun_interval
            self.game.spawn_sun_from_plant(self)


class Shooter(Plant):
    def __init__(self, game, col, row):
        super().__init__(game, col, row)
        self.timer = random.uniform(0.15, 0.55)
        self.pending = 0.0
        self.pending_shots = 0

    def update(self, dt):
        super().update(dt)
        if self.pending_shots > 0:
            self.pending -= dt
            if self.pending <= 0:
                self.pending_shots -= 1
                self._shoot()
                self.pending = 0.14
        self.timer -= dt
        if self.timer <= 0 and self.has_target():
            self._shoot()
            self.timer = self.spec.fire_interval
            self.pending_shots = self.spec.burst - 1
            self.pending = 0.14
        if self.timer < -1.0:
            self.timer = -1.0

    def has_target(self) -> bool:
        for z in self.game.zombies:
            if z.row == self.row and not z.dead and z.x > self.cx - 16:
                return True
        return False

    def _shoot(self):
        snow = self.kind == "snowpea"
        self.game.peas.append(Pea(self.game, self.cx + 30, self.cy - 16, self.row,
                                  self.spec.damage, snow=snow))
        self.game.audio.play("shoot", 0.5)
        for _ in range(3):
            self.game.particles.append(Particle(
                self.cx + 32, self.cy - 16,
                random.uniform(30, 90), random.uniform(-40, 40),
                0.18, (176, 200, 255) if not snow else (210, 240, 255), 2.0,
            ))


class Peashooter(Shooter):
    kind = "peashooter"


class SnowPea(Shooter):
    kind = "snowpea"


class Repeater(Shooter):
    kind = "repeater"


class WallNut(Plant):
    kind = "wallnut"


class CherryBomb(Plant):
    kind = "cherrybomb"

    def __init__(self, game, col, row):
        super().__init__(game, col, row)
        self.fuse = 1.1

    def update(self, dt):
        super().update(dt)
        if self.dead:
            return
        self.fuse -= dt
        if self.fuse <= 0:
            self.dead = True
            self.game.explode(self.cx, self.cy, C.CHERRY_RADIUS, C.CHERRY_DAMAGE)


PLANT_CLASSES = {
    "sunflower": Sunflower,
    "peashooter": Peashooter,
    "wallnut": WallNut,
    "snowpea": SnowPea,
    "repeater": Repeater,
    "cherrybomb": CherryBomb,
}


# ---------------- 泡泡（发射物） ----------------
class Pea:
    def __init__(self, game, x, y, row, damage, snow=False):
        self.game = game
        self.x, self.y = float(x), float(y)
        self.row = row
        self.damage = damage
        self.snow = snow
        self.t = 0.0
        self.dead = False

    def update(self, dt):
        self.t += dt
        self.x += C.PEA_SPEED * dt
        target = None
        for z in self.game.zombies:
            if z.dead or z.row != self.row:
                continue
            if z.x - 28 <= self.x <= z.x + 34:
                if target is None or z.x < target.x:
                    target = z
        if target is not None:
            target.take_damage(self.damage, slow=self.snow)
            self.game.audio.play("hit", 0.35)
            color = (190, 235, 255) if self.snow else (170, 198, 255)
            self.game.burst(self.x + 6, self.y, 5, color, spread=70, size=2.5)
            self.dead = True
        elif self.x > C.SCREEN_W + 30:
            self.dead = True

    def draw(self, surf):
        assets.draw_bubble(surf, self.x, self.y, self.t, self.snow)


# ---------------- 僵尸 ----------------
class Zombie:
    def __init__(self, game, kind: str, row: int):
        spec = C.ZOMBIES[kind]
        self.game = game
        self.kind = kind
        self.spec = spec
        self.row = row
        self.x = C.ZOMBIE_SPAWN_X + random.uniform(0, 60)
        self.y = C.lane_center(row) + 8
        self.max_hp = float(spec.hp)
        self.hp = self.max_hp
        self.speed = spec.speed * random.uniform(0.92, 1.08)
        self.t = random.uniform(0.0, 10.0)
        self.flash = 0.0
        self.slow = 0.0
        self.eating = False
        self.dead = False

    def update(self, dt):
        self.t += dt
        if self.flash > 0:
            self.flash = max(0.0, self.flash - dt * 4)
        if self.slow > 0:
            self.slow = max(0.0, self.slow - dt)
        if self.dead:
            return

        target = self._plant_in_mouth()
        if target is not None:
            self.eating = True
            target.take_damage(C.ZOMBIE_ATTACK_DPS * dt)
        else:
            self.eating = False
            factor = C.SLOW_FACTOR if self.slow > 0 else 1.0
            self.x -= self.speed * factor * dt

    def _plant_in_mouth(self):
        col = C.col_at(self.x - 14)
        if 0 <= col < C.COLS:
            plant = self.game.grid[self.row][col]
            if plant is not None and not plant.dead:
                return plant
        return None

    def take_damage(self, amount, slow=False):
        if self.dead:
            return
        self.hp -= amount
        self.flash = 1.0
        if slow:
            self.slow = C.SLOW_DURATION
        if self.hp <= 0:
            self.kill()

    def kill(self):
        if self.dead:
            return
        self.dead = True
        self.game.on_zombie_killed(self)

    def draw(self, surf):
        assets.draw_zombie(surf, self.x, self.y, self.kind, self.t, self.eating,
                           self.slow > 0, self.flash, max(0.0, self.hp / self.max_hp))


# ---------------- 割草机 ----------------
class LawnMower:
    def __init__(self, game, row: int):
        self.game = game
        self.row = row
        self.x = float(C.MOWER_X)
        self.y = C.lane_center(row) + 30
        self.state = "idle"
        self.t = 0.0

    def trigger(self):
        if self.state == "idle":
            self.state = "running"
            self.t = 0.0
            self.game.audio.play("mower", 0.8)

    def update(self, dt):
        self.t += dt
        if self.state != "running":
            return
        self.x += 820 * dt
        for z in self.game.zombies:
            if z.row == self.row and not z.dead and abs(z.x - self.x) < 66:
                z.kill()
        if self.x > C.SCREEN_W + 80:
            self.state = "done"

    def draw(self, surf):
        if self.state == "done":
            return
        assets.draw_mower(surf, self.x, self.y, self.state == "running", self.t)
