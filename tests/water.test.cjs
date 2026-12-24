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
  const row = ["tide", "pearl"].includes(key) ? 2 : 0;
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
    assert.equal(p.hp, p.maxHp - (key === "siphon" ? 30 : 50));
    assert.equal(game.zombies[0].slow > 0, key === "tide" || key === "frostbell");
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

test("all 23 plants are inspectable without changing the deck", () => {
  game.start("pool");
  assert.equal(game.catalog.length, 23);
  game.pickAction("recommend");
  const picks = [...game.deck];
  game.catalog.forEach((key, i) => {
    game.onPointerDown(86 + i % 8 * 98, 239 + Math.floor(i / 8) * 141);
    assert.equal(game.inspectKey, key);
    game.draw();
    assert.deepEqual(game.deck, picks);
  });
  game.onPointerDown(980, 545);
  assert.deepEqual(game.deck, picks);
  game.onPointerDown(270, 117);
  game.onPointerDown(674, 520);
  game.onPointerDown(980, 545);
  assert.deepEqual(game.deck, [...picks.slice(1), "pearl"]);
});

test("inspect locked plants, mix old and new plants, then unlock on win", () => {
  game.cleared = 0;
  game.start("adventure");
  game.onKeyDown("Digit1");
  game.onKeyDown("Digit4");
  game.onPointerDown(478, 239);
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
