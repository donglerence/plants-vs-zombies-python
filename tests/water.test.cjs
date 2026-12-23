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
