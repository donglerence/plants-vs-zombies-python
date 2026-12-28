"""游戏中的实体：阳光、能量豆、粒子、植物、豌豆、僵尸与割草机。"""

from __future__ import annotations

from functools import partial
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
                 kind="sun", hop=False):
        self.x, self.y = float(x), float(y)
        self.target_y = float(target_y)
        self.value = value
        self.kind = kind
        self.hop = hop
        self.vx = random.uniform(-34.0, 34.0) if hop else 0.0
        self.vy = -140.0 if hop else C.SUN_FALL_SPEED
        self.state = "fall" if (falling or hop) else "idle"
        self.t = random.uniform(0.0, 6.0)
        self.life = lifetime
        self.radius = 22 if kind == "sun" else 17
        self.fly_t = 0.0
        self.origin = (self.x, self.y)
        self.target = (64.0, 44.0) if kind == "sun" else (973.0, 44.0)

    def update(self, dt):
        self.t += dt
        if self.state == "fall":
            if self.hop:
                self.x = max(C.BOARD_X + 20, min(C.BOARD_RIGHT - 20, self.x + self.vx * dt))
                self.vy += 420.0 * dt
                self.y += self.vy * dt
                if self.vy > 0 and self.y >= self.target_y:
                    self.y = self.target_y
                    self.state = "idle"
            else:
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
    """火爆辣椒喷出的整行烈焰，从草坪最左端席卷到最右端，烧毁整行僵尸并融化寒冰减速。"""

    SPEED = 1700.0

    def __init__(self, game, row: int, x0: float):
        self.game = game
        self.row = row
        self.origin = x0
        self.left = x0
        self.right = x0
        self.age = 0.0
        self.hit: set[int] = set()
        self.dead = False

    def update(self, dt):
        self.age += dt
        if self.left > C.BOARD_X - 30:
            self.left = max(C.BOARD_X - 30, self.left - self.SPEED * dt)
        if self.right < C.SCREEN_W + 80:
            self.right = min(C.SCREEN_W + 80, self.right + self.SPEED * dt)
        for z in self.game.zombies:
            if z.row == self.row and not z.dead and id(z) not in self.hit and self.left <= z.x <= self.right:
                self.hit.add(id(z))
                z.slow = 0.0  # 火焰融化寒冰减速
                z.take_damage(C.FIRE_DAMAGE)
                self.game.burst(z.x, z.y - 10, 10, (255, 170, 60), spread=140, size=3.2)
        if self.age > 1.3:
            self.dead = True

    def draw(self, surf):
        base_y = C.lane_center(self.row) + 38
        x = max(C.BOARD_X - 10, self.left)
        end_x = min(self.right, C.SCREEN_W + 20)
        i = 0
        while x < end_x:
            local = self.age - abs(x - self.origin) / self.SPEED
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
        self.action = 0.0

    def aux(self) -> float:
        """传给绘制函数的附加状态（地雷装填进度 / 食人鱼咀嚼）。"""
        return 0.0

    def update(self, dt: float):
        self.t += dt
        self.action = max(0, self.action - dt)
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
        kick = math.sin(math.pi * self.action / 0.18)
        assets.draw_plant(surf, self.kind, self.cx, self.cy, self.t, self.hp / self.max_hp,
                          self.flash, aux=self.aux(), kick=kick)
        if self.hp < self.max_hp:
            bar = pygame.Rect(self.cx - 20, self.cy + 47, 40, 4)
            pygame.draw.rect(surf, (52, 40, 26), bar, border_radius=2)
            fill = bar.copy()
            fill.width = max(1, int(bar.width * min(1.0, self.hp / self.max_hp)))
            ratio = self.hp / self.max_hp
            color = C.HP_GREEN if ratio > 0.5 else (C.GOLD if ratio > 0.25 else C.HP_RED)
            pygame.draw.rect(surf, color, fill, border_radius=2)
        elif self.hp > self.max_hp:
            # 能量豆强化后的超额护甲蓝绿条
            bar = pygame.Rect(self.cx - 20, self.cy + 47, 40, 4)
            pygame.draw.rect(surf, (32, 64, 54), bar, border_radius=2)
            pygame.draw.rect(surf, (112, 246, 206), bar, border_radius=2)
        # 地下土豆雷装填进度 / 大嘴花消化进度
        if self.kind == "mine" and not self.armed:
            bar = pygame.Rect(self.cx - 20, self.cy + 52, 40, 4)
            pygame.draw.rect(surf, (54, 34, 18), bar, border_radius=2)
            fill = bar.copy()
            fill.width = max(1, int(bar.width * min(1.0, self.arm)))
            pygame.draw.rect(surf, (255, 178, 66), fill, border_radius=2)
        elif self.kind == "chomper" and self.chew > 0:
            bar = pygame.Rect(self.cx - 20, self.cy + 52, 40, 4)
            pygame.draw.rect(surf, (46, 20, 66), bar, border_radius=2)
            fill = bar.copy()
            fill.width = max(1, int(bar.width * (1.0 - min(1.0, self.chew / C.CHOMP_TIME))))
            pygame.draw.rect(surf, (198, 126, 250), fill, border_radius=2)


class SunProducer(Plant):
    """Production runs independently of targets, combat buffs and plant food."""

    def __init__(self, kind, game, col, row):
        self.kind = kind
        super().__init__(game, col, row)
        self.cycle = self.spec.sun_interval * (0.55 if kind == "sunflower" else 0.5)
        self.timer = self.cycle

    def update(self, dt):
        super().update(dt)
        if self.dead:
            return
        self.timer -= dt
        while self.timer <= 1e-9:
            self.cycle = self.spec.sun_interval
            self.timer += self.cycle
            self.game.spawn_sun_from_plant(self, 2 if self.kind == "clover" else 1)

    def feed(self):
        self.boost = 1.2
        self.game.spawn_sun_from_plant(self, 4 if self.kind == "clover" else 3)

    def draw(self, surf):
        super().draw(surf)
        bar = pygame.Rect(self.cx - 21, self.cy + 39, 42, 6)
        pygame.draw.rect(surf, (60, 39, 25), bar, border_radius=3)
        bar.inflate_ip(-2, -2)
        bar.width = round(40 * (1 - self.timer / self.cycle))
        pygame.draw.rect(surf, C.GOLD, bar, border_radius=2)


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
            if (z.row in rows and not z.dead and not z.jumping and not z.submerged
                    and self.cx - C.CELL_W / 2 <= z.x <= C.SCREEN_W - 8):
                return True
        return False

    def _shoot(self):
        self.action = 0.18
        snow = self.kind == "snowpea"
        for row in self.lanes():
            target_y = C.lane_center(row) - 16
            # 三线射手的上下两路豌豆从植物本体出发并平滑斜飞分轨入行
            start_y = self.cy - 16 + (row - self.row) * 20 if self.kind == "threepeater" else target_y
            self.game.peas.append(Pea(self.game, self.cx + 30, start_y, row, self.spec.damage,
                                      snow=snow, target_y=target_y, origin=self.cx, source=self.kind))
            for _ in range(3):
                self.game.particles.append(Particle(
                    self.cx + 32, start_y, random.uniform(30, 90), random.uniform(-40, 40),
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
        # 原版能量豆铁甲效果：回满并额外增加 50% 超额护甲
        self.hp = self.max_hp * 1.5
        self.game.burst(self.cx, self.cy, 12, (150, 255, 170), spread=100)


class WaterAttacker(Plant):
    def __init__(self, game, col, row):
        super().__init__(game, col, row)
        self.timer = 0.0
        self.bolt = []
        self.bolt_time = 0.0

    def update(self, dt):
        super().update(dt)
        self.bolt_time -= dt
        self.timer -= dt
        if self.dead or self.timer > 0:
            return
        reed = self.kind == "sparkreed"
        reach = C.SCREEN_W - 8 if reed else self.cx + C.CELL_W * 0.8
        # Include the whole tile, even if the enemy is already biting from the left.
        target = min((z for z in self.game.zombies if z.row == self.row and not z.dead
                      and self.cx - C.CELL_W / 2 <= z.x <= reach), key=lambda z: z.x, default=None)
        if target is None:
            return
        self.action = 0.18
        self.timer = self.spec.fire_interval / (3 if reed and self.boost > 0 else 1)
        color = (120, 250, 255) if reed else (255, 188, 241)
        y = target.y + (20 if target.submerged else -12)
        if reed:
            self.bolt_time = 0.22
            self.bolt = []
            for i in range(13):
                t = i / 12
                jitter = 0 if i in (0, 12) else (-6 if i % 2 else 6)
                self.bolt.append((self.cx + (target.x - self.cx) * t, (self.cy - 23) * (1 - t) + y * t + jitter))
        self.game.burst(target.x, y, 10, color, spread=95, size=4)
        self.game.texts.append(FloatingText(f"-{self.spec.damage}", target.x, y - 24, color, 22, 0.65, -40))
        target.take_damage(self.spec.damage)
        self.game.audio.play("shoot" if reed else "hit", 0.45)


class Shellroot(WaterAttacker):
    kind = "shellroot"

    def feed(self):
        super().feed()
        self.hp = self.max_hp * 1.5
        self.game.burst(self.cx, self.cy, 12, (150, 255, 170), spread=100)


class SparkReed(WaterAttacker):
    kind = "sparkreed"

    def draw(self, surf):
        super().draw(surf)
        if self.bolt_time > 0:
            for color, width in (((8, 116, 186), 8), ((140, 255, 255), 5), (C.WHITE, 2)):
                pygame.draw.lines(surf, color, False, self.bolt, width)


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
            self.game.explode(self.cx, self.cy, C.CHERRY_RADIUS, C.CHERRY_DAMAGE, row=self.row)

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


class LilyPad(Plant):
    kind = "lilypad"

    def feed(self):
        super().feed()
        # 能量豆大招：为同行所有空水面铺满睡莲
        for c in range(C.COLS):
            if self.game.lily_grid[self.row][c] is not None or self.game.grid[self.row][c] is not None:
                continue
            lily = LilyPad(self.game, c, self.row)
            self.game.lily_grid[self.row][c] = lily
            self.game.lilies.append(lily)
            self.game.burst(lily.cx, lily.cy + 20, 10, (150, 230, 170), spread=90, size=3)
        self.game.audio.play("plant", 0.6)


class Mine(Plant):
    kind = "mine"

    def __init__(self, game, col, row):
        super().__init__(game, col, row)
        self.arm = 0.0
        self.armed = False

    def aux(self):
        return 1.0 if self.armed else self.arm

    def feed(self):
        was_armed = self.armed
        self.arm = 1.0
        self.armed = True
        if was_armed:
            # 原版能量豆效果：已破土的土豆雷在附近空格额外抛出 1 颗已破土的土豆雷
            empties = [(c, r) for r in range(C.ROWS) for c in range(C.COLS)
                       if self.game.grid[r][c] is None and (not self.game.is_water(r) or self.game.lily_grid[r][c])]
            if empties:
                c, r = random.choice(empties)
                bonus = Mine(self.game, c, r)
                bonus.arm, bonus.armed = 1.0, True
                self.game.grid[r][c] = bonus
                self.game.plants.append(bonus)
                self.game.burst(bonus.cx, bonus.cy + 20, 12, (170, 120, 80), spread=90, size=3)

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
        self.chew = 0.0
        # 能量豆大招：瞬间吞噬前方 2.6 格内最多 3 只僵尸（巨人则造成重咬伤害）
        victims = [z for z in self.game.zombies
                   if z.row == self.row and not z.dead and not z.jumping and not z.submerged
                   and self.cx - C.CELL_W / 2 <= z.x <= self.cx + C.CELL_W * 2.6]
        victims.sort(key=lambda z: z.x)
        for z in victims[:3]:
            if z.spec.smash > 0:
                z.take_damage(C.CHOMP_VS_GIANT)
                self.game.burst(z.x - 10, z.y - 10, 10, (200, 60, 70), spread=120)
            else:
                self.game.swallow(z)
        if victims:
            self.game.audio.play("chomp", 0.9)

    def update(self, dt):
        super().update(dt)
        if self.dead:
            return
        if self.chew > 0:
            self.chew = max(0.0, self.chew - dt * (3.0 if self.boost > 0 else 1.0))
            return
        target = None
        for z in self.game.zombies:
            if z.row == self.row and not z.dead and not z.jumping and not z.submerged and \
                    self.cx - C.CELL_W / 2 <= z.x <= self.cx + C.CHOMP_RANGE:
                if target is None or z.x < target.x:
                    target = z
        if target is None:
            return
        self.action = 0.18
        self.game.audio.play("chomp", 0.8)
        if target.spec.smash > 0:  # 巨人太大，吞不下，只能咬一口
            target.take_damage(C.CHOMP_VS_GIANT)
            self.chew = 2.5
            self.game.burst(target.x - 10, target.y - 10, 8, (200, 60, 70), spread=100)
        else:
            self.game.swallow(target)
            self.chew = C.CHOMP_TIME


# These attacks have real flight time. Ground marks stay fixed, homing shots
# follow their victim, and only a live, targetable enemy can take damage.
FLYING = {
    "stardust", "firefly", "eclipse", "starfall", "needle", "twin", "medic", "flurry",
    "ember", "hammer", "hive", "comet", "fan", "acid", "frostbell", "velvet",
    "bubble", "coral", "pearl",
}


def aim(z):
    return z.x, z.y + (18 if z.submerged else -12)


class GardenShot:
    def __init__(self, plant, target, primary, lit, marks=()):
        self.p = plant
        self.kind = plant.kind
        self.primary = primary
        self.lit = lit
        self.marks = marks
        self.retarget_star = self.kind == "stardust" and not plant.boost
        self.start = plant.cx, plant.cy - 12
        self.seen = set()
        self.limit = 6 if self.kind == "firefly" and plant.boost else 3
        self.elapsed = 0
        self._lock(target)
        if self.kind == "eclipse":
            damage = self.p.spec.damage + min(150, int(target.hp * 0.06))
            self.drain = int(damage * 1.5) if lit else damage
            self.pulses = 0

    def _lock(self, z):
        self.target = z
        self.end = aim(z)
        distance = math.dist(self.start, self.end)
        speed = 1150 if self.kind in ("needle", "flurry", "coral") else 810
        self.duration = max(0.09, min(0.55, distance / speed))
        if self.kind == "starfall":
            self.duration = 0.45
        elif self.kind == "eclipse":
            self.duration = 0.2

    def _next(self):
        candidates = [z for z in self.p.visible() if z not in self.seen]
        if self.kind == "pearl":
            return min(candidates, key=lambda z: (z.row != self.p.row, z.x), default=None)
        if self.kind == "firefly" and self.seen:
            def distance(z):
                return math.hypot((z.x - self.start[0]) / C.CELL_W, z.row - self.last_row)
            nearest = min(candidates, key=distance, default=None)
            return nearest if nearest and distance(nearest) <= 1.5 else None
        if self.retarget_star:
            candidates = [z for z in candidates if z.x <= self.p.cx + 3 * C.CELL_W]
        return next((z for z in candidates if z.row == self.p.row), None)

    def _land(self):
        width = 60 if self.kind == "starfall" else C.CELL_W
        rows = 0 if self.kind == "starfall" else 1
        for x, row in self.marks:
            self.p.game.burst(x, C.lane_center(row), 9, C.GARDEN_COLORS[self.kind], spread=115, size=5)
        # One damage event per victim even when several impact areas overlap.
        for z in self.p.visible():
            if any(abs(z.row - row) <= rows and abs(z.x - x) <= width for x, row in self.marks):
                self.p.hit(z, self.primary, self.lit)

    def advance(self, dt):
        self.elapsed += dt
        if self.marks:
            if self.elapsed + 1e-9 < self.duration:
                return True
            self._land()
            return False
        if not self.p.valid(self.target):
            if not self.retarget_star and self.kind not in ("firefly", "pearl", "flurry"):
                return False
            replacement = self._next()
            if not replacement:
                return False
            self.start = self.position()
            self.elapsed = 0
            self._lock(replacement)
        self.end = aim(self.target)
        while self.elapsed + 1e-9 >= self.duration:
            self.elapsed -= self.duration
            z = self.target
            if self.kind == "eclipse":
                if self.p.dead or not self.p.valid(z):
                    return False
                self.pulses += 1
                # Split the rounded total exactly, including the last point.
                part = self.drain * self.pulses // 3 - self.drain * (self.pulses - 1) // 3
                self.p.hit(z, z, False, part)
                if z.dead or self.pulses == 3:
                    return False
                continue
            self.p.hit(z, self.primary, self.lit)
            if self.kind not in ("firefly", "pearl"):
                return False
            self.seen.add(z)
            self.start, self.last_row = self.end, z.row
            nxt = self._next() if len(self.seen) < self.limit else None
            if not nxt:
                return False
            self._lock(nxt)
        return True

    def position(self):
        k = min(1, self.elapsed / self.duration)
        x, y = self.start
        return x + (self.end[0] - x) * k, y + (self.end[1] - y) * k

    def draw(self, surf):
        t = min(1, max(0, self.elapsed / self.duration))
        if self.marks:
            for x, row in self.marks:
                assets.draw_flight(surf, self.kind, self.start, (x, C.lane_center(row) - 4), t)
        else:
            assets.draw_flight(surf, self.kind, self.start, self.end, t)


class GardenPlant(Plant):
    """Specialist plants select targets, then cast an area effect or launch a projectile."""

    def __init__(self, kind, game, col, row):
        self.kind = kind
        super().__init__(game, col, row)
        self.timer = 0
        self.trails = []
        self.heal_timer = 0
        self.trail_time = 0
        self.attacks = 0
        self.focus = None
        self.streak = 0
        self.followups = 0
        self.delay = 0

    def valid(self, z):
        return (not z.dead and not z.jumping and z.x <= C.SCREEN_W - 8
                and (z.water if self.kind in C.WATER_PLANTS else not z.submerged))

    def visible(self):
        left = self.cx - C.CELL_W / 2
        if self.kind == "twin":
            left = 0
        elif self.kind in ("quake", "glowlamp", "watchvine"):
            left = self.cx - C.CELL_W
        return sorted((z for z in self.game.zombies if self.valid(z) and z.x >= left), key=lambda z: z.x)

    def targets(self):
        visible = self.visible()
        lane = [z for z in visible if z.row == self.row]
        if self.kind == "twin":
            front = [z for z in lane if z.x >= self.cx]
            back = [z for z in lane if z.x < self.cx]
            return front[:1] + back[-1:]
        if self.kind == "quake":
            return [z for z in visible if abs(z.row - self.row) <= 1 and z.x <= self.cx + C.CELL_W]
        if self.kind in ("scout", "hive"):
            nearby = [z for z in visible if abs(z.row - self.row) <= 1]
            if not nearby:
                return []
            select = max if self.kind == "scout" else min
            return [select(nearby, key=lambda z: z.hp)]
        if self.kind == "comet":
            return lane[-1:] + lane[:-1][:1]
        if self.kind == "coral":
            visible.sort(key=lambda z: not z.submerged)
        if self.kind in ("fan", "tide", "coral"):
            first = {}
            for z in visible:
                if abs(z.row - self.row) <= 1:
                    first.setdefault(z.row, z)
            return list(first.values())
        if self.kind == "pearl":
            return (lane or visible)[:1]
        if self.kind in ("briar", "moss", "anchor"):
            return [z for z in lane if z.x <= self.cx + C.CELL_W]
        if self.kind == "whirl" and visible:
            center = (lane or visible)[0]
            return [center] + [z for z in visible if z is not center and abs(z.x - center.x) <= C.CELL_W]
        if lane and self.kind == "drum" and self.attacks % 3 == 2:
            center = lane[0].x
            return [lane[0]] + [z for z in visible if z is not lane[0] and abs(z.row - self.row) <= 1
                                and abs(z.x - center) <= C.CELL_W]
        if self.kind in ("prism", "blade"):
            return lane
        return lane[:2 if self.kind == "frostbell" else 1]

    def feed(self):
        super().feed()
        self.timer = 0
        self.followups = 0
        if self.kind == "medic":
            self.heal_timer = 0
            for p in self.game.plants:
                if not p.dead and p.hp < p.max_hp and abs(p.row - self.row) <= 1 and abs(p.col - self.col) <= 1:
                    p.hp = min(p.max_hp, p.hp + 200)
        elif self.kind in ("moss", "quake"):
            self.hp = min(self.max_hp, self.hp + 1000)
        elif self.kind in ("drum", "anchor"):
            self.attacks = 2
        elif self.kind in ("bubble", "gust", "ivy", "velvet", "acid"):
            for z in self.game.live_zombies():
                if z.jumping or z.x > C.SCREEN_W - 8:
                    continue
                if self.kind == "bubble" and z.spec.diver:
                    z.surfaced = 6
                elif z.row == self.row and not z.submerged:
                    if self.kind == "gust":
                        self._push(z)
                    elif self.kind == "ivy":
                        z.rooted = 1 if z.spec.smash else 2
                    elif self.kind == "velvet":
                        z.slow = 6
                    elif self.kind == "acid":
                        z.marked = 6

    @staticmethod
    def _push(z):
        z.x = min(C.SCREEN_W - 8, z.x + (12 if z.spec.smash else 48))

    def _heal_neighbor(self):
        wounded = [p for p in self.game.plants if not p.dead and p.hp < p.max_hp
                   and abs(p.col - self.col) <= 1 and abs(p.row - self.row) <= 1]
        if wounded:
            ally = min(wounded, key=lambda p: p.hp / p.max_hp)
            amount = min(45, ally.max_hp - ally.hp)
            ally.hp += amount
            self.game.texts.append(FloatingText(f"+{amount:.0f}", ally.cx, ally.cy - 30,
                                                (126, 255, 143), 19, 0.6, -45))
            return True
        return False

    def _strike(self, z, primary, lit):
        damage = self.spec.damage
        kind = self.kind
        if kind == "hammer" and z.armor_hp and not z.armor_broken:
            damage *= 2
        elif kind == "siphon":
            self.hp = min(self.max_hp, self.hp + 20)
        elif kind == "gust":
            self._push(z)
        elif kind == "drum" and self.attacks % 3 == 0:
            damage *= 2
        elif kind == "ivy" or (kind == "anchor" and self.attacks % 3 == 0):
            duration = 1.5 if kind == "anchor" else 0.9
            z.rooted = max(z.rooted, duration / 3 if z.spec.smash else duration)
        elif kind == "velvet" and z.slow > 0:
            damage += 64
        elif kind == "comet" and z is not primary:
            damage //= 2
        elif kind == "lance":
            self.streak = min(self.streak + 1, 4) if z is self.focus else 0
            self.focus = z
            damage += 15 * self.streak
        elif kind == "hive" and z.hp < z.max_hp / 2:
            damage *= 2
        elif kind == "moss" and self.hp < self.max_hp / 2:
            damage += 60
        elif kind == "bubble" and z.spec.diver:
            z.surfaced = max(z.surfaced, 3)
        elif kind == "whirl":
            z.x += (primary.x - z.x) * 0.5
        elif kind == "coral" and z.submerged:
            damage *= 2
        z.take_damage(damage, slow=kind in ("frostbell", "tide", "quake"))
        if kind == "acid":
            z.marked = max(z.marked, 3)

    def hit(self, z, primary, lit, amount=None):
        color = C.GARDEN_COLORS[self.kind]
        x, y = aim(z)
        before = z.hp
        if amount is not None:
            z.take_damage(amount)
        else:
            self._strike(z, primary, lit)
        damage = round(before - z.hp)
        self.game.burst(x, y, 4, color, spread=86, size=4)
        self.game.texts.append(FloatingText(f"-{damage}", x, y - 22, color, 19, 0.55, -45))

    def update(self, dt):
        super().update(dt)
        self.timer -= dt
        self.trail_time -= dt
        if self.dead:
            return
        if self.kind == "medic":
            self.heal_timer -= dt
            if self.heal_timer <= 0 and self._heal_neighbor():
                self.heal_timer = self.spec.fire_interval / (3 if self.boost else 1)
        followup = self.followups > 0
        if followup:
            self.delay -= dt
            if self.delay > 1e-9:
                return
            self.followups -= 1
            self.delay = 0.16
        elif self.timer > 1e-9:
            return
        targets = self.targets()
        if not targets:
            return
        if not followup:
            self.attacks += 1
            self.timer = self.spec.fire_interval / (3 if self.boost else 1)
            if self.kind == "flurry":
                self.followups, self.delay = 2, 0.16
            elif self.kind == "stardust":
                self.followups, self.delay = 1, 0.15
            elif self.kind == "blade":
                self.followups, self.delay = 1, 0.45
        self.action = 0.18
        lit = self.game.moonlit(self)
        first = targets[0]
        if self.kind in ("starfall", "ember"):
            marks = [(z.x, z.row) for z in targets]
            self.game.shots.append(GardenShot(self, first, first, lit, marks))
        elif self.kind in FLYING:
            for z in targets:
                self.game.shots.append(GardenShot(self, z, first, lit))
        else:
            self.trail_span = 0.55 if self.kind == "duskfern" else 0.36
            self.trail_time = self.trail_span
            self.trails = [aim(z) for z in targets]
            self.returning = followup
            for z in targets:
                self.hit(z, first, lit)
        self.game.audio.play("shoot", 0.4)

    def draw_cast(self, surf):
        if self.trail_time > 0:
            assets.draw_cast(surf, self.kind, (self.cx, self.cy - 12), self.trails,
                             1 - self.trail_time / self.trail_span, self.returning, self.boost > 0)


class NightPlant(GardenPlant):
    def feed(self):
        super().feed()
        if self.kind == "dreambell":
            self.attacks = 2
        elif self.kind == "watchvine":
            self.hp = min(self.max_hp, self.hp + 800)

    def targets(self):
        visible = self.visible()
        lane = [z for z in visible if z.row == self.row]
        if self.kind == "starfall":
            own = lane if self.boost else lane[:1]
            return [z for z in visible if z.row == self.game.moon_row or z in own]
        if self.kind == "stardust":
            return lane if self.boost else [z for z in lane[:1] if z.x <= self.cx + C.CELL_W * 3]
        if self.kind == "duskfern":
            return lane if self.boost else [z for z in lane if z.x <= self.cx + C.CELL_W * 4]
        if self.kind == "glowlamp":
            return [z for z in visible if abs(z.row - self.row) <= 1 and abs(z.x - self.cx) <= C.CELL_W]
        if self.kind == "watchvine":
            return [z for z in lane if abs(z.x - self.cx) <= C.CELL_W]
        if self.kind == "eclipse":
            return sorted(lane, key=lambda z: -z.hp)[:2 if self.boost else 1]
        if self.kind == "dreambell" and lane:
            first = lane[0]
            return [first] + [z for z in visible if z is not first and abs(z.row - self.row) <= 1
                              and abs(z.x - first.x) <= C.CELL_W]
        return lane[:1]

    def _strike(self, z, primary, lit):
        damage = self.spec.damage
        if self.kind == "dreambell":
            if z is not primary:
                damage //= 2
            if self.attacks % 3 == 0:
                z.rooted = max(z.rooted, 0.6 if z.spec.smash else 1.2)
        elif self.kind == "watchvine":
            self.hp = min(self.max_hp, self.hp + 30)
        z.take_damage(int(damage * 1.5) if lit else damage, slow=self.kind == "duskfern")

    def draw(self, surf):
        if self.game.moonlit(self):
            assets.draw_bloom_light(surf, self)
            pygame.draw.ellipse(surf, (161, 236, 255), (self.cx - 35, self.cy + 28, 70, 15), 2)
        super().draw(surf)


PLANT_CLASSES = {
    **{key: partial(NightPlant, key) for key in C.NIGHT_PLANTS if not C.PLANTS[key].sun_interval},
    **{key: partial(GardenPlant, key) for key in C.GARDEN if not C.PLANTS[key].sun_interval},
    **{key: partial(SunProducer, key) for key, spec in C.PLANTS.items() if spec.sun_interval},
    "peashooter": Peashooter,
    "wallnut": WallNut,
    "snowpea": SnowPea,
    "repeater": Repeater,
    "cherrybomb": CherryBomb,
    "mine": Mine,
    "chomper": Chomper,
    "threepeater": Threepeater,
    "jalapeno": Jalapeno,
    "sparkreed": SparkReed,
    "shellroot": Shellroot,
    "lilypad": LilyPad,
}


# ---------------- 泡泡（发射物） ----------------
class Pea:
    def __init__(self, game, x, y, row, damage, snow=False, target_y=None, origin=None, source=None):
        self.source = source
        self.origin = origin
        self.game = game
        self.x, self.y = float(x), float(y)
        self.target_y = float(y if target_y is None else target_y)
        self.row = row
        self.damage = damage
        self.snow = snow
        self.t = 0.0
        self.dead = False

    def update(self, dt):
        self.t += dt
        # Sweep from the plant on the first frame, then from the previous pea position.
        left = self.x - 34 if self.origin is None else self.origin - C.CELL_W / 2
        self.origin = None
        self.x += C.PEA_SPEED * dt
        if abs(self.target_y - self.y) > 0.5:
            self.y += (self.target_y - self.y) * min(1.0, dt * 11.0)
        else:
            self.y = self.target_y
        target = None
        for z in self.game.zombies:
            if z.dead or z.row != self.row or z.jumping or z.submerged:
                continue
            if z.x <= C.SCREEN_W + 12 and left <= z.x <= self.x + 28:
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
        assets.draw_bubble(surf, self.x, self.y, self.t, self.snow, self.source)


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
        self.water = game.is_water(row)
        self.x = C.ZOMBIE_SPAWN_X + random.uniform(0, 60)
        self.y = C.lane_center(row) + 8
        self.max_hp = float(spec.hp) * hp_mult
        self.hp = self.max_hp
        self.rage_hp = spec.rage_below * hp_mult
        self.speed = spec.speed * random.uniform(0.92, 1.08)
        self.t = random.uniform(0.0, 10.0)
        self.flash = 0.0
        self.slow = 0.0
        self.marked = 0.0
        self.surfaced = 0.0
        self.rooted = 0.0
        self.eating = False
        self.dead = False
        self.swallowed = False
        self.raged = False
        self.rage_stun = 0.0
        self.eat_sfx = 0.25
        self.armor_broken = False
        self.armor_hp = 200.0 * hp_mult if kind in ("cone", "bucket") else 0.0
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

        self.marked = max(0, self.marked - dt)
        self.surfaced = max(0, self.surfaced - dt)
        if self.rooted > 0:
            self.rooted = max(0, self.rooted - dt)
            return
        factor = C.SLOW_FACTOR if self.slow > 0 else 1.0
        if self.rage_stun > 0:  # 读报僵尸碎报瞬间震惊发怒停顿
            self.rage_stun = max(0.0, self.rage_stun - dt)
            self.eating = False
            return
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
                target.take_damage(C.ZOMBIE_ATTACK_DPS * factor * dt)
                self.eat_sfx -= dt * factor
                if self.eat_sfx <= 0:
                    self.eat_sfx = 0.65
                    self.game.audio.play("eat", 0.35)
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
        # 边缘兜底：防止第 0 列左半边或跨格僵尸穿模无视植物
        for plant in self.game.plants:
            if plant.row == self.row and not plant.dead and plant.cx - 22 <= self.x <= plant.cx + 62:
                return plant
        # 泳池水面：上方植物被吃掉或铲除后，继续啃食承托的睡莲
        if 0 <= col < C.COLS:
            lily = self.game.lily_grid[self.row][col]
            if lily is not None and not lily.dead:
                return lily
        for lily in self.game.lilies:
            if lily.row == self.row and not lily.dead and lily.cx - 22 <= self.x <= lily.cx + 62:
                return lily
        return None

    @property
    def visual_kind(self) -> str:
        if self.armor_broken and self.kind in ("cone", "bucket"):
            return "normal"
        return self.kind

    @property
    def submerged(self) -> bool:
        """潜水僵尸在水面下潜行时无法被豌豆、大嘴花选中，浮出啃食时才可攻击。"""
        return self.spec.diver and self.water and not self.surfaced and not self.eating and not self.jumping

    def take_damage(self, amount, slow=False):
        if self.dead:
            return
        self.hp -= amount * (1.25 if self.marked else 1)
        self.flash = 1.0
        if slow:
            self.slow = max(self.slow, C.SLOW_DURATION)
        if self.hp <= 0:
            self.kill()
            return
        if not self.armor_broken and self.armor_hp and self.hp <= self.armor_hp:
            self.armor_broken = True
            color = (240, 126, 32) if self.kind == "cone" else (168, 174, 184)
            self.game.burst(self.x - 4, self.y - 42, 10, color, spread=120, size=3.2)
        if not self.raged and self.rage_hp and self.hp <= self.rage_hp:
            self.raged = True
            self.rage_stun = 0.35
            self.game.on_zombie_rage(self)

    def kill(self):
        if self.dead:
            return
        self.dead = True
        self.game.on_zombie_killed(self)

    def draw(self, surf):
        assets.draw_zombie(surf, self.x, self.y, self.visual_kind, self.t, self.eating,
                           self.slow > 0, self.flash, max(0.0, self.hp / self.max_hp),
                           raged=self.raged, pole=self.pole, jump=self.jump_y,
                           smash=self.smash_phase, ducky=self.water and not self.spec.diver,
                           submerged=self.submerged,
                           pole_base=self.jump_from if self.jumping else None)
        if self.marked:
            pygame.draw.circle(surf, (201, 255, 68), (self.x, self.y - 51), 7, 3)
        if self.rooted:
            pygame.draw.ellipse(surf, (150, 232, 77), (self.x - 24, self.y + 25, 48, 14), 3)


# ---------------- 割草机 / 泳池清洁车 ----------------
class LawnMower:
    def __init__(self, game, row: int, pool: bool = False):
        self.game = game
        self.row = row
        self.pool = pool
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
        prev_x = self.x
        self.x += 820 * dt
        # 连续扫掠区间检测，避免低帧率时高速割草机跨帧漏掉门口僵尸
        for z in self.game.zombies:
            if z.row == self.row and not z.dead and prev_x - 72 <= z.x <= self.x + 66:
                z.kill()
        if self.x > C.SCREEN_W + 80:
            self.state = "done"

    def draw(self, surf):
        if self.state == "done":
            return
        assets.draw_mower(surf, self.x, self.y, self.state == "running", self.t, pool=self.pool)
