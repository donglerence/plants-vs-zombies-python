// Run with node --test tests/water.test.cjs. No browser or audio device required.
const test = require("node:test");
const assert = require("node:assert/strict");
const noop = () => {};
const ctx = new Proxy({ measureText: () => ({ width: 10 }) }, {
  get: (o, key) => o[key] ?? (() => ctx),
});
const canvas = () => ({ style: {}, getContext: () => ctx, addEventListener: noop });
global.window = {
  innerWidth: 1200, innerHeight: 760, addEventListener: noop,
  PVZAudio: class { play() {} unlock() {} },
};
global.document = { createElement: canvas, getElementById: canvas, addEventListener: noop };
global.requestAnimationFrame = noop;
require("../docs/art.js");
require("../docs/game.js");
const game = window.__pvzGame;

function encounter(key, offset) {
  game.start("pool");
  game.toggleCard(key);
  game.beginBattle();
  game.selectSeed(key);
  assert.ok(game.tryPlant(3, 2));
  const plant = game.grid[2][3];
  game.spawnZombie("snorkel");
  const zombie = game.zombies[0];
  zombie.row = 2;
  zombie.x = plant.cx + offset;
  return { plant, zombie };
}

for (const key of ["sparkreed", "shellroot"]) {
  test(key + " survives a diver already biting left of center", () => {
    const { plant, zombie } = encounter(key, -18);
    game.update(0.05);
    assert.ok(zombie.eating && zombie.hp < zombie.maxHp);
    for (let i = 0; i < 240; i++) game.update(0.05);
    assert.ok(zombie.dead && !plant.dead);
  });
}

test("reed attacks a distant diver while shellroot waits for close contact", () => {
  const { zombie: far } = encounter("shellroot", 400);
  game.update(0.05);
  assert.equal(far.hp, far.maxHp);
  const { zombie } = encounter("sparkreed", 400);
  game.update(0.05);
  assert.ok(zombie.submerged);
  assert.equal(zombie.hp, zombie.maxHp - 50);
  assert.equal(game.bolts.length, 1);
  game.draw();
});

for (const [mode, sun, seconds] of [["adventure", 200, 36], ["pool", 250, 45]]) {
  test(mode + " has time for setup and a single first enemy", () => {
    game.start(mode);
    game.pickAction("recommend");
    game.beginBattle();
    assert.equal(game.sun, sun);
    for (let i = 0; i < seconds * 20; i++) game.update(0.05);
    assert.equal(game.zombies.length, 0);
    for (let i = 0; i < 20; i++) game.update(0.05);
    assert.equal(game.zombies.length, 1);
    assert.equal(game.waves.queue.length, 0);
  });
}

const patterns = {
  clover: [25, 0, 0, 0],
  twin: [36, 0, 0, 0],
  medic: [36, 0, 0, 0],
  gust: [52, 0, 0, 0],
  flurry: [24, 0, 0, 0],
  drum: [40, 0, 0, 0],
  scout: [96, 0, 0, 0],
  ivy: [60, 0, 0, 0],
  velvet: [36, 0, 0, 0],
  comet: [45, 0, 90, 0],
  acid: [36, 0, 0, 0],
  quake: [56, 56, 0, 0],
  lance: [30, 0, 0, 0],
  hive: [48, 0, 0, 0],
  blade: [42, 42, 42, 0],
  moss: [40, 40, 0, 0],
  bubble: [40, 0, 0, 0],
  whirl: [65, 65, 0, 65],
  coral: [96, 0, 0, 96],
  anchor: [55, 55, 0, 0],
  needle: [16, 0, 0, 0], briar: [40, 40, 0, 0], frostbell: [32, 32, 0, 0],
  ember: [65, 65, 0, 65], prism: [38, 38, 38, 0], siphon: [42, 0, 0, 0],
  fan: [35, 0, 0, 35], hammer: [170, 0, 0, 0],
  tide: [36, 0, 0, 36], pearl: [55, 55, 55, 0],
};

function deploy(key) {
  game.start("pool");
  game.toggleCard(key);
  game.beginBattle();
  game.sun = 500;
  game.selectSeed(key);
  const row = ["tide", "pearl", "bubble", "whirl", "coral", "anchor"].includes(key) ? 2 : 0;
  assert.ok(game.tryPlant(3, row));
  return game.grid[row][3];
}

function spawnAt(p, dx, row, kind) {
  game.spawnZombie(kind);
  const z = game.zombies.at(-1);
  z.row = row;
  z.water = game.isWater(row);
  z.y = window.PVZArt.laneCenter(row) + 8;
  z.x = p.cx + dx;
  return z;
}

for (const [key, expected] of Object.entries(patterns)) {
  test(key + " hit pattern, damage, healing and slow", () => {
    const p = deploy(key);
    p.hp -= 50;
    for (const [dx, lane] of [[70,0], [90,0], [240,0], [120,1]]) {
      spawnAt(p, dx, p.row + lane, p.row ? "snorkel" : "cone");
    }
    game.update(0.05);
    assert.deepEqual(game.zombies.map(z => z.maxHp - z.hp), expected);
    assert.equal(p.hp, p.maxHp - ({siphon: 30, medic: 5}[key] ?? 50));
    assert.equal(game.zombies[0].slow > 0, ["tide", "frostbell", "quake"].includes(key));
    game.draw();
  });
}

for (const key of [...Object.keys(patterns), "peashooter", "snowpea", "repeater", "threepeater", "chomper"]) {
  test(key + " attacks at all biting offsets", () => {
    for (const dx of [-32, -18, 0, 62]) {
      const p = deploy(key);
      const z = spawnAt(p, dx, p.row, p.row ? "snorkel" : "normal");
      for (let i = 0; i < 20; i++) game.update(0.05);
      assert.ok(z.dead || z.hp < z.maxHp, "blind spot at " + dx);
      if (patterns[key]) {
        for (let i = 0; i < 220; i++) game.update(0.05);
        assert.ok(z.dead && !p.dead);
      }
    }
  });
}

test("all 43 plants are inspectable without changing the deck", () => {
  game.start("pool");
  assert.equal(game.catalog.length, 43);
  game.pickAction("recommend");
  const picks = [...game.deck];
  game.catalog.forEach((key, i) => {
    const pos = i < 34 ? i : i + 2;
    game.onPointerDown(81 + pos % 9 * 87, 198 + Math.floor(pos / 9) * 89);
    assert.equal(game.inspectKey, key);
    game.draw();
    assert.deepEqual(game.deck, picks);
  });
  game.onPointerDown(980, 545);
  assert.deepEqual(game.deck, picks);
  game.onPointerDown(270, 117);
  game.onPointerDown(690, 550);
  game.onPointerDown(980, 545);
  assert.deepEqual(game.deck, [...picks.slice(1), "pearl"]);
});

test("inspect locked plants, mix old and new plants, then unlock on win", () => {
  game.cleared = 0;
  game.start("adventure");
  game.onKeyDown("Digit1");
  game.onKeyDown("Digit4");
  game.onPointerDown(429, 198);
  assert.equal(game.inspectKey, "briar");
  game.onPointerDown(980, 545);
  assert.deepEqual(game.cards(), ["sunflower", "needle"]);
  game.onPointerDown(970, 670);
  game.win();
  game.start();
  assert.ok(game.unlocked.includes("briar") && !game.unlocked.includes("frostbell"));
});

test("all eight adventure stages ramp up without exceeding live limits", () => {
  let previous;
  for (let stage = 1; stage <= 8; stage++) {
    game.cleared = stage - 1;
    game.start("adventure");
    game.pickAction("recommend");
    const w = game.waves;
    game.update(100);
    assert.equal(w.combatTime, 0);
    if (previous) {
      assert.ok(w.timer < previous.prep && w.total > previous.total);
      assert.ok(w.table[1].gap < previous.gap);
    }
    previous = {prep: w.timer, total: w.total, gap: w.table[1].gap};
    game.beginBattle();
    w.update(w.timer, game);
    assert.equal(w.combatTime, 0);
    assert.equal(w.queue.length, stage <= 2 ? 1 : 2);
    for (let t = 0; t < 1200 && !w.finished; t++) {
      w.update(1, game);
      const cap = w.table[w.index].limit;
      assert.ok(game.liveZombies().length <= cap && cap <= 10);
      if (t % 15 === 14) game.zombies = [];
    }
    assert.ok(w.finished && w.progress === 1);
  }
});

test("adventure pressure excludes pauses, scales new enemies and caps at 180 seconds", () => {
  game.cleared = 7;
  game.start("adventure");
  game.pickAction("recommend");
  game.beginBattle();
  const w = game.waves;
  w.update(w.timer, game);
  w.update(0.25, game);
  const initialHp = game.zombies[0].maxHp;
  game.state = "paused";
  game.update(60);
  assert.equal(w.combatTime, 0.25);
  game.state = "playing";
  w.update(89.75, game);
  assert.equal(w.pressure, 0.5);
  assert.ok(game.zombies[1].maxHp > initialHp);
  assert.equal(game.zombies[0].maxHp, initialHp);
  assert.equal(w.spawnTimer, w.table[0].gap * 0.91);
  w.update(190, game);
  assert.equal(w.pressure, 1);
  game.start();
  assert.equal(game.waves.combatTime, 0);
});

test("bursts retarget on death and boomerangs hit on the return pass", () => {
  let p = deploy("flurry");
  const weak = spawnAt(p, 150, 0, "normal"), next = spawnAt(p, 210, 0, "normal");
  weak.hp = 10;
  for (let i = 0; i < 12; i++) game.update(0.05);
  assert.ok(weak.dead);
  assert.equal(next.maxHp - next.hp, 48);
  p = deploy("blade");
  const z = spawnAt(p, 150, 0, "normal");
  game.update(0.05);
  assert.equal(z.maxHp - z.hp, 42);
  for (let i = 0; i < 11; i++) game.update(0.05);
  assert.equal(z.maxHp - z.hp, 84);
});

test("attack cycles, sun, focus, rear shots and healing", () => {
  let p = deploy("clover");
  spawnAt(p, 300, 0, "bucket");
  for (let i = 0; i < 4; i++) game._gardenAttack(p, 1);
  assert.deepEqual(game.suns.map(s => s.value), [25]);
  game.food = 1;
  game.useFood(3, 0);
  assert.equal(game.suns.length, 3);
  p = deploy("lance");
  const tank = spawnAt(p, 300, 0, "bucket");
  for (let i = 0; i < 6; i++) game._gardenAttack(p, 1.1);
  assert.equal(tank.maxHp - tank.hp, 30 + 45 + 60 + 75 + 90 + 90);
  const fresh = spawnAt(p, 200, 0, "normal");
  game._gardenAttack(p, 1.1);
  assert.equal(fresh.maxHp - fresh.hp, 30);
  p = deploy("twin");
  for (const dx of [-190, 150]) spawnAt(p, dx, 0, "normal");
  game.update(0.05);
  assert.deepEqual(game.zombies.map(z => z.maxHp - z.hp), [36, 36]);
  p = deploy("medic");
  game.deck.push("wallnut");
  game.selectSeed("wallnut");
  assert.ok(game.tryPlant(4, 0));
  const wall = game.grid[0][4];
  wall.hp = 40;
  spawnAt(p, 230, 0, "normal");
  game.update(0.05);
  assert.equal(wall.hp, 85);
  game.food = 1;
  game.useFood(3, 0);
  assert.equal(wall.hp, 285);
});

test("lane and water status effects expire and aren't shortened by normal attacks", () => {
  for (const [key, status] of [["bubble","surfaced"], ["acid","marked"], ["velvet","slow"]]) {
    const p = deploy(key);
    const z = spawnAt(p, 250, p.row, p.row ? "snorkel" : "bucket");
    game.food = 1;
    game.useFood(3, p.row);
    game.update(0.05);
    assert.ok(z[status] > 5.9);
    if (key === "bubble") assert.ok(!z.submerged);
    if (key === "velvet") assert.equal(z.maxHp - z.hp, 100);
    if (key === "acid") {
      const hp = z.hp;
      game.damageZombie(z, 20);
      assert.equal(hp - z.hp, 25);
    }
    for (let i = 0; i < 122; i++) game._updateZombies(0.05);
    assert.equal(z[status], 0);
    if (key === "bubble") assert.ok(z.submerged);
  }
});

test("special targeting, knockback, roots and conditional damage", () => {
  for (const key of ["scout", "hive"]) {
    const p = deploy(key);
    const weak = spawnAt(p, 120, 0, "normal"), tank = spawnAt(p, 200, 1, "bucket");
    weak.hp = 99;
    game.update(0.05);
    assert.equal(weak.hp, key === "hive" ? 3 : 99);
    assert.equal(tank.maxHp - tank.hp, key === "scout" ? 96 : 0);
  }
  let p = deploy("gust");
  const giant = spawnAt(p, 120, 0, "giant");
  game._gardenAttack(p, 0.05);
  assert.equal(giant.x, p.cx + 132);
  p = deploy("ivy");
  const biter = spawnAt(p, 20, 0, "normal");
  game.update(0.05);
  assert.ok(biter.rooted > 0 && p.hp === p.maxHp);
  p = deploy("moss");
  p.hp = 300;
  const close = spawnAt(p, 50, 0, "normal");
  game.update(0.05);
  assert.equal(close.maxHp - close.hp, 100);
  p = deploy("drum");
  spawnAt(p, 120, 0, "bucket");
  const neighbor = spawnAt(p, 140, 1, "normal");
  for (let i = 0; i < 3; i++) game._gardenAttack(p, 1.2);
  assert.equal(neighbor.maxHp - neighbor.hp, 80);
  p = deploy("anchor");
  const swimmer = spawnAt(p, 50, 2, "snorkel");
  for (let i = 0; i < 3; i++) game._gardenAttack(p, 1.4);
  assert.equal(swimmer.rooted, 1.5);
  p = deploy("whirl");
  spawnAt(p, 200, 2, "snorkel");
  const pulled = spawnAt(p, 280, 3, "snorkel");
  game._gardenAttack(p, 0.05);
  assert.equal(pulled.x, p.cx + 240);
});

test("saved adventure tiers grant four new land cards per clear", () => {
  for (let cleared = 0; cleared <= 8; cleared++) {
    game.cleared = cleared;
    game.start("adventure");
    assert.equal(game.unlocked.length, Math.min(6 + 4 * cleared, 34));
    assert.ok(game.unlocked.includes("clover") && !game.unlocked.includes("bubble"));
  }
});
