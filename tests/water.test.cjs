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
  PVZAudio: class { play() {} },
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

test("only the reed attacks distant submerged targets", () => {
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

for (const [mode, sun, seconds] of [["adventure", 200, 40], ["pool", 250, 45]]) {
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

test("page switching keeps chosen cards and respects adventure progress", () => {
  game.start("adventure");
  game.onKeyDown("Digit1");
  game.onKeyDown("Tab");
  game.onKeyDown("Digit1");
  game.onKeyDown("Digit2");
  assert.deepEqual(game.cards(), ["sunflower", "needle"]);
  game.beginBattle();
  game.win();
  game.start();
  assert.ok(game.unlocked.includes("briar") && !game.unlocked.includes("frostbell"));
});
