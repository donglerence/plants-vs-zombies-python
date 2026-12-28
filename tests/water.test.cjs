// Run with node --test tests/water.test.cjs. No browser or audio device required.
const test = require("node:test");
const assert = require("node:assert/strict");
const noop = () => {};
// A real Canvas rejects non-finite gradient coordinates. Check colors too,
// since assigning a broken CSS color silently keeps the previous style.
function checkDrawingArgs(...args) {
  for (const v of args) {
    if (typeof v === "number" && !Number.isFinite(v)) throw Error("Invalid canvas coordinate");
    if (typeof v === "string" && /NaN|undefined|Infinity/.test(v)) throw Error("Invalid color " + v);
  }
  return ctx;
}
const ctx = new Proxy({
  measureText: () => ({ width: 10 }),
  createRadialGradient: checkDrawingArgs, createLinearGradient: checkDrawingArgs,
  addColorStop: checkDrawingArgs, moveTo: checkDrawingArgs, lineTo: checkDrawingArgs,
  ellipse: checkDrawingArgs, arc: checkDrawingArgs, drawImage: checkDrawingArgs,
}, {
  set(o, key, value) {
    if (key === "fillStyle" || key === "strokeStyle") checkDrawingArgs(value);
    o[key] = value;
    return true;
  },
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

test("all plant poses render with finite coordinates and colors", () => {
  const keys = new Set();
  for (const mode of ["pool", "night"]) {
    game.start(mode);
    for (const key of game.catalog) keys.add(key);
  }
  assert.equal(keys.size, 52);
  const art = window.PVZArt;
  for (const key of keys) {
    art.getPlantIcon(key);
    for (const t of [0, 0.35, 1.57, 4.6]) {
      art.drawPlant(ctx, key, 144, 260, t);
      art.drawPlant(ctx, key, 144, 260, t, 1.5, 0.3, true, 1, 0.8);
    }
  }
});

test("mixed plant poses reuse canvas pages after warming up", () => {
  const create = document.createElement;
  let pages = 0;
  document.createElement = () => { pages++; return canvas(); };
  try {
    for (let i = 0; i < 2; i++) {
      pages = 0;
      for (let frame = 0; frame < 36; frame++) {
        for (const key of ["clover", "drum", "hive", "blade", "tide", "bubble",
          "moonbud", "starfall", "dreambell", "firefly", "stardust", "watchvine"]) {
          window.PVZArt.drawPlant(ctx, key, 144, 260, frame * Math.PI * 2 / 108);
        }
      }
      assert.ok(pages <= (i ? 0 : 3));
    }
  } finally {
    document.createElement = create;
  }
});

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

// Let one volley arrive before testing damage, without starting a second volley.
function landShots() {
  game.shots = game.shots.filter(shot => shot.advance(2));
  assert.equal(game.shots.length, 0);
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
    game.draw();
    landShots();
    assert.deepEqual(game.zombies.map(z => z.maxHp - z.hp), expected);
    assert.equal(p.hp, p.maxHp - ({siphon: 30, medic: 5}[key] ?? 50));
    assert.equal(game.zombies[0].slow > 0, ["tide", "frostbell", "quake"].includes(key));
    game.draw();
  });
}

test("shooter waits to fire until jumper lands", () => {
  const p = deploy("repeater");
  const z = spawnAt(p, 200, p.row, "pole");
  p.timer = 0;
  z.jumping = true;
  game._updatePlants(0.05);
  assert.equal(game.peas.length, 0);
  z.jumping = false;
  game._updatePlants(0.05);
  assert.deepEqual(game.peas.map(pea => pea.source), ["repeater"]);
  game.draw();
});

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

test("all 45 adventure stages ramp up within each chapter and respect live limits", () => {
  let previous;
  for (let stage = 1; stage <= 45; stage++) {
    game.cleared = stage - 1;
    game.start("adventure");
    game.pickAction("recommend");
    const w = game.waves;
    game.update(100);
    assert.equal(w.combatTime, 0);
    assert.equal(game.stage, stage);
    assert.equal(game.pool, stage >= 16 && stage <= 30);
    assert.equal(game.night, stage >= 31);
    assert.equal(game.isWater(2), game.pool);
    assert.equal(game.sun, game.pool ? 250 : game.night ? 300 : 200);
    assert.equal(w.table.some(wave => wave.zombies.includes("snorkel")), game.pool);
    assert.ok(w.table.every(wave => wave.gap > 0));
    if (previous && stage !== 16 && stage !== 31) {
      assert.ok(w.timer <= previous.prep && w.total > previous.total);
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
  for (let i = 0; i < 14; i++) game.update(0.05);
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
  game._updatePlants(7);
  assert.deepEqual(game.suns.map(s => s.value), [25, 25]);
  game.food = 1;
  game.useFood(3, 0);
  assert.equal(game.suns.length, 6);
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
  landShots();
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
    landShots();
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
    landShots();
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

test("adventure unlocks both terrain decks, carries old saves past 8 and stops at 45", () => {
  game.cleared = 0;
  game.start("adventure");
  for (let stage = 1; stage <= 45; stage++) {
    assert.equal(game.stage, stage);
    assert.equal(game.cleared, stage - 1);
    assert.ok(game.deck.every(k => game.unlocked.includes(k)));
    if (stage === 16) {
      assert.deepEqual(game.unlocked.slice(34), ["lilypad", "sparkreed", "shellroot"]);
      assert.ok(game.deck.includes("sparkreed"));
    }
    if (stage === 31) {
      assert.deepEqual(game.unlocked.slice(34), ["moonbud", "stardust", "dreambell"]);
      assert.ok(game.deck.includes("moonbud"));
      game.toggleCard("starfall");
      assert.ok(!game.deck.includes("starfall"));
    }
    if (stage === 30 || stage === 45) assert.deepEqual(game.unlocked, game.catalog);
    game.pickAction("recommend");
    game.beginBattle();
    game.win();
    if (stage === 1) assert.equal(game.reward, "mine");
    assert.equal(game.save.cleared, stage);
    if ([15, 30, 45].includes(stage)) game.draw();
    if (stage === 8) game.start("adventure");
    else game.start();
  }
  assert.equal(game.latestStage, 45);
  assert.equal(game.stage, 45);
  game.chooseStage(15);
  game.beginBattle();
  game.win();
  assert.equal(game.reward, null);
  assert.equal(game.cleared, 45);
});

test("map locks unopened stages and restores chapter lineups", () => {
  game.cleared = 30;
  game.start("adventure");
  game.toggleCard("moonbud");
  game.onKeyDown("KeyG");
  game.draw();
  game.onPointerDown(168, 519);
  assert.ok(game.mapOpen && game.stage === 31);
  for (const [y, scene] of [[366, "pool"], [213, "lawn"], [519, "night"]]) {
    game.onPointerDown(96, y);
    assert.ok(!game.mapOpen);
    assert.equal(game.scene, scene);
    assert.ok(game.deck.every(k => game.unlocked.includes(k)));
    if (!game.night) game.onPointerDown(700, 675);
  }
  assert.deepEqual(game.deck, ["moonbud"]);
  assert.equal(game.cleared, 30);
});

function deployNight(key, extra = []) {
  game.start("night");
  for (const seed of [key, ...extra]) game.toggleCard(seed);
  game.beginBattle();
  game.selectSeed(key);
  assert.ok(game.tryPlant(3, 2));
  return game.grid[2][3];
}

test("night trial has no sky sun, pauses moon movement and leaves saves alone", () => {
  game.cleared = 8;
  game.toMenu();
  game.onKeyDown("Digit5");
  assert.equal(game.catalog.length, 43);
  assert.ok(game.unlocked.includes("starfall") && !game.unlocked.includes("lilypad"));
  game.pickAction("recommend");
  game.beginBattle();
  for (let i = 0; i < 48; i++) game.update(0.25);
  assert.equal(game.suns.length, 0);
  assert.equal(game.moonRow, 1);
  game.state = "paused";
  game.update(12);
  assert.equal(game.moonRow, 1);
  const p = deployNight("moonbud");
  for (let i = 0; i < 16; i++) game.update(0.25);
  assert.equal(game.suns.length, 1);
  game.collectSun(game.suns[0]);
  assert.equal(game.sun, 275);
  for (let i = 0; i < 32; i++) game.update(0.25);
  assert.equal(game.suns.length, 1);
  game.food = 1;
  game.useFood(p.col, p.row);
  assert.equal(game.suns.length, 4);
  assert.equal(p.boost, 1.2);
  game.win();
  assert.equal(game.cleared, 8);
});

const nightHits = {
  stardust: [13, 0, 0, 0, 0], dreambell: [36, 18, 0, 18, 0],
  glowlamp: [66, 66, 0, 0, 0], duskfern: [16, 16, 16, 0, 0], watchvine: [44, 44, 0, 0, 0],
  firefly: [60, 60, 0, 60, 0], eclipse: [0, 0, 200, 0, 0], starfall: [76, 76, 0, 0, 76],
};
for (const [key, damage] of Object.entries(nightHits)) {
  test(key + " survives every biting offset at the final stage's peak HP", () => {
    for (const dx of [-32, -18, 0, 62]) {
      const p = deployNight(key);
      const z = spawnAt(p, dx, p.row, "normal");
      z.hp = z.maxHp = 318;
      for (let i = 0; i < 20; i++) game.update(0.05);
      assert.ok(z.hp < z.maxHp);
      for (let i = 20; i < 400; i++) game.update(0.05);
      assert.ok(z.dead && !p.dead, "failed at " + dx);
    }
  });

  test(key + " night targets, damage, special effects and plant food", () => {
    const p = deployNight(key);
    p.hp -= 100;
    for (const [dx, row] of [[70, 2], [90, 2], [240, 2], [120, 3], [180, 0]]) {
      spawnAt(p, dx, row, dx === 240 ? "giant" : "normal");
    }
    game._gardenAttack(p, 0.05);
    game.draw();
    landShots();
    assert.deepEqual(game.zombies.map(z => z.maxHp - z.hp), damage);
    assert.equal(game.zombies[0].slow > 0, key === "duskfern");
    assert.equal(p.hp, p.maxHp - (key === "watchvine" ? 40 : 100));
    game.food = 1;
    game.useFood(p.col, p.row);
    game._gardenAttack(p, 0.05);
    landShots();
    assert.equal(game.zombies[0].rooted > 0, key === "dreambell");
    if (key === "stardust") assert.ok(game.zombies[2].hp < game.zombies[2].maxHp);
    game.draw();
  });
}

test("moonlight and a nearby lamp do not stack, plant food lights other lanes", () => {
  const p = deployNight("stardust", ["glowlamp", "moonbud", "dreambell"]);
  game.selectSeed("glowlamp");
  assert.ok(game.tryPlant(2, 1));
  const z = spawnAt(p, 130, p.row, "normal");
  game._gardenAttack(p, 0.05);
  landShots();
  assert.equal(z.maxHp - z.hp, 19);
  game.elapsed = 24;
  game._gardenAttack(p, 0.15);
  landShots();
  assert.equal(z.maxHp - z.hp, 38);
  game.elapsed = 60;
  assert.equal(game.moonRow, 0);
  game.selectSeed("moonbud");
  assert.ok(game.tryPlant(1, 4));
  game.selectSeed("dreambell");
  assert.ok(game.tryPlant(0, 4));
  assert.ok(!game.moonlit(game.grid[4][0]));
  game.food = 1;
  game.useFood(2, 1);
  assert.ok(game.moonlit(game.grid[4][0]));
  assert.ok(!game.moonlit(game.grid[4][1]));
});

for (const [key, wait, count, bonus] of [["moonbud",4,1,3], ["clover",7,2,4], ["sunflower",5.5,1,3]]) {
  test(key + " harvests on time, never attacks and cannot double-spend food", () => {
    const p = deployNight(key);
    assert.ok(!p.spec.belt && !p.spec.damage && !p.spec.interval);
    for (let i = 1; i < wait * 4; i++) game.update(0.25);
    assert.equal(game.suns.length, 0);
    game.update(0.25);
    assert.equal(game.suns.length, count);
    assert.ok(game.suns.every(s => s.value === 25));
    game.suns = [];
    const z = spawnAt(p, 10, 2, "normal");
    game.elapsed = 24;
    const timer = p.timer;
    game.food = 1;
    game.useFood(3, 2);
    game.useFood(3, 2);
    assert.deepEqual([game.food, p.timer, game.suns.length], [0, timer, bonus]);
    for (let i = 0; i < 40; i++) game.update(0.05);
    assert.ok(p.hp < p.maxHp);
    assert.equal(z.hp, z.maxHp);
    assert.ok(!game.moonlit(p) && !game.shots.length && !game.peas.length);
    assert.equal(new Set(game.suns.map(s => Math.round(s.x))).size, bonus);
    game.useShovel(3, 2);
    game._updatePlants(20);
    assert.equal(game.suns.length, bonus);
  });
}

test("starfall locks the landing sites across a moon change and counts overlaps once", () => {
  const p = deployNight("starfall");
  game.elapsed = 11.9;
  const first = spawnAt(p, 200, 0, "normal"), second = spawnAt(p, 230, 0, "normal");
  game.update(0.05);
  first.x += 150;
  const newcomer = spawnAt(p, 215, 0, "normal");
  game.state = "paused";
  game.update(5);
  assert.equal(game.shots[0].elapsed, 0);
  game.state = "playing";
  for (let i = 0; i < 8; i++) game.update(0.05);
  assert.equal(game.moonRow, 1);
  assert.equal(second.hp, second.maxHp);
  game.update(0.05);
  assert.deepEqual([first, second, newcomer].map(z => z.maxHp - z.hp), [0, 76, 76]);
  assert.ok(!game.shots.length);
});

test("firefly reroutes after a kill without bouncing back or jumping out of range", () => {
  const p = deployNight("firefly");
  const victims = [[2,120],[2,180],[3,130],[3,220],[2,510]].map(([r,x]) => spawnAt(p,x,r,"normal"));
  game._gardenAttack(p, 0.05);
  assert.ok(victims.every(z => z.hp === z.maxHp));
  const shot = game.shots[0];
  assert.ok(shot.advance(0.18));
  assert.equal(victims[0].maxHp - victims[0].hp, 60);
  game.damageZombie(victims[1], 500);
  assert.ok(shot.advance(0.01));
  landShots();
  assert.deepEqual(victims.slice(2).map(z => z.maxHp - z.hp), [60,60,0]);
});

test("eclipse drains over time, stops on shovel and clears flights on reset", () => {
  const p = deployNight("eclipse");
  const z = spawnAt(p, 200, p.row, "giant");
  game.update(0.05);
  assert.equal(z.hp, z.maxHp);
  game.update(0.2);
  assert.equal(z.maxHp - z.hp, 66);
  game.useShovel(3, 2);
  game.update(0.5);
  assert.equal(z.maxHp - z.hp, 66);
  assert.equal(game.shots.length, 0);
  const fresh = deployNight("needle");
  spawnAt(fresh, 300, 2, "normal");
  game.update(0.05);
  assert.ok(game.shots.length);
  game.start("pool");
  assert.equal(game.shots.length, 0);
});

test("attack previews stay inside the grid and track the moving moon", () => {
  game.start("night");
  assert.deepEqual(game.coverage("glowlamp",8,0), [[0,7,8], [1,7,8]]);
  assert.deepEqual(game.coverage("starfall",3,2), [[2,3,8], [0,3,8]]);
  assert.deepEqual(game.coverage("watchvine",0,0), [[0,0,1]]);
  assert.deepEqual(game.coverage("moonbud",1,1), []);
  game.elapsed = 24;
  assert.deepEqual(game.coverage("starfall",3,2), [[2,3,8]]);
});

test("medic can heal without a hostile target", () => {
  const p = deployNight("medic");
  p.hp -= 100;
  game.update(0.05);
  assert.equal(p.hp, p.maxHp - 55);
  assert.equal(game.shots.length, 0);
});
