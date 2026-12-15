"""游戏中的实体：阳光、能量豆、粒子、植物、豌豆、僵尸与割草机。"""

from __future__ import annotations

import math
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


# ---------------- 阳光 / 鱼食 ----------------
class Sun:
    """会掉落、可点击收集的小物件：阳光（kind="sun"）或鱼食（kind="food"）。"""

    def __init__(self, x, y, target_y, value=C.SUN_VALUE, falling=True, lifetime=C.SUN_LIFETIME,
                 kind="sun"):
        self.x, self.y = float(x), float(y)
        self.target_y = float(target_y)
        self.value = value
        self.kind = kind
        self.state = "fall" if falling else "idle"
        self.t = random.uniform(0.0, 6.0)
        self.life = lifetime
        self.radius = 22 if kind == "sun" else 17
        self.fly_t = 0.0
        self.origin = (self.x, self.y)
        self.target = (64.0, 44.0) if kind == "sun" else (973.0, 44.0)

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
        if self.kind == "food":
            bob = math.sin(self.t * 3.0) * 2.0 if self.state == "idle" else 0.0
            assets.draw_food_icon(surf, self.x, self.y + bob, self.radius * scale, self.t)
        else:
            assets.draw_sun_icon(surf, self.x, self.y, self.t, self.radius, scale)


# ---------------- 倒地的僵尸 / 火焰 ----------------
class Corpse:
    """僵尸被打倒后向后仰倒并淡出。"""

    def __init__(self, kind: str, x: float, feet_y: float, raged: bool = False, row: int = 0):
        self.img, self.anchor = assets.zombie_snapshot(kind, raged)
        self.x, self.y = x, feet_y
        self.t = 0.0
        self.life = 0.75
        self.row = row

    def update(self, dt):
        self.t += dt
        self.life -= dt

    def draw(self, surf):
        k = min(1.0, self.t / 0.45)
        ang = 88.0 * (1 - (1 - k) ** 2)
        alpha = int(255 * max(0.0, min(1.0, self.life / 0.4)))
        img = pygame.transform.rotate(self.img, -ang)
        img.set_alpha(alpha)
        # 绕脚底旋转：算出贴图中心相对脚底的偏移再旋转同样的角度
        cx = self.img.get_width() / 2 - self.anchor[0]
        cy = self.img.get_height() / 2 - self.anchor[1]
        rad = math.radians(ang)
        rx = cx * math.cos(rad) - cy * math.sin(rad)
        ry = cx * math.sin(rad) + cy * math.cos(rad)
        surf.blit(img, img.get_rect(center=(int(self.x + rx), int(self.y + ry))))


class FireWave:
    """火爆大肥鱼喷出的火舌，沿整行向右席卷。"""

    SPEED = 1500.0

    def __init__(self, game, row: int, x0: float):
        self.game = game
        self.row = row
        self.x0 = x0
        self.front = x0
        self.age = 0.0
        self.hit: set[int] = set()
        self.dead = False

    def update(self, dt):
        self.age += dt
        if self.front < C.SCREEN_W + 80:
            self.front += self.SPEED * dt
            for z in self.game.zombies:
                if z.row == self.row and not z.dead and id(z) not in self.hit and z.x <= self.front:
                    self.hit.add(id(z))
                    z.take_damage(C.FIRE_DAMAGE)
                    self.game.burst(z.x, z.y - 10, 10, (255, 170, 60), spread=140, size=3.2)
        if self.age > 1.3:
            self.dead = True

    def draw(self, surf):
        base_y = C.lane_center(self.row) + 38
        x = self.x0
        i = 0
        while x < min(self.front, C.SCREEN_W + 20):
            local = self.age - (x - self.x0) / self.SPEED
            if local >= 0:
                fade = max(0.0, 1.0 - local / 0.95)
                h = (34 + 22 * (0.5 + 0.5 * math.sin(self.age * 24 + i * 1.7))) * fade
                if h > 3:
                    w = 15 * (0.4 + 0.6 * fade)
                    sway = math.sin(self.age * 18 + i) * 4
                    pygame.draw.polygon(surf, (255, 120, 36), [
                        (x - w, base_y), (x - w * 0.5 + sway * 0.3, base_y - h * 0.55),
                        (x + sway, base_y - h), (x + w * 0.5, base_y - h * 0.5), (x + w, base_y)])
                    pygame.draw.polygon(surf, (255, 214, 92), [
                        (x - w * 0.55, base_y), (x + sway * 0.7, base_y - h * 0.68), (x + w * 0.55, base_y)])
            x += 24
            i += 1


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
        self.boost = 0.0        # 吃了鱼食后的加持剩余时间
        self._sparkle = 0.0

    def aux(self) -> float:
        """传给绘制函数的附加状态（地雷装填进度 / 食人鱼咀嚼）。"""
        return 0.0

    def update(self, dt: float):
        self.t += dt
        if self.flash > 0:
            self.flash = max(0.0, self.flash - dt * 4)
        if self.boost > 0:
            self.boost = max(0.0, self.boost - dt)
            self._sparkle -= dt
            if self._sparkle <= 0:
                self._sparkle = 0.12
                self.game.particles.append(Particle(
                    self.cx + random.uniform(-26, 26), self.cy + random.uniform(10, 40),
                    random.uniform(-10, 10), random.uniform(-70, -30), 0.5,
                    (150, 255, 170), 2.6))

    def feed(self):
        """吃鱼食：默认加持一段时间，子类可以覆盖出更夸张的效果。"""
        self.boost = C.BOOST_TIME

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
        self.game.burst(self.cx, self.cy, 10, (108, 188, 62), spread=90)

    def draw(self, surf):
        if self.boost > 0:
            pulse = 0.5 + 0.5 * math.sin(self.t * 9.0)
            pygame.draw.ellipse(surf, (150, 255, 170), (self.cx - 36, self.cy + 32, 72, 22), 2 + int(pulse * 2))
        assets.draw_plant(surf, self.kind, self.cx, self.cy, self.t, self.hp / self.max_hp,
                          self.flash, aux=self.aux())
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

    def feed(self):
        super().feed()
        self.boost = 1.2
        for _ in range(3):
            self.game.spawn_sun_from_plant(self)


class Shooter(Plant):
    BOOST_RATE = 3.0

    def __init__(self, game, col, row):
        super().__init__(game, col, row)
        self.timer = random.uniform(0.15, 0.55)
        self.pending = 0.0
        self.pending_shots = 0

    def lanes(self) -> tuple[int, ...]:
        return (self.row,)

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
            rate = self.BOOST_RATE if self.boost > 0 else 1.0
            self.timer = self.spec.fire_interval / rate
            self.pending_shots = self.spec.burst - 1
            self.pending = 0.14 / rate
        if self.timer < -1.0:
            self.timer = -1.0

    def has_target(self) -> bool:
        rows = self.lanes()
        for z in self.game.zombies:
            if z.row in rows and not z.dead and z.x > self.cx - 16:
                return True
        return False

    def _shoot(self):
        snow = self.kind == "snowpea"
        for row in self.lanes():
            y = C.lane_center(row) - 16
            self.game.peas.append(Pea(self.game, self.cx + 30, y, row, self.spec.damage, snow=snow))
            for _ in range(3):
                self.game.particles.append(Particle(
                    self.cx + 32, y, random.uniform(30, 90), random.uniform(-40, 40),
                    0.18, (148, 232, 86) if not snow else (196, 240, 255), 2.2,
                ))
        self.game.audio.play("shoot", 0.5)


class Peashooter(Shooter):
    kind = "peashooter"


class SnowPea(Shooter):
    kind = "snowpea"


class Repeater(Shooter):
    kind = "repeater"


class Threepeater(Shooter):
    kind = "threepeater"

    def lanes(self):
        return tuple(r for r in (self.row - 1, self.row, self.row + 1) if 0 <= r < C.ROWS)


class WallNut(Plant):
    kind = "wallnut"

    def feed(self):
        super().feed()
        self.hp = self.max_hp
        self.game.burst(self.cx, self.cy, 12, (150, 255, 170), spread=100)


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

    def take_damage(self, amount: float):
        pass  # 引爆前不可被打断

    def feed(self):
        self.fuse = min(self.fuse, 0.05)


class Jalapeno(Plant):
    kind = "jalapeno"

    def __init__(self, game, col, row):
        super().__init__(game, col, row)
        self.fuse = 0.9

    def update(self, dt):
        super().update(dt)
        if self.dead:
            return
        self.fuse -= dt
        if self.fuse <= 0:
            self.dead = True
            self.game.fire_lane(self.row, self.cx)

    def take_damage(self, amount: float):
        pass  # 引爆前不可被打断

    def feed(self):
        self.fuse = min(self.fuse, 0.05)


class Mine(Plant):
    kind = "mine"

    def __init__(self, game, col, row):
        super().__init__(game, col, row)
        self.arm = 0.0
        self.armed = False

    def aux(self):
        return 1.0 if self.armed else self.arm

    def feed(self):
        self.arm = 1.0
        self.armed = True

    def _detonate(self):
        if self.dead:
            return
        self.dead = True
        self.game.explode_mine(self)

    def take_damage(self, amount: float):
        if self.armed and not self.dead:
            self._detonate()
            return
        super().take_damage(amount)

    def update(self, dt):
        super().update(dt)
        if self.dead:
            return
        if not self.armed:
            self.arm = min(1.0, self.arm + dt / C.MINE_ARM_TIME)
            if self.arm >= 1.0:
                self.armed = True
                self.game.burst(self.cx, self.cy + 28, 10, (170, 120, 80), spread=90, size=3)
                self.game.audio.play("plant", 0.5)
            else:
                return
        for z in self.game.zombies:
            if z.row == self.row and not z.dead and not z.jumping and self.cx - 56 <= z.x <= self.cx + 70:
                self._detonate()
                return


class Chomper(Plant):
    kind = "chomper"

    def __init__(self, game, col, row):
        super().__init__(game, col, row)
        self.chew = 0.0

    def aux(self):
        return 1.0 if self.chew > 0 else 0.0

    def feed(self):
        super().feed()
        self.chew = min(self.chew, 0.2)

    def update(self, dt):
        super().update(dt)
        if self.dead:
            return
        if self.chew > 0:
            self.chew = max(0.0, self.chew - dt * (3.0 if self.boost > 0 else 1.0))
            return
        target = None
        for z in self.game.zombies:
            if z.row == self.row and not z.dead and not z.jumping and \
                    self.cx - 10 <= z.x <= self.cx + C.CHOMP_RANGE:
                if target is None or z.x < target.x:
                    target = z
        if target is None:
            return
        self.game.audio.play("chomp", 0.8)
        if target.spec.smash > 0:  # 巨人太大，吞不下，只能咬一口
            target.take_damage(C.CHOMP_VS_GIANT)
            self.chew = 2.5
            self.game.burst(target.x - 10, target.y - 10, 8, (200, 60, 70), spread=100)
        else:
            self.game.swallow(target)
            self.chew = C.CHOMP_TIME


PLANT_CLASSES = {
    "sunflower": Sunflower,
    "peashooter": Peashooter,
    "wallnut": WallNut,
    "snowpea": SnowPea,
    "repeater": Repeater,
    "cherrybomb": CherryBomb,
    "mine": Mine,
    "chomper": Chomper,
    "threepeater": Threepeater,
    "jalapeno": Jalapeno,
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
            color = (180, 236, 255) if self.snow else (136, 222, 74)
            self.game.burst(self.x + 6, self.y, 6, color, spread=76, size=2.6)
            self.dead = True
        elif self.x > C.SCREEN_W + 30:
            self.dead = True

    def draw(self, surf):
        assets.draw_bubble(surf, self.x, self.y, self.t, self.snow)


# ---------------- 僵尸 ----------------
JUMP_TIME = 0.8
JUMP_DIST = C.CELL_W * 1.25


class Zombie:
    def __init__(self, game, kind: str, row: int, hp_mult: float = 1.0):
        spec = C.ZOMBIES[kind]
        self.game = game
        self.kind = kind
        self.spec = spec
        self.row = row
        self.x = C.ZOMBIE_SPAWN_X + random.uniform(0, 60)
        self.y = C.lane_center(row) + 8
        self.max_hp = float(spec.hp) * hp_mult
        self.hp = self.max_hp
        self.rage_hp = spec.rage_below * hp_mult
        self.speed = spec.speed * random.uniform(0.92, 1.08)
        self.t = random.uniform(0.0, 10.0)
        self.flash = 0.0
        self.slow = 0.0
        self.eating = False
        self.dead = False
        self.swallowed = False
        self.raged = False
        self.pole = spec.jumper
        self.jumping = False
        self.jump_t = 0.0
        self.jump_from = 0.0
        self.jump_y = 0.0
        self.smash_timer = spec.smash_interval * 0.5 if spec.smash else 0.0

    def update(self, dt):
        self.t += dt
        if self.flash > 0:
            self.flash = max(0.0, self.flash - dt * 4)
        if self.slow > 0:
            self.slow = max(0.0, self.slow - dt)
        if self.dead:
            return

        factor = C.SLOW_FACTOR if self.slow > 0 else 1.0
        if self.jumping:  # 撑杆跳在空中，不受阻挡
            self.jump_t += dt * factor
            k = min(1.0, self.jump_t / JUMP_TIME)
            self.x = self.jump_from - JUMP_DIST * k
            self.jump_y = -math.sin(math.pi * k) * 52
            if k >= 1.0:
                self.jumping = False
                self.pole = False
                self.jump_y = 0.0
            return

        target = self._plant_in_mouth()
        if target is not None:
            if self.pole:  # 撑杆僵尸：遇到第一株植物就起跳
                self.jumping = True
                self.jump_t = 0.0
                self.jump_from = self.x
                self.eating = False
                self.game.audio.play("jump", 0.5)
                return
            self.eating = True
            if self.spec.smash > 0:
                self.smash_timer -= dt * factor
                if self.smash_timer <= 0:
                    self.smash_timer = self.spec.smash_interval
                    target.take_damage(self.spec.smash)
                    self.game.shake = max(self.game.shake, 0.22)
                    self.game.audio.play("hit", 0.7)
                    self.game.burst(target.cx, target.cy + 20, 10, (150, 120, 84), spread=120, size=3.2)
            else:
                target.take_damage(C.ZOMBIE_ATTACK_DPS * dt)
        else:
            self.eating = False
            speed = self.speed
            if self.pole:
                speed = self.spec.run_speed
            elif self.raged:
                speed *= self.spec.rage_speed
            self.x -= speed * factor * dt

    @property
    def smash_phase(self) -> float:
        if not self.spec.smash:
            return 0.0
        return 1.0 - max(0.0, self.smash_timer) / self.spec.smash_interval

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
        elif not self.raged and self.rage_hp and self.hp <= self.rage_hp:
            self.raged = True
            self.game.on_zombie_rage(self)

    def kill(self):
        if self.dead:
            return
        self.dead = True
        self.game.on_zombie_killed(self)

    def draw(self, surf):
        assets.draw_zombie(surf, self.x, self.y, self.kind, self.t, self.eating,
                           self.slow > 0, self.flash, max(0.0, self.hp / self.max_hp),
                           raged=self.raged, pole=self.pole, jump=self.jump_y,
                           smash=self.smash_phase)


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
