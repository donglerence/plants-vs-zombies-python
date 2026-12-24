// 植物大战僵尸 · 2.5D 网页触屏版核心逻辑与 UI（零外部依赖，微信浏览器直开即玩）
(function () {
  "use strict";

  const A = window.PVZArt;
  const SCREEN_W = A.SCREEN_W;
  const SCREEN_H = A.SCREEN_H;
  const HUD_H = 116;
  const COLS = A.COLS;
  const ROWS = A.ROWS;
  const CELL_W = A.CELL_W;
  const CELL_H = A.CELL_H;
  const BOARD_X = A.BOARD_X;
  const BOARD_Y = A.BOARD_Y;
  const BOARD_W = A.BOARD_W;
  const BOARD_H = A.BOARD_H;
  const BOARD_RIGHT = A.BOARD_RIGHT;
  const BOARD_BOTTOM = A.BOARD_BOTTOM;
  const WATER_ROWS = A.WATER_ROWS;

  const ZOMBIE_SPAWN_X = SCREEN_W + 40;
  const MOWER_X = BOARD_X - 34;
  const MOWER_TRIGGER_X = BOARD_X - 6;
  const HOUSE_X = BOARD_X - 84;

  const START_SUN = 100;
  const SUN_VALUE = 25;
  const SUN_LIFETIME = 10.5;
  const SUN_FALL_SPEED = 55;
  const ZOMBIE_ATTACK_DPS = 40;
  const PEA_SPEED = 430;
  const SLOW_DURATION = 3.0;
  const SLOW_FACTOR = 0.45;
  const CHERRY_DAMAGE = 1800;
  const CHERRY_RADIUS = CELL_W * 1.55;
  const MINE_ARM_TIME = 7.0;
  const MINE_DAMAGE = 1800;
  const MINE_RADIUS = CELL_W * 0.95;
  const CHOMP_RANGE = CELL_W * 1.15;
  const CHOMP_TIME = 16.0;
  const CHOMP_VS_GIANT = 900;
  const FIRE_DAMAGE = 1800;
  const FOOD_MAX = 3;
  const FOOD_DROP_CHANCE = 0.09;
  const BOOST_TIME = 6.0;
  const BELT_INTERVAL = 4.2;
  const BELT_MAX = 10;
  const JUMP_TIME = 0.8;
  const JUMP_DIST = CELL_W * 1.25;

  const BLOOMS = [
    "clover", "twin", "medic", "gust", "flurry", "drum", "scout", "ivy",
    "velvet", "comet", "acid", "quake", "lance", "hive", "blade", "moss",
    "bubble", "whirl", "coral", "anchor",
  ];
  const GARDEN = ["needle", "briar", "frostbell", "ember", "prism", "siphon", "fan", "hammer", "tide", "pearl", ...BLOOMS];
  const WATER_PLANTS = ["lilypad", "sparkreed", "bubble", "shellroot", "anchor", "tide", "coral", "pearl", "whirl"];
  const PLANT_ORDER = [
    "sunflower", "peashooter", "wallnut", "needle", "briar", "mine", "clover", "twin",
    "medic", "gust", "snowpea", "frostbell", "velvet", "repeater", "flurry", "drum",
    "hammer", "moss", "chomper", "ivy", "siphon", "quake", "lance", "acid",
    "cherrybomb", "ember", "comet", "prism", "blade", "jalapeno", "threepeater", "fan",
    "scout", "hive",
    ...WATER_PLANTS,
  ];
  const LAND_PLANT_ORDER = PLANT_ORDER.filter((k) => !WATER_PLANTS.includes(k));

  const PLANTS = {
    clover: { key: "clover", name: "追光草", desc: "每秒打25，累计命中4次掉落25阳光。", cost: 100, cd: 7, hp: 550, belt: 1,
      damage: 25, interval: 1, color: "#8bc847", sunAmt: 25 },
    twin: { key: "twin", name: "双月豆", desc: "每秒向前后各打一个目标，各36伤害。", cost: 100, cd: 6, hp: 460, belt: 1,
      damage: 36, interval: 1, color: "#92aff7" },
    medic: { key: "medic", name: "蜜药菊", desc: "每1.2秒打36，命中时给附近一株植物回复45点。", cost: 125, cd: 9, hp: 520, belt: 1,
      damage: 36, interval: 1.2, color: "#ffe587" },
    gust: { key: "gust", name: "风车草", desc: "每2秒打52并击退半格，巨人只退八分之一格。", cost: 125, cd: 9, hp: 500, belt: 1,
      damage: 52, interval: 2, color: "#7ee3cc" },
    flurry: { key: "flurry", name: "连星莓", desc: "每1.8秒连打三发，每发24。目标倒下后自动换敌。", cost: 125, cd: 8, hp: 450, belt: 1,
      damage: 24, interval: 1.8, color: "#f4779c" },
    drum: { key: "drum", name: "战鼓瓜", desc: "每1.2秒打40，第三击改为震伤目标周围一格各80。", cost: 150, cd: 9, hp: 550, belt: 1,
      damage: 40, interval: 1.2, color: "#ff9558" },
    scout: { key: "scout", name: "鹰眼葵", desc: "每2.2秒从相邻三路中狙击当前生命最高者，打96。", cost: 175, cd: 10, hp: 480, belt: 1,
      damage: 96, interval: 2.2, color: "#ffc74c" },
    ivy: { key: "ivy", name: "缚足藤", desc: "每2.4秒打60，定身0.9秒。巨人只停0.3秒。", cost: 150, cd: 10, hp: 720, belt: 1,
      damage: 60, interval: 2.4, color: "#87bf65" },
    velvet: { key: "velvet", name: "雪绒球", desc: "每1.2秒打36，目标已减速时额外造成64伤害。", cost: 125, cd: 8, hp: 480, belt: 1,
      damage: 36, interval: 1.2, color: "#aadfff" },
    comet: { key: "comet", name: "彗尾椒", desc: "每1.9秒打同行最远者90，同时灼伤最近的另一只45。", cost: 150, cd: 8, hp: 480, belt: 1,
      damage: 90, interval: 1.9, color: "#fa694a" },
    acid: { key: "acid", name: "酸浆草", desc: "每1.4秒打36，标记3秒。后续受到的伤害增加25%。", cost: 150, cd: 10, hp: 550, belt: 1,
      damage: 36, interval: 1.4, color: "#d3e851" },
    quake: { key: "quake", name: "震地芋", desc: "每1.6秒震击自身九宫格，各打56并减速3秒。", cost: 175, cd: 13, hp: 1900, belt: 1,
      damage: 56, interval: 1.6, color: "#bd977b" },
    lance: { key: "lance", name: "长矛兰", desc: "每1.1秒打30，连续刺同一只每次多15，最高90。", cost: 175, cd: 9, hp: 490, belt: 1,
      damage: 30, interval: 1.1, color: "#be99f4" },
    hive: { key: "hive", name: "蜂巢果", desc: "每1.4秒追击三路血最少者。打48，目标半血以下打96。", cost: 150, cd: 8, hp: 490, belt: 1,
      damage: 48, interval: 1.4, color: "#ffac29" },
    blade: { key: "blade", name: "回旋叶", desc: "每2.6秒穿透同行前方，0.45秒后返回，两次各42。", cost: 200, cd: 12, hp: 550, belt: 1,
      damage: 42, interval: 2.6, color: "#4fd4ab" },
    moss: { key: "moss", name: "铁甲苔", desc: "每秒重击近敌40。自身生命低于一半时改为100。", cost: 150, cd: 15, hp: 2600, belt: 1,
      damage: 40, interval: 1, color: "#759bb2" },
    bubble: { key: "bubble", name: "泡泡莲", desc: "每1.2秒打40，强制潜水目标浮出水面3秒。", cost: 100, cd: 7, hp: 550, belt: 0,
      damage: 40, interval: 1.2, color: "#65ddf3" },
    whirl: { key: "whirl", name: "漩涡藻", desc: "每2秒打65，波及两条水路一格内目标并向中心聚拢。", cost: 175, cd: 10, hp: 620, belt: 0,
      damage: 65, interval: 2, color: "#6391eb" },
    coral: { key: "coral", name: "珊瑚弓", desc: "每1.4秒向两条水路各射一箭，每箭48，潜水时翻倍。", cost: 150, cd: 9, hp: 600, belt: 0,
      damage: 48, interval: 1.4, color: "#ff8778" },
    anchor: { key: "anchor", name: "铁锚藕", desc: "每1.4秒横扫同行近敌55，每第三击定身1.5秒。", cost: 125, cd: 13, hp: 2200, belt: 0,
      damage: 55, interval: 1.4, color: "#97a2ea" },
    needle: { key: "needle", name: "飞针松", desc: "每 0.4 秒速射一针，造成 16 点伤害", cost: 75, cd: 5, hp: 350, belt: 1,
      damage: 16, interval: 0.4, color: "#65cd64" },
    briar: { key: "briar", name: "荆棘球", desc: "扎伤身前一格内所有敌人，每次 40 点", cost: 75, cd: 10, hp: 1600, belt: 1,
      damage: 40, interval: 1, color: "#df667d" },
    frostbell: { key: "frostbell", name: "霜铃花", desc: "冰铃对前两名敌人造成 32 点伤害并减速", cost: 125, cd: 8, hp: 350, belt: 1,
      damage: 32, interval: 1.3, color: "#66dafa" },
    ember: { key: "ember", name: "火星果", desc: "爆裂果实对目标及其相邻一格造成 65 点伤害", cost: 150, cd: 9, hp: 400, belt: 1,
      damage: 65, interval: 1.8, color: "#ff8036" },
    prism: { key: "prism", name: "虹晶兰", desc: "棱光贯穿同行前方全部目标，每次 38 点", cost: 175, cd: 10, hp: 375, belt: 1,
      damage: 38, interval: 1.4, color: "#b088fd" },
    siphon: { key: "siphon", name: "红心藤", desc: "吸取 42 点生命，每次命中回复自身 20 点", cost: 125, cd: 8, hp: 650, belt: 1,
      damage: 42, interval: 1, color: "#ed4271" },
    fan: { key: "fan", name: "扇羽竹", desc: "同时攻击本行和上下两行各一个目标，造成 35 点伤害", cost: 200, cd: 10, hp: 400, belt: 1,
      damage: 35, interval: 1.2, color: "#24c895" },
    hammer: { key: "hammer", name: "金锤葵", desc: "重击 85 点，击中带护甲的目标伤害翻倍", cost: 175, cd: 10, hp: 500, belt: 1,
      damage: 85, interval: 2, color: "#f2b637" },
    tide: { key: "tide", name: "潮汐藻", desc: "水面直种，两条水路各打 36 点并减速，可打潜水目标", cost: 125, cd: 7, hp: 450, belt: 0,
      damage: 36, interval: 1.2, color: "#21bcd9" },
    pearl: { key: "pearl", name: "珍珠莲", desc: "水面直种，珍珠弹跳攻击最多三个水路目标，每次 55 点", cost: 150, cd: 8, hp: 450, belt: 0,
      damage: 55, interval: 1.4, color: "#efa2f4" },
    sunflower:   { key: "sunflower",   name: "向日葵",   desc: "持续生产额外的阳光",               cost: 50,  cd: 7,  hp: 300,  sunInt: 10, sunAmt: 25, belt: 0 },
    peashooter:  { key: "peashooter",  name: "豌豆射手", desc: "向本行僵尸发射豌豆",               cost: 100, cd: 7,  hp: 300,  fire: 1.4, dmg: 20, burst: 1, belt: 5 },
    wallnut:     { key: "wallnut",     name: "坚果墙",   desc: "拥有坚硬外壳，阻挡僵尸前进",       cost: 50,  cd: 20, hp: 4000, belt: 4 },
    snowpea:     { key: "snowpea",     name: "寒冰射手", desc: "发射寒冰豌豆，造成伤害并减速",     cost: 175, cd: 8,  hp: 300,  fire: 1.5, dmg: 20, burst: 1, belt: 3 },
    repeater:    { key: "repeater",    name: "双发射手", desc: "每次连续发射两颗豌豆",             cost: 200, cd: 8,  hp: 300,  fire: 1.5, dmg: 20, burst: 2, belt: 2 },
    cherrybomb:  { key: "cherrybomb",  name: "樱桃炸弹", desc: "引爆周围区域内的所有僵尸",         cost: 150, cd: 35, hp: 300,  belt: 3 },
    mine:        { key: "mine",        name: "土豆地雷", desc: "破土后一碰即炸，清空上下左右一格内所有僵尸", cost: 25,  cd: 20, hp: 300,  belt: 4 },
    chomper:     { key: "chomper",     name: "大嘴花",   desc: "一口吞下整只僵尸，咀嚼时脆弱",     cost: 150, cd: 8,  hp: 300,  belt: 2 },
    threepeater: { key: "threepeater", name: "三线射手", desc: "同时在三条路线上发射豌豆",         cost: 325, cd: 8,  hp: 300,  fire: 1.5, dmg: 20, burst: 1, belt: 1 },
    jalapeno:    { key: "jalapeno",    name: "火爆辣椒", desc: "化作烈焰摧毁整条路线上的僵尸",     cost: 125, cd: 35, hp: 300,  belt: 3 },
    sparkreed:   { key: "sparkreed", name: "电光芦苇", desc: "水面直种，电击前方最近的敌人，包括潜水目标", cost: 100, cd: 6, hp: 400, belt: 0, damage: 50, interval: 1 },
    shellroot:   { key: "shellroot", name: "贝壳藻", desc: "水面直种，挡住敌人并每秒反击近身目标", cost: 50, cd: 16, hp: 3200, belt: 0, damage: 25, interval: 1 },
    lilypad:     { key: "lilypad",     name: "睡莲",     desc: "只能种在泳池水面，用来承托其它植物", cost: 25,  cd: 7.5, hp: 300,  belt: 0 },
  };

  // Skill, placement tip, and plant food effect.
  const GUIDE = {
    "clover": ["每秒打25，累计命中4次\n掉落25阳光。", "守在连续来敌的路上，\n边战斗边补阳光。", "额外产出50阳光，\n6秒内三倍攻速。"],
    "twin": ["每秒向前后各打一个目标，\n各36伤害。", "种在中段，回头打漏网敌人。", "立即刷新，6秒内三倍攻速。"],
    "medic": ["每1.2秒打36，命中时给\n附近一株植物回复45点。", "靠近前排，优先救治九宫格\n内血量比例最低的植物。", "九宫格内各治愈200，\n6秒内三倍攻速。"],
    "gust": ["每2秒打52并击退半格，\n巨人只退八分之一格。", "配合后排延长射击时间。", "全行击退，巨人少退，\n6秒内三倍攻速。"],
    "flurry": ["每1.8秒连打三发，每发24。\n目标倒下后自动换敌。", "适合连续清理残血敌人。", "立即刷新，6秒内三倍攻速。"],
    "drum": ["每1.2秒打40，第三击改为\n震伤目标周围一格各80。", "放在中间行，让鼓声波及两侧。", "下次必定震击，\n6秒内三倍攻速。"],
    "scout": ["每2.2秒从相邻三路中\n狙击当前生命最高者，打96。", "放在中路，优先消耗大怪。", "立即刷新，6秒内三倍攻速。"],
    "ivy": ["每2.4秒打60，定身0.9秒。\n巨人只停0.3秒。", "放在防线前，打断移动和啃咬。", "同行定身2秒，巨人1秒，\n6秒内三倍攻速。"],
    "velvet": ["每1.2秒打36，目标已减速\n时额外造成64伤害。", "和寒冰射手、霜铃花搭配。", "同行减速6秒，\n6秒内三倍攻速。"],
    "comet": ["每1.9秒打同行最远者90，\n同时灼伤最近的另一只45。", "前后夹击长队，削弱后援。", "立即刷新，6秒内三倍攻速。"],
    "acid": ["每1.4秒打36，标记3秒。\n后续受到的伤害增加25%。", "配合速射，标记可刷新不叠加。", "同行标记6秒，\n6秒内三倍攻速。"],
    "quake": ["每1.6秒震击自身九宫格，\n各打56并减速3秒。", "种在路口，能打身后的敌人。", "自身回复1000生命，\n6秒内三倍攻速。"],
    "lance": ["每1.1秒打30，连续刺同一只\n每次多15，最高90。", "盯住重甲，换目标会重置。", "立即刷新，6秒内三倍攻速。"],
    "hive": ["每1.4秒追击三路血最少者。\n打48，目标半血以下打96。", "搭配鹰眼葵，负责收尾。", "立即刷新，6秒内三倍攻速。"],
    "blade": ["每2.6秒穿透同行前方，\n0.45秒后返回，两次各42。", "对成排目标有效，回程能补刀。", "立即刷新，6秒内三倍攻速。"],
    "moss": ["每秒重击近敌40。自身生命\n低于一半时改为100。", "站在最前面，残血时反击更强。", "自身回复1000生命，\n6秒内三倍攻速。"],
    "bubble": ["每1.2秒打40，强制潜水目标\n浮出水面3秒。", "水面直种，让陆生射手也能打。", "双水路破潜6秒，\n6秒内三倍攻速。"],
    "whirl": ["每2秒打65，波及两条水路\n一格内目标并向中心聚拢。", "水面直种，配合范围攻击。", "立即刷新，6秒内三倍攻速。"],
    "coral": ["每1.4秒向两条水路各射一箭，\n每箭48，潜水时翻倍。", "水面直种，优先猎潜。", "立即刷新，6秒内三倍攻速。"],
    "anchor": ["每1.4秒横扫同行近敌55，\n每第三击定身1.5秒。", "水面直种，挡住成群的泳客。", "下次必定定身，\n6秒内三倍攻速。"],
    "sunflower": ["每10秒产出25阳光，不攻击。", "放在最后排，开局先种两株。", "立即产出3颗阳光。"],
    "peashooter": ["每1.4秒发射一颗豌豆，\n单发20伤害。", "放在后排，守住一条直线。", "6秒内攻击速度提升至3倍。"],
    "wallnut": ["用高生命值挡住敌人，不攻击。", "放在射手前方，注意撑杆跳。", "恢复至150%生命。"],
    "needle": ["每0.4秒射出一针，\n造成16伤害。", "开局放在后排，快速打单体。", "6秒内攻击速度提升至3倍。"],
    "briar": ["每秒刺伤前方一格内所有敌人，\n各40伤害。", "种在前排，配合减速留住敌人。", "6秒内攻击速度提升至3倍。"],
    "mine": ["埋下7秒后生效，\n接触时炸伤附近敌人1800点。", "提前埋在行进路线上，\n避免贴脸种。", "立即武装，已武装则添一颗雷。"],
    "snowpea": ["每1.5秒打出20伤害，减速3秒。", "放在后排，为同行射手争取时间。", "6秒内攻击速度提升至3倍。"],
    "frostbell": ["每1.3秒打击同行前两个目标，\n各32伤害并减速。", "放在长直道，控制成队敌人。", "6秒内攻击速度提升至3倍。"],
    "repeater": ["每1.5秒连射两发，\n每发20伤害。", "放在坚果后面，集中火力破甲。", "6秒内攻击速度提升至3倍。"],
    "hammer": ["每2秒重击85点，\n打未破的路障和铁桶时翻倍。", "放在重甲敌人多的路线后方。", "6秒内攻击速度提升至3倍。"],
    "chomper": ["吞掉近敌后消化16秒。\n对巨人改为重咬900点。", "前排单挑，后面配射手补伤害。", "结束消化，向前连咬最多3只。"],
    "siphon": ["每秒造成42伤害，\n命中后自身回复20点生命。", "放在中前排，持续攻击能自愈。", "6秒内攻击速度提升至3倍。"],
    "cherrybomb": ["1.1秒后爆炸，\n周围敌人受到1800伤害。", "一次性使用，种在敌群中心。", "立即引爆。"],
    "ember": ["每1.8秒爆裂，\n目标及周围一格各受65伤害。", "瞄准密集队伍，兼顾相邻路线。", "6秒内攻击速度提升至3倍。"],
    "prism": ["每1.4秒贯穿同行前方全部目标，\n各38伤害。", "放在最后排，整条路都能打。", "6秒内攻击速度提升至3倍。"],
    "jalapeno": ["0.9秒后火焰扫过整行，\n造成1800伤害。", "一次性使用，\n可救已被突破的路线。", "立即点燃整行。"],
    "threepeater": ["每1.5秒向三路各射一发，\n每发20伤害。", "避开边路，尽量让三路都能开火。", "6秒内攻击速度提升至3倍。"],
    "fan": ["每1.2秒攻击三路，\n每路命中一人，造成35伤害。", "中间行后排最合适，覆盖三路。", "6秒内攻击速度提升至3倍。"],
    "lilypad": ["在水面承托一株陆生植物，\n自身不攻击。", "先种睡莲，再在同格放陆生植物。", "为同行所有空水面铺满睡莲。"],
    "sparkreed": ["每秒电击同行最近目标50点，\n能击中潜水敌人。", "直接种在水路后排，\n前方放贝壳藻。", "6秒内攻击速度提升至3倍。"],
    "shellroot": ["阻挡水路敌人，\n每秒反击近敌25点。", "直接种在水路前排，\n逼潜水敌人上浮。", "恢复至150%生命。"],
    "tide": ["每1.2秒攻击两条水路，\n每路一人，36伤害并减速。", "直接种在水路后排，\n可打潜水目标。", "6秒内攻击速度提升至3倍。"],
    "pearl": ["每1.4秒弹跳攻击最多3个目标，\n各55伤害。", "直接种在水面，\n优先本行，可打潜水目标。", "6秒内攻击速度提升至3倍。"],
  };

  const REWARDS = ["mine", "snowpea", "cherrybomb", "repeater", "chomper", "threepeater", "jalapeno"];
  function unlockStage(key) {
    if (BLOOMS.includes(key)) return Math.floor(BLOOMS.indexOf(key) / 2);
    return GARDEN.includes(key) ? GARDEN.indexOf(key) : REWARDS.indexOf(key) + 1;
  }
  const stageRewards = stage => LAND_PLANT_ORDER.filter(k => unlockStage(k) === stage)
    .map(k => PLANTS[k].name).join("、");
  const STAGE_WAVES = [2, 3, 4, 5, 6, 7, 9, 12];
  const POOL_PICKS = ["sunflower", "peashooter", "wallnut", "lilypad", "sparkreed", "shellroot", "snowpea", "cherrybomb"];
  const SEED_KEYS = ["Digit1","Digit2","Digit3","Digit4","Digit5","Digit6","Digit7","Digit8","Digit9","Digit0","Minus","Equal","KeyB"];
  function pickRect(i) {
    if (i >= LAND_PLANT_ORDER.length) i += (9 - LAND_PLANT_ORDER.length % 9) % 9;
    return { x:41 + i % 9 * 87, y:157 + Math.floor(i / 9) * 89, w:81, h:83 };
  }
  const slotRect = (i, cap) => ({x:603 - cap * 47 + i * 94, y:74, w:88, h:74});
  function pickButtons(game) {
    const key = game.inspectKey;
    const locked = !game.unlocked.includes(key);
    const selected = game.deck.includes(key);
    const full = game.deck.length >= game.capacity;
    const label = locked ? "通过第 " + unlockStage(key) + " 关解锁" :
      selected ? "移出阵容" : full ? "卡槽已满" : "加入阵容";
    const buttons = {
      back: {x:42,y:650,w:154,h:56,label:"返回"},
      clear: {x:210,y:650,w:150,h:56,label:"清空 C"},
      recommend: {x:374,y:650,w:198,h:56,label:"推荐阵容 A"},
      toggle: {x:852,y:520,w:290,h:55,label,primary:!locked && !selected && !full},
      go: {x:842,y:644,w:310,h:62,label:"开始战斗",primary:true}
    };
    if (game.mode === "adventure") {
      if (game.stage > 1) buttons.prev = {x:46,y:91,w:132,h:50,label:"上一关"};
      if (game.stage < game.latestStage) buttons.next = {x:1022,y:91,w:132,h:50,label:"下一关"};
    }
    return buttons;
  }

  const ZOMBIES = {
    normal: { key: "normal", hp: 200,  speed: 20, score: 10 },
    cone:   { key: "cone",   hp: 350,  speed: 20, score: 15 },
    bucket: { key: "bucket", hp: 550,  speed: 18, score: 20 },
    flag:   { key: "flag",   hp: 220,  speed: 26, score: 15 },
    pole:   { key: "pole",   hp: 340,  speed: 20, score: 25, jumper: true, runSpeed: 44 },
    paper:  { key: "paper",  hp: 360,  speed: 19, score: 25, rageBelow: 210, rageSpeed: 2.5 },
    giant:  { key: "giant",  hp: 3000, speed: 13, score: 150, smash: 1100, smashInt: 1.7 },
    snorkel: { key: "snorkel", hp: 280, speed: 24, score: 30, diver: true },
  };

  function rep(k, n) { return Array.from({ length: n }, () => k); }

  const ADVENTURE_WAVES = [
    { zombies: ["normal"] },
    { zombies: rep("normal", 2) },
    { zombies: rep("normal", 3) },
    { zombies: [...rep("normal", 3), "cone"] },
    { zombies: [...rep("normal", 3), "cone", "flag"], flag: true },
    { zombies: [...rep("normal", 3), ...rep("cone", 2), "pole"] },
    { zombies: [...rep("normal", 2), ...rep("paper", 2), "bucket", ...rep("cone", 2)] },
    { zombies: [...rep("normal", 4), ...rep("pole", 3), ...rep("bucket", 2)] },
    { zombies: [...rep("paper", 3), ...rep("bucket", 3), ...rep("pole", 3), "flag"], flag: true },
    { zombies: [...rep("cone", 3), ...rep("bucket", 4), ...rep("paper", 3), ...rep("pole", 2)] },
    { zombies: [...rep("normal", 6), ...rep("cone", 3), ...rep("pole", 3), ...rep("paper", 3), "giant", "flag"], flag: true },
    { zombies: [...rep("giant", 2), ...rep("bucket", 4), ...rep("paper", 4), ...rep("pole", 4), ...rep("cone", 4), ...rep("normal", 6), "flag"], flag: true },
  ];

  const CONVEYOR_WAVES = [
    { zombies: rep("normal", 3) },
    { zombies: [...rep("normal", 3), ...rep("cone", 2)] },
    { zombies: [...rep("normal", 2), ...rep("cone", 2), ...rep("pole", 2)] },
    { zombies: [...rep("paper", 2), ...rep("cone", 3), "flag"], flag: true },
    { zombies: [...rep("bucket", 3), ...rep("pole", 3), ...rep("normal", 2)] },
    { zombies: [...rep("paper", 3), ...rep("bucket", 3), ...rep("cone", 3)] },
    { zombies: ["giant", ...rep("pole", 3), ...rep("cone", 3), ...rep("normal", 3), "flag"], flag: true },
    { zombies: [...rep("giant", 2), ...rep("bucket", 4), ...rep("paper", 3), ...rep("pole", 3), ...rep("normal", 4), "flag"], flag: true },
  ];

  const POOL_WAVES = [
    { zombies: ["normal"], limit: 1, gap: 10 },
    { zombies: ["normal", "snorkel"], limit: 1, gap: 9 },
    { zombies: ["normal", "cone", "snorkel"], limit: 2, gap: 8 },
    { zombies: ["normal", "cone", "pole", "snorkel"], limit: 2, gap: 7 },
    { zombies: ["normal", "cone", "snorkel", "snorkel", "flag"], flag: true, limit: 3, gap: 6 },
    { zombies: [...rep("paper", 2), ...rep("bucket", 3), ...rep("snorkel", 3)], limit: 4, gap: 4 },
    { zombies: [...rep("pole", 3), ...rep("paper", 2), ...rep("cone", 3), ...rep("snorkel", 3)], limit: 5, gap: 3.5 },
    { zombies: [...rep("bucket", 3), ...rep("paper", 2), ...rep("snorkel", 3), "giant", "flag"], flag: true },
    { zombies: ["giant", ...rep("bucket", 3), ...rep("pole", 3), ...rep("snorkel", 4), ...rep("cone", 3)] },
    { zombies: [...rep("giant", 2), ...rep("bucket", 4), ...rep("paper", 3), ...rep("snorkel", 5), ...rep("pole", 3), ...rep("normal", 5), "flag"], flag: true },
  ];

  function rand(a, b) { return a + Math.random() * (b - a); }
  function shuffle(arr) {
    for (let i = arr.length - 1; i > 0; i--) {
      const j = Math.floor(Math.random() * (i + 1));
      [arr[i], arr[j]] = [arr[j], arr[i]];
    }
    return arr;
  }
  function weightedChoice(items, weights) {
    let total = 0;
    for (const w of weights) total += w;
    let r = Math.random() * total;
    for (let i = 0; i < items.length; i++) {
      r -= weights[i];
      if (r <= 0) return items[i];
    }
    return items[items.length - 1];
  }
  function cellCenter(col, row) {
    return [BOARD_X + col * CELL_W + CELL_W * 0.5, BOARD_Y + row * CELL_H + CELL_H * 0.5];
  }
  function colAt(x) { return Math.floor((x - BOARD_X) / CELL_W); }
  function rowAt(y) { return Math.floor((y - BOARD_Y) / CELL_H); }
  function inBoard(x, y) { return x >= BOARD_X && x < BOARD_RIGHT && y >= BOARD_Y && y < BOARD_BOTTOM; }
  function inRect(x, y, r) { return x >= r.x && x <= r.x + r.w && y >= r.y && y <= r.y + r.h; }

  // ---------------- UI 区域常量 ----------------
  const TRAY_RECT = { x: 12, y: 6, w: 916, h: 108 };
  const SUN_PANEL = { x: 20, y: 14, w: 88, h: 92 };
  const SEED_W = 74, SEED_H = 92, SEED_Y = 14, SEED_X0 = 118, SEED_GAP = 6;
  const COMPACT_SEED_W = 58, COMPACT_SEED_GAP = 4;
  const FOOD_PANEL = { x: 936, y: 8, w: 74, h: 104 };
  const SHOVEL_RECT = { x: 1018, y: 8, w: 74, h: 104 };
  const TOP_MENU_BTN = { x: 1100, y: 10, w: 88, h: 42 };
  const SCORE_PANEL = { x: 1100, y: 58, w: 88, h: 54 };
  const PROGRESS_RECT = { x: 888, y: 724, w: 288, h: 22 };

  const MODE_BUTTONS = {
    adventure: { x: 126, y: 330, w: 222, h: 216, title: "1. 冒险模式", desc: "8 关庭院冒险\n闯关解锁植物" },
    endless:   { x: 368, y: 316, w: 222, h: 230, title: "2. 无尽生存", desc: "尸潮逐波强化\n挑战最高纪录" },
    conveyor:  { x: 610, y: 330, w: 222, h: 216, title: "3. 传送带关卡", desc: "无需阳光\n传送带随机发卡" },
    pool:      { x: 852, y: 330, w: 222, h: 216, title: "4. 泳池关卡", desc: "后院泳池夜战\n睡莲渡水 · 潜水僵尸" },
  };
  const PAUSE_RESUME_BTN  = { x: 450, y: 318, w: 300, h: 50 };
  const PAUSE_MUTE_BTN    = { x: 450, y: 380, w: 300, h: 50 };
  const PAUSE_RESTART_BTN = { x: 450, y: 442, w: 300, h: 50 };
  const PAUSE_MENU_BTN    = { x: 450, y: 504, w: 300, h: 50 };
  const RESTART_BTN = { x: 344, y: 488, w: 244, h: 60 };
  const MENU_BTN    = { x: 612, y: 488, w: 244, h: 60 };

  function seedRect(i, count = 10) {
    if (count > 10) {
      return { x: SEED_X0 + i * (COMPACT_SEED_W + COMPACT_SEED_GAP), y: SEED_Y, w: COMPACT_SEED_W, h: SEED_H };
    }
    return { x: SEED_X0 + i * (SEED_W + SEED_GAP), y: SEED_Y, w: SEED_W, h: SEED_H };
  }

  // ---------------- 波次管理器 ----------------
  function endlessWave(index) {
    const pool = [["normal", 6]];
    if (index >= 1) pool.push(["cone", 4]);
    if (index >= 2) pool.push(["pole", 3]);
    if (index >= 3) pool.push(["paper", 3]);
    if (index >= 4) pool.push(["bucket", 4]);
    const kinds = pool.map((p) => p[0]);
    const weights = pool.map((p) => p[1]);
    let count = 3 + Math.floor(index * 1.5);
    const huge = index % 5 === 4;
    if (huge) count = Math.floor(count * 1.5);
    const zombies = [];
    for (let i = 0; i < count; i++) zombies.push(weightedChoice(kinds, weights));
    if (huge) zombies.push("flag");
    if (index % 10 === 9) {
      for (let i = 0; i < 1 + Math.floor(index / 20); i++) zombies.push("giant");
    } else if (index >= 14 && index % 4 === 3) {
      zombies.push("giant");
    }
    return { zombies, flag: huge || index % 10 === 9 };
  }

  const ADVENTURE_GAPS = [8, 6, 5, 4.4, 3.8, 3.3, 3, 2.6, 2.3, 2, 1.65, 1.4];
  const ADVENTURE_PREP = [36, 34, 32, 30, 29, 28, 27, 26];
  function adventureWave(stage, index, base) {
    const zombies = base.zombies.slice();
    if (index === 0) {
      if (stage >= 3) zombies.push("normal");
    } else {
      zombies.push(index >= 2 || stage >= 5 ? "cone" : "normal");
      if (stage >= 4 && index >= 2) zombies.push(index % 2 === 0 ? "pole" : "cone");
      if (stage >= 6 && index >= 3) zombies.push(index % 2 ? "bucket" : "paper");
    }
    const limit = Math.min(zombies.length, 10, 1 + index + Math.floor((stage - 1) / 2));
    const gap = ADVENTURE_GAPS[index] * (1 - 0.035 * (stage - 1));
    return { ...base, zombies, limit, gap };
  }

  class WaveManager {
    constructor(mode, waveCount = ADVENTURE_WAVES.length, stage = 1) {
      this.mode = mode;
      this.stage = stage;
      this.combatTime = 0;
      this.endless = mode === "endless";
      if (mode === "adventure") {
        this.table = ADVENTURE_WAVES.slice(0, waveCount).map((wave, i) => adventureWave(stage, i, wave));
      } else {
        this.table = mode === "conveyor" ? CONVEYOR_WAVES : mode === "pool" ? POOL_WAVES : ADVENTURE_WAVES;
      }
      this.index = -1;
      this.snorkelAnnounced = false;
      this.timer = ({conveyor: 6, adventure: ADVENTURE_PREP[stage - 1], pool: 45})[mode] ?? 14;
      this.queue = [];
      this.spawnTimer = 0;
      this.rest = 0;
      this.spawned = 0;
      this.current = { zombies: [] };
      this.currentSize = 1;
      this.finished = false;
      this.total = this.endless ? 0 : this.table.reduce((s, w) => s + w.zombies.length, 0);
      this.flagMarks = [];
      if (!this.endless) {
        let acc = 0;
        for (const w of this.table) {
          acc += w.zombies.length;
          if (w.flag) this.flagMarks.push(acc / this.total);
        }
      }
    }
    get opening() {
      return (this.mode === "adventure" && this.index < 2) || (this.mode === "pool" && this.index < 5);
    }
    get pressure() {
      return this.mode === "adventure" ? Math.min(1, this.combatTime / 180) : 0;
    }
    get waveNumber() { return Math.max(1, this.index + 1); }
    get waveCount() { return this.endless ? 0 : this.table.length; }
    get hpMult() {
      if (this.mode === "adventure") return 1 + 0.02 * (this.stage - 1) + 0.15 * this.pressure;
      return this.endless ? 1 + 0.05 * Math.max(0, this.index) : 1;
    }
    get progress() {
      if (this.endless) return this.index < 0 ? 0 : 1 - this.queue.length / Math.max(1, this.currentSize);
      return Math.min(1, this.spawned / Math.max(1, this.total));
    }
    _wave(i) { return this.endless ? this.current : this.table[i]; }
    update(dt, game) {
      if (this.finished) return;
      if (this.index < 0) {
        this.timer -= dt;
        if (this.timer <= 0) this._beginWave(game);
        return;
      }
      this.combatTime += dt;
      if (this.queue.length) {
        const wave = this._wave(this.index);
        if (wave.limit) {
          this.spawnTimer = Math.max(0, this.spawnTimer - dt);
          if (!this.spawnTimer && game.liveZombies().length < wave.limit) {
            game.spawnZombie(this.queue.shift());
            this.spawned++;
            this.spawnTimer = wave.gap * (1 - 0.18 * this.pressure);
          }
          return;
        }
        this.spawnTimer -= dt;
        while (this.queue.length && this.spawnTimer <= 0) {
          game.spawnZombie(this.queue.shift());
          this.spawned++;
          const base = this._wave(this.index).flag ? 1.1 : 2.4;
          this.spawnTimer += base * rand(0.78, 1.22);
        }
        return;
      }
      if (!this.endless && this.index >= this.table.length - 1) {
        if (game.liveZombies().length === 0) this.finished = true;
        return;
      }
      if (this.opening) {
        if (game.liveZombies().length) return;
      } else if (game.liveZombies().length === 0 && this.rest > 3.2) this.rest = 3.2;
      this.rest -= dt;
      if (this.rest <= 0) this._beginWave(game);
    }
    _beginWave(game) {
      this.index++;
      if (this.endless) this.current = endlessWave(this.index);
      this.queue = shuffle(this._wave(this.index).zombies.slice());
      this.currentSize = Math.max(1, this.queue.length);
      this.spawnTimer = 0.25;
      this.rest = this.mode === "adventure"
        ? Math.max(3, 8 - 0.5 * (this.stage - 1) - this.index)
        : (this.opening ? 12 : 8);
      if (this._wave(this.index).flag) {
        const last = !this.endless && this.index === this.table.length - 1;
        game.announce(last ? "最后一波！死守防线！" : "一大波僵尸正在接近！", last ? "#ff8060" : "#ffc460");
        game.audio.play("wave", 0.85);
      } else if (this.queue.includes("giant")) {
        game.announce("警告：伽刚特尔巨人来袭！", "#ff966e");
        game.audio.play("wave", 0.85);
      } else if (this.queue.includes("snorkel") && !this.snorkelAnnounced) {
        this.snorkelAnnounced = true;
        game.announce("潜水来袭！用电光芦苇，或等它浮出水面", "#8cdaff");
        game.audio.play("wave", 0.6);
      } else {
        game.audio.play("wave", 0.2);
      }
    }
  }

  // ---------------- 主游戏对象 ----------------
  class Game {
    constructor(canvas) {
      this.canvas = canvas;
      this.ctx = canvas.getContext("2d");
      this.audio = new window.PVZAudio();
      this.bg = A.makeBackground();
      this.poolBg = null;
      this.menuBg = A.makeMenuBackdrop(drawWoodFrame, drawWell);
      this.cardBg = makeCardBackdrop();
      this.mouse = { x: 0, y: 0 };
      this.time = 0;
      this.menuTime = 0;
      this.mode = "adventure";
      this.state = "menu";
      this.save = this._loadSave();
      if (!this.save || typeof this.save !== "object" || Array.isArray(this.save)) this.save = {};
      this.cleared = Number.isInteger(this.save.cleared) ? Math.min(STAGE_WAVES.length, Math.max(0, this.save.cleared)) : 0;
      this.stage = this.latestStage;
      this.deck = [];
      this.reward = null;
      this.newRecord = false;
      this.resetRound();
    }

    _loadSave() {
      try {
        const raw = localStorage.getItem("pvz_25d_save");
        return raw ? JSON.parse(raw) : {};
      } catch (_) { return {}; }
    }
    _writeSave() {
      try { localStorage.setItem("pvz_25d_save", JSON.stringify(this.save)); } catch (_) {}
    }
    _recordEndless() {
      const waves = Math.max(0, this.waves.index);
      const bw = this.save.endlessWave || 0;
      const bs = this.save.endlessScore || 0;
      this.newRecord = waves > bw || (waves === bw && this.score > bs);
      if (this.newRecord) {
        this.save.endlessWave = waves;
        this.save.endlessScore = this.score;
        this._writeSave();
      }
    }

    isWater(row) { return this.pool && WATER_ROWS.includes(row); }

    resetRound() {
      const conv = this.mode === "conveyor";
      this.pool = this.mode === "pool";
      this.sun = ({conveyor: 0, adventure: 200, pool: 250})[this.mode] ?? START_SUN;
      this.food = 0;
      this.score = 0;
      this.newRecord = false;
      this.grid = Array.from({ length: ROWS }, () => Array(COLS).fill(null));
      this.lilyGrid = Array.from({ length: ROWS }, () => Array(COLS).fill(null));
      this.plants = [];
      this.lilies = [];
      this.bolts = [];
      this.zombies = [];
      this.peas = [];
      this.suns = [];
      this.particles = [];
      this.texts = [];
      this.corpses = [];
      this.fires = [];
      this.mowers = Array.from({ length: ROWS }, (_, row) => ({
        row, pool: this.isWater(row), x: MOWER_X, y: A.laneCenter(row) + 30, state: "idle", t: 0,
      }));
      this.waves = new WaveManager(this.mode, STAGE_WAVES[this.stage - 1], this.stage);
      this.enemies = [...new Set(this.waves.table.flatMap(w => w.zombies))];
      this.cooldowns = {};
      for (const k of PLANT_ORDER) this.cooldowns[k] = 0;
      this.belt = [];
      this.beltTimer = 1.0;
      this.selected = null;
      this.selectedSlot = null;
      this.dragging = false;
      this.skySunTimer = 3.0;
      this.winDelay = 0;
      this.shake = 0;
      this.sunPulse = 0;
      this.announceText = "";
      this.announceColor = "#fff";
      this.announceTimer = 0;
      this.announceMax = 1;
      this.recentRows = [];
      this.recentGiantRows = [];
    }

    get latestStage() { return Math.min(this.cleared + 1, STAGE_WAVES.length); }
    get catalog() { return this.pool ? PLANT_ORDER : LAND_PLANT_ORDER; }
    get unlocked() {
      return this.mode === "adventure" ? this.catalog.filter(k => unlockStage(k) <= this.cleared) : this.catalog;
    }
    get capacity() { return this.mode === "adventure" ? Math.min(3 + this.cleared, 6) : (this.pool ? 8 : 6); }

    start(mode) {
      if (mode) {
        this.mode = mode;
        this.stage = this.latestStage;
        this.deck = [];
      } else if (this.state === "won" && this.mode === "adventure") {
        this.stage = Math.min(this.stage + 1, this.latestStage);
      }
      this.reward = null;
      this.inspectKey = this.deck[0] || "sunflower";
      this.resetRound();
      this.pickHint = "";
      if (this.mode === "conveyor") this.beginBattle();
      else this.state = "choosing";
    }
    toggleCard(key) {
      if (this.state !== "choosing" || !this.catalog.includes(key)) return;
      this.inspectKey = key;
      this.pickHint = "";
      if (this.deck.includes(key)) this.deck.splice(this.deck.indexOf(key), 1);
      else if (!this.unlocked.includes(key)) this.pickHint = "通过冒险第 " + unlockStage(key) + " 关解锁";
      else if (this.deck.length >= this.capacity) this.pickHint = "卡槽已满，点击上方卡槽移除";
      else this.deck.push(key);
    }
    pickAction(action) {
      if (this.state !== "choosing") return;
      this.pickHint = "";
      if (action === "toggle") this.toggleCard(this.inspectKey);
      else if (action === "back") this.toMenu();
      else if (action === "clear") this.deck = [];
      else if (action === "recommend") {
        let seeds = this.pool ? POOL_PICKS : this.unlocked;
        if (this.mode === "adventure") {
          seeds = seeds.slice(0, 3);
          for (let i = Math.min(this.cleared, REWARDS.length); i > 0; i--) seeds.push(REWARDS[i - 1], GARDEN[i]);
        }
        this.deck = seeds.slice(0, this.capacity);
      }
      else if (action === "go") this.beginBattle();
      else if (this.mode === "adventure" && (action === "prev" || action === "next")) {
        this.stage = Math.max(1, Math.min(this.latestStage, this.stage + (action === "next" ? 1 : -1)));
        this.resetRound();
      }
    }
    beginBattle() {
      if (this.mode !== "conveyor") {
        if (this.state !== "choosing") return;
        if (!this.deck.length) { this.pickHint = "请先选择植物"; return; }
      } else {
        this.belt.push("peashooter");
        for (let i = 0; i < 2; i++) this.belt.push(this._rollBelt());
      }
      this.state = "playing";
      const prompt = this.mode === "conveyor" ? "传送带已启动！拾取卡包部署防线！"
        : (this.mode === "pool" ? "芦苇远程电击，贝壳藻近身反击，睡莲承托植物" : "准备种植植物！");
      this.announce(prompt, "#e4f0ce");
      this.audio.play("plant", 0.6);
    }

    toMenu() {
      this.state = "menu";
      this.menuTime = 0;
      this.deselect();
    }

    cards() {
      if (this.mode === "conveyor") return this.belt;
      return this.deck;
    }
    _rollBelt() {
      const keys = PLANT_ORDER.filter((k) => PLANTS[k].belt > 0);
      return weightedChoice(keys, keys.map((k) => PLANTS[k].belt));
    }
    deselect() { this.selected = null; this.selectedSlot = null; this.dragging = false; }

    selectSeed(key, drag = false, slot = null) {
      if (this.state !== "playing" || !this.cards().includes(key)) return;
      if (this.selected === key && this.selectedSlot === slot) { this.deselect(); return; }
      if (this.mode !== "conveyor" && PLANTS[key]) {
        const spec = PLANTS[key];
        if (this.cooldowns[spec.key] > 0) { this.toast("种子还在装填冷却中"); this.audio.play("error", 0.5); return; }
        if (this.sun < spec.cost) { this.toast("阳光不足！"); this.audio.play("error", 0.5); return; }
      }
      this.selected = key; this.selectedSlot = slot; this.dragging = drag;
    }

    selectFood(drag = false) {
      if (this.selected === "food") this.deselect();
      else if (this.food <= 0) { this.toast("还没有能量豆"); this.audio.play("error", 0.5); }
      else { this.deselect(); this.selected = "food"; this.dragging = drag; this.toast("点击或拖到植物上喂食能量豆"); }
    }

    _makePlant(spec, col, row) {
      const [cx, cy] = cellCenter(col, row);
      return {
        kind: spec.key, spec, col, row, cx, cy,
        maxHp: spec.hp, hp: spec.hp, t: rand(0, 3), flash: 0, dead: false, boost: 0, sparkle: 0,
        timer: spec.interval ? 0 : (spec.sunInt ? spec.sunInt * 0.55 : rand(0.15, 0.55)),
        attacks: 0, focus: null, streak: 0, followups: 0, delay: 0,
        pending: 0, pendingShots: 0,
        fuse: spec.key === "cherrybomb" ? 1.1 : (spec.key === "jalapeno" ? 0.9 : 0),
        arm: 0, armed: false, chew: 0,
      };
    }

    canPlace(col, row) {
      if (this.state !== "playing" || !this.cards().includes(this.selected)) return false;
      const spec = PLANTS[this.selected];
      const water = this.isWater(row);
      if (WATER_PLANTS.includes(spec.key)) {
        if (!water || this.lilyGrid[row][col] || this.grid[row][col]) return false;
      } else if (water) {
        if (this.grid[row][col] || !this.lilyGrid[row][col]) return false;
      } else if (this.grid[row][col]) {
        return false;
      }
      if (this.mode === "conveyor") return true;
      return this.sun >= spec.cost && this.cooldowns[spec.key] <= 0;
    }

    tryPlant(col, row) {
      if (this.state !== "playing" || !this.cards().includes(this.selected)) return false;
      const spec = PLANTS[this.selected];
      const belt = this.mode === "conveyor";
      const water = this.isWater(row);
      if (WATER_PLANTS.includes(spec.key)) {
        if (!water) { this.toast("水生植物只能种在泳池水面上"); this.audio.play("error", 0.5); return false; }
        if (this.lilyGrid[row][col] || this.grid[row][col]) { this.toast("这格已经种了植物"); this.audio.play("error", 0.5); return false; }
      } else if (water) {
        if (this.grid[row][col]) { this.toast("这格已经种了植物"); this.audio.play("error", 0.5); return false; }
        if (!this.lilyGrid[row][col]) { this.toast("水面上需要先种睡莲"); this.audio.play("error", 0.5); return false; }
      } else if (this.grid[row][col]) {
        this.toast("这格已经种了植物"); this.audio.play("error", 0.5); return false;
      }
      if (!belt) {
        if (this.cooldowns[spec.key] > 0) { this.toast("种子还在装填冷却中"); this.audio.play("error", 0.5); return false; }
        if (this.sun < spec.cost) { this.toast("阳光不足！"); this.audio.play("error", 0.5); return false; }
      }
      const plant = this._makePlant(spec, col, row);
      if (spec.key === "lilypad") {
        this.lilyGrid[row][col] = plant;
        this.lilies.push(plant);
      } else {
        this.grid[row][col] = plant;
        this.plants.push(plant);
      }
      if (belt) {
        if (this.selectedSlot != null && this.belt[this.selectedSlot] === spec.key) this.belt.splice(this.selectedSlot, 1);
        else { const idx = this.belt.indexOf(spec.key); if (idx >= 0) this.belt.splice(idx, 1); }
      } else {
        this.sun -= spec.cost;
        this.cooldowns[spec.key] = spec.cd;
      }
      this.deselect();
      this.audio.play("plant", 0.75);
      if (spec.key === "lilypad") {
        this.burst(plant.cx, plant.cy + 26, 8, "rgb(150,222,248)", 80, 2.6);
        this.burst(plant.cx, plant.cy + 20, 5, "rgb(116,204,96)", 60, 2.2);
      } else {
        this.burst(plant.cx, plant.cy + 36, 8, "rgb(132,90,48)", 76, 2.6);
        this.burst(plant.cx, plant.cy + 32, 5, "rgb(108,196,56)", 64, 2.2);
      }
      return true;
    }

    useShovel(col, row) {
      let p = this.grid[row][col];
      if (!p && this.isWater(row)) {
        p = this.lilyGrid[row][col];
        if (p) {
          this.lilyGrid[row][col] = null;
          p.dead = true;
          this.burst(p.cx, p.cy + 22, 10, "rgb(150,222,248)", 90, 3);
          this.audio.play("plant", 0.5);
          this.deselect();
          return;
        }
      }
      if (!p) { this.audio.play("error", 0.5); return; }
      this.grid[row][col] = null;
      p.dead = true;
      this.burst(p.cx, p.cy + 22, 10, "rgb(134,92,48)", 90, 3);
      this.audio.play("plant", 0.5);
      this.deselect();
    }

    _push(z) {
      z.x = Math.min(SCREEN_W - 8, z.x + (z.spec.smash ? 12 : 48));
    }

    _gardenFood(p) {
      p.timer = 0;
      if (p.kind === "clover") {
        for (let i = 0; i < 2; i++) this.spawnSunFromPlant(p);
      } else if (p.kind === "medic") {
        for (const a of this.plants) {
          if (!a.dead && a.hp < a.maxHp && Math.abs(a.row - p.row) <= 1 && Math.abs(a.col - p.col) <= 1)
            a.hp = Math.min(a.maxHp, a.hp + 200);
        }
      } else if (p.kind === "moss" || p.kind === "quake") {
        p.hp = Math.min(p.maxHp, p.hp + 1000);
      } else if (p.kind === "drum" || p.kind === "anchor") {
        p.attacks = 2;
      } else if (["bubble", "gust", "ivy", "velvet", "acid"].includes(p.kind)) {
        for (const z of this.liveZombies()) {
          if (z.jumping || z.x > SCREEN_W - 8) continue;
          if (p.kind === "bubble" && z.spec.diver) z.surfaced = 6;
          else if (z.row === p.row && !z.submerged) {
            if (p.kind === "gust") this._push(z);
            if (p.kind === "ivy") z.rooted = z.spec.smash ? 1 : 2;
            if (p.kind === "velvet") z.slow = 6;
            if (p.kind === "acid") z.marked = 6;
          }
        }
      }
    }

    useFood(col, row) {
      let p = this.grid[row][col];
      if (!p && this.isWater(row)) p = this.lilyGrid[row][col];
      if (!p || p.dead) { this.audio.play("error", 0.5); return; }
      this.food--;
      p.boost = BOOST_TIME;
      if (GARDEN.includes(p.kind)) this._gardenFood(p);
      if (p.kind === "sunflower") {
        p.boost = 1.2;
        for (let i = 0; i < 3; i++) this.spawnSunFromPlant(p);
      } else if (p.kind === "wallnut" || p.kind === "shellroot") {
        p.hp = p.maxHp * 1.5;
      } else if (p.kind === "cherrybomb" || p.kind === "jalapeno") {
        p.fuse = Math.min(p.fuse, 0.05);
      } else if (p.kind === "mine") {
        const wasArmed = p.armed;
        p.arm = 1;
        p.armed = true;
        if (wasArmed) {
          const empties = [];
          for (let r = 0; r < ROWS; r++) for (let c = 0; c < COLS; c++) if (!this.grid[r][c] && (!this.isWater(r) || this.lilyGrid[r][c])) empties.push([c, r]);
          if (empties.length) {
            const [bc, br] = empties[Math.floor(Math.random() * empties.length)];
            const bonus = this._makePlant(PLANTS.mine, bc, br);
            bonus.arm = 1;
            bonus.armed = true;
            this.grid[br][bc] = bonus;
            this.plants.push(bonus);
            this.burst(bonus.cx, bonus.cy + 20, 12, "rgb(170,120,80)", 90, 3);
          }
        }
      } else if (p.kind === "lilypad") {
        for (let c = 0; c < COLS; c++) {
          if (this.lilyGrid[p.row][c] || this.grid[p.row][c]) continue;
          const lily = this._makePlant(PLANTS.lilypad, c, p.row);
          this.lilyGrid[p.row][c] = lily;
          this.lilies.push(lily);
          this.burst(lily.cx, lily.cy + 20, 10, "rgb(150,230,170)", 90, 3);
        }
        this.audio.play("plant", 0.6);
      } else if (p.kind === "chomper") {
        p.chew = 0;
        const victims = this.zombies
          .filter((z) => z.row === p.row && !z.dead && !z.jumping && !z.submerged && z.x >= p.cx - CELL_W / 2 && z.x <= p.cx + CELL_W * 2.6)
          .sort((a, b) => a.x - b.x);
        for (const z of victims.slice(0, 3)) {
          if (z.spec.smash) {
            this.damageZombie(z, CHOMP_VS_GIANT);
            this.burst(z.x - 10, z.y - 10, 10, "rgb(200,60,70)", 120, 3);
          } else {
            z.swallowed = true;
            this.burst(z.x, z.y - 10, 12, "rgb(200,150,240)", 120, 3);
            this.killZombie(z);
          }
        }
        if (victims.length) this.audio.play("chomp", 0.9);
      }
      this.audio.play("food", 0.8);
      this.burst(p.cx, p.cy, 14, "rgb(150,255,170)", 120, 3);
      this.addText("MAX!", p.cx, p.cy - 50, "#aaffbe", 24, 0.9, -48);
      if (this.food <= 0) this.deselect();
    }

    collectSun(s) {
      if (s.state === "collect" || s.state === "gone") return;
      if (s.kind === "food") {
        if (this.food >= FOOD_MAX) {
          s.life = Math.max(s.life, 6.0);
          this.toast("能量豆已满，请先使用！");
          this.audio.play("error", 0.45);
          return;
        }
        s.origin = [s.x, s.y]; s.state = "collect"; s.flyT = 0;
        this.food++;
        this.audio.play("food", 0.7);
        this.burst(s.x, s.y, 10, "rgb(150,255,170)", 90, 3);
        this.addText("+能量豆", s.x, s.y - 16, "#b4ffc4", 20, 0.9, -46);
        return;
      }
      s.origin = [s.x, s.y]; s.state = "collect"; s.flyT = 0;
      this.sun += s.value;
      this.sunPulse = 1;
      this.audio.play("sun", 0.7);
      this.burst(s.x, s.y, 10, "rgb(255,238,150)", 90, 3);
      this.addText("+" + s.value, s.x, s.y - 16, "#fff0aa", 22, 0.8, -46);
    }

    spawnSunFromPlant(p) {
      this.suns.push({
        x: p.cx + rand(-6, 6), y: p.cy - 10, targetY: p.cy + 28, value: p.spec.sunAmt,
        kind: "sun", hop: true, vx: rand(-34, 34), vy: -140, state: "fall", t: rand(0, 6),
        life: SUN_LIFETIME, radius: 22, flyT: 0, origin: [p.cx, p.cy], target: [64, 44],
      });
    }

    spawnZombie(kind) {
      const avoid = new Set(this.recentRows.slice(-2));
      if (kind === "giant") for (const r of this.recentGiantRows.slice(-2)) avoid.add(r);
      let row;
      if (kind === "snorkel" && this.pool) {
        const water = WATER_ROWS.filter((r) => !avoid.has(r));
        const poolRows = water.length ? water : WATER_ROWS;
        row = poolRows[Math.floor(Math.random() * poolRows.length)];
      } else {
        const lanes = [0, 1, 2, 3, 4].filter(r => !this.isWater(r) || ["normal", "cone", "bucket"].includes(kind));
        let choices = lanes.filter((r) => !avoid.has(r));
        if (!choices.length && kind === "giant") {
          const lastG = this.recentGiantRows.slice(-1);
          choices = lanes.filter((r) => !lastG.includes(r));
        }
        row = choices.length ? choices[Math.floor(Math.random() * choices.length)] : lanes[Math.floor(Math.random() * lanes.length)];
      }
      this.recentRows.push(row);
      if (kind === "giant") this.recentGiantRows.push(row);
      const spec = ZOMBIES[kind];
      const hm = this.waves.hpMult;
      const water = this.isWater(row);
      this.zombies.push({
        kind, spec, row, water,
        x: ZOMBIE_SPAWN_X + rand(0, 56), y: A.laneCenter(row) + 8,
        maxHp: spec.hp * hm, hp: spec.hp * hm, rageHp: (spec.rageBelow || 0) * hm,
        armorBroken: false, armorHp: (kind === "cone" || kind === "bucket") ? 200 * hm : 0,
        speed: spec.speed * rand(0.92, 1.08), t: rand(0, 10),
        marked: 0, surfaced: 0, rooted: 0,
        flash: 0, slow: 0, eating: false, dead: false, swallowed: false, raged: false,
        rageStun: 0, eatSfx: 0.25,
        pole: !!spec.jumper, jumping: false, jumpT: 0, jumpFrom: 0, jumpY: 0,
        smashTimer: spec.smash ? spec.smashInt * 0.5 : 0,
        get submerged() { return !!(this.spec.diver && this.water && !this.surfaced && !this.eating && !this.jumping); },
      });
    }

    _visualKind(z) {
      return (z.armorBroken && (z.kind === "cone" || z.kind === "bucket")) ? "normal" : z.kind;
    }

    damageZombie(z, amount, slow = false) {
      if (z.dead) return;
      z.hp -= amount * (z.marked ? 1.25 : 1);
      z.flash = 1;
      if (slow) z.slow = Math.max(z.slow, SLOW_DURATION);
      if (z.hp <= 0) { this.killZombie(z); return; }
      if (!z.armorBroken && z.armorHp && z.hp <= z.armorHp) {
        z.armorBroken = true;
        this.burst(z.x - 4, z.y - 42, 10, z.kind === "cone" ? "rgb(240,126,32)" : "rgb(168,174,184)", 120, 3.2);
      }
      if (!z.raged && z.rageHp && z.hp <= z.rageHp) {
        z.raged = true;
        z.rageStun = 0.35;
        this.burst(z.x - 20, z.y - 6, 10, "rgb(236,230,208)", 100, 2.6);
        this.addText("!!", z.x, z.y - 70, "#ff7860", 28, 0.9, -40);
        this.audio.play("wave", 0.25);
      }
    }

    killZombie(z) {
      if (z.dead) return;
      z.dead = true;
      this.score += z.spec.score;
      if (!z.swallowed) {
        this.burst(z.x, z.y - 4, 12, "rgb(136,158,108)", 140, 3);
        this.corpses.push({ kind: this._visualKind(z), x: z.x, y: z.y + 40, raged: z.raged, row: z.row, t: 0, life: 0.72 });
      }
      this.addText("+" + z.spec.score, z.x, z.y - 46, "#ffec96", 18, 0.7, -40);
      if (z.kind === "flag" || z.kind === "giant" || Math.random() < FOOD_DROP_CHANCE) {
        const fx = Math.min(Math.max(z.x, BOARD_X + 20), BOARD_RIGHT - 20);
        this.suns.push({
          x: fx, y: z.y - 16, targetY: z.y + 28, value: 1, kind: "food",
          state: "idle", t: rand(0, 6), life: 14, radius: 18, flyT: 0, origin: [fx, z.y], target: [973, 44],
        });
      }
    }

    explodeMine(p) {
      if (p.dead) return;
      p.dead = true;
      for (const z of this.zombies) {
        if (z.dead) continue;
        const dr = Math.abs(z.row - p.row);
        const dx = Math.abs(z.x - p.cx);
        if ((dr === 0 && dx <= CELL_W * 1.55) || (dr === 1 && dx <= CELL_W * 0.95)) {
          this.killZombie(z);
        }
      }
      this.audio.play("explode", 0.9);
      this.shake = Math.max(this.shake, 0.42);
      const cols = ["rgb(255,214,92)", "rgb(255,148,56)", "rgb(224,70,52)", "rgb(146,98,52)"];
      for (let i = 0; i < 38; i++) {
        const a = rand(0, 6.283), sp = rand(70, 380);
        this.particles.push({
          x: p.cx, y: p.cy + 12, vx: Math.cos(a) * sp, vy: Math.sin(a) * sp - 40,
          life: rand(0.3, 0.78), maxLife: 0.78, color: cols[i % 4], size: rand(2.8, 6), gravity: 260,
        });
      }
      this.addText("SPUDOW!", p.cx, p.cy - 40, "#ffe282", 28, 0.95, -48);
    }

    explode(x, y, radius, damage, small = false, row = null) {
      for (const z of this.zombies) {
        if (z.dead) continue;
        const hit = row !== null
          ? (Math.abs(z.row - row) <= 1 && Math.abs(z.x - x) <= CELL_W * 1.65)
          : ((z.x - x) * (z.x - x) + (z.y - y) * (z.y - y) <= radius * radius);
        if (hit) this.damageZombie(z, damage);
      }
      this.audio.play("explode", small ? 0.7 : 1.0);
      this.shake = Math.max(this.shake, small ? 0.28 : 0.5);
      const cols = ["rgb(255,214,92)", "rgb(255,150,60)", "rgb(224,70,52)", "rgb(120,40,30)"];
      for (let i = 0; i < (small ? 24 : 44); i++) {
        const a = rand(0, 6.283), sp = rand(60, small ? 300 : 460);
        this.particles.push({
          x, y, vx: Math.cos(a) * sp, vy: Math.sin(a) * sp,
          life: rand(0.3, 0.8), maxLife: 0.8, color: cols[i % 4], size: rand(2.5, 6), gravity: 260,
        });
      }
      this.addText("BOOM!", x, y - 40, "#ffe296", small ? 24 : 30, 0.9, -50);
    }

    fireLane(row, x) {
      this.fires.push({ row, origin: x, left: x, right: x, age: 0, hit: new Set(), dead: false });
      this.audio.play("fire", 1.0);
      this.shake = Math.max(this.shake, 0.3);
      this.burst(x, A.laneCenter(row), 20, "rgb(255,170,60)", 200, 4);
    }

    burst(x, y, count, color, spread = 120, size = 3) {
      for (let i = 0; i < count; i++) {
        const a = rand(0, 6.283), sp = rand(20, spread);
        const lf = rand(0.25, 0.6);
        this.particles.push({ x, y, vx: Math.cos(a) * sp, vy: Math.sin(a) * sp - 30, life: lf, maxLife: lf, color, size: size * rand(0.7, 1.3), gravity: 180 });
      }
    }

    addText(text, x, y, color = "#fff", size = 20, life = 0.9, vy = -36) {
      this.texts.push({ text, x, y, color, size, life, maxLife: life, vy });
    }
    toast(msg) { this.addText(msg, this.mouse.x || 600, Math.max(HUD_H + 28, (this.mouse.y || 300) - 26), "#ffd6aa", 18, 0.95, -24); }
    announce(msg, color = "#fff") { this.announceText = msg; this.announceColor = color; this.announceMax = 3.0; this.announceTimer = 3.0; }
    liveZombies() { return this.zombies.filter((z) => !z.dead); }
    lose() {
      if (this.state !== "playing") return;
      this.state = "lost"; this.shake = 0.6; this.audio.play("lose", 1.0);
      if (this.mode === "endless") this._recordEndless();
    }
    win() {
      if (this.state !== "playing") return;
      this.state = "won"; this.audio.play("win", 1.0);
      if (this.mode === "adventure" && this.stage > this.cleared) {
        this.cleared = this.stage;
        this.save.cleared = this.stage;
        this.reward = REWARDS[this.stage - 1] || null;
        this._writeSave();
      }
    }

    // ---------------- 输入处理（兼容触屏与鼠标） ----------------
    onPointerDown(x, y, button = 0) {
      this.audio.unlock();
      this.mouse = { x, y };

      if (this.state === "choosing") {
        if (button !== 0) return;
        for (const [action, r] of Object.entries(pickButtons(this))) {
          if (inRect(x, y, r)) { this.pickAction(action); return; }
        }
        const card = this.catalog.find((key, i) => inRect(x, y, pickRect(i)));
        const slot = this.deck.find((key, i) => inRect(x, y, slotRect(i, this.capacity)));
        if (card) { this.inspectKey = card; this.pickHint = ""; }
        if (slot) this.toggleCard(slot);
        return;
      }
      if (this.state === "menu") {
        if (button === 0) {
          for (const [mode, rect] of Object.entries(MODE_BUTTONS)) {
            if (inRect(x, y, rect)) { this.start(mode); break; }
          }
        }
        return;
      }
      if (this.state === "paused") {
        if (button === 0) {
          if (inRect(x, y, PAUSE_RESUME_BTN)) this.state = "playing";
          else if (inRect(x, y, PAUSE_MUTE_BTN)) this.audio.toggleMute();
          else if (inRect(x, y, PAUSE_RESTART_BTN)) this.start();
          else if (inRect(x, y, PAUSE_MENU_BTN)) this.toMenu();
        }
        return;
      }
      if (this.state === "won" || this.state === "lost") {
        if (button === 0) {
          if (inRect(x, y, RESTART_BTN)) this.start();
          else if (inRect(x, y, MENU_BTN)) this.toMenu();
        }
        return;
      }
      if (button === 2) { this.deselect(); return; }
      if (button !== 0) return;

      // 优先拾取阳光与能量豆（触屏放大判定半径）
      for (let i = this.suns.length - 1; i >= 0; i--) {
        const s = this.suns[i];
        if (s.state === "gone" || s.state === "collect") continue;
        const dx = x - s.x, dy = y - s.y;
        if (dx * dx + dy * dy <= (s.radius + 18) * (s.radius + 18)) {
          this.collectSun(s);
          return;
        }
      }

      if (y < HUD_H) {
        const cards = this.cards();
        for (let i = 0; i < cards.length; i++) {
          if (inRect(x, y, seedRect(i, cards.length))) { this.selectSeed(cards[i], true, i); return; }
        }
        if (inRect(x, y, SHOVEL_RECT)) {
          if (this.selected === "shovel") this.deselect();
          else { this.deselect(); this.selected = "shovel"; this.dragging = true; }
        } else if (inRect(x, y, FOOD_PANEL)) {
          this.selectFood(true);
        } else if (inRect(x, y, TOP_MENU_BTN)) {
          this.deselect(); this.state = "paused";
        }
        return;
      }

      if (inBoard(x, y) && this.selected) {
        const col = colAt(x), row = rowAt(y);
        if (this.selected === "shovel") this.useShovel(col, row);
        else if (this.selected === "food") this.useFood(col, row);
        else this.tryPlant(col, row);
      } else if (this.selected) {
        this.deselect();
      }
    }

    onPointerMove(x, y) { this.mouse = { x, y }; }

    onPointerUp(x, y) {
      this.mouse = { x, y };
      if (this.state === "playing" && this.dragging && this.selected && inBoard(x, y)) {
        const col = colAt(x), row = rowAt(y);
        if (this.selected === "shovel") this.useShovel(col, row);
        else if (this.selected === "food") this.useFood(col, row);
        else if (PLANTS[this.selected]) this.tryPlant(col, row);
      }
      this.dragging = false;
    }

    onKeyDown(code) {
      if (code === "KeyM") {
        const m = this.audio.toggleMute();
        this.toast(m ? "已静音" : "已开启声音");
        return;
      }
      if (this.state === "menu") {
        if (code === "Digit1" || code === "Enter" || code === "Space") this.start("adventure");
        else if (code === "Digit2") this.start("endless");
        else if (code === "Digit3") this.start("conveyor");
        else if (code === "Digit4") this.start("pool");
        return;
      }
      if (this.state === "choosing") {
        const action = {Escape:"back", KeyQ:"back", Enter:"go", Space:"go", KeyA:"recommend", KeyC:"clear",
                        ArrowLeft:"prev", ArrowRight:"next"}[code];
        if (action) this.pickAction(action);
        else this.toggleCard(this.catalog[SEED_KEYS.indexOf(code)]);
        return;
      }
      if (code === "KeyR") { this.start(); return; }
      if (code === "KeyQ") { this.toMenu(); return; }
      if (this.state === "won" || this.state === "lost") {
        if (code === "Enter" || code === "Space") this.start();
        else if (code === "Escape") this.toMenu();
        return;
      }
      if (code === "Space") { this.state = this.state === "playing" ? "paused" : "playing"; return; }
      if (code === "Escape") {
        if (this.state === "playing") { if (this.selected) this.deselect(); else this.state = "paused"; }
        else if (this.state === "paused") this.state = "playing";
        return;
      }
      if (this.state !== "playing") return;
      if (code === "KeyF") { this.selectFood(); return; }
      const idx = SEED_KEYS.indexOf(code);
      if (idx >= 0 && idx < this.cards().length) this.selectSeed(this.cards()[idx], false, idx);
    }

    // ---------------- 每帧更新 ----------------
    update(dt) {
      this.time += dt;
      this.sunPulse = Math.max(0, this.sunPulse - dt * 2.5);
      this.shake = Math.max(0, this.shake - dt);
      if (this.announceTimer > 0) this.announceTimer = Math.max(0, this.announceTimer - dt);

      if (this.state === "menu") { this.menuTime += dt; return; }
      if (this.state === "paused" || this.state === "choosing") return;
      if (this.state === "won" || this.state === "lost") { this._updateEffects(dt); return; }

      for (const k of PLANT_ORDER) {
        if (this.cooldowns[k] > 0) this.cooldowns[k] = Math.max(0, this.cooldowns[k] - dt);
      }
      this.waves.update(dt, this);

      if (this.mode === "conveyor") {
        this.beltTimer -= dt;
        if (this.beltTimer <= 0) {
          this.beltTimer = BELT_INTERVAL;
          if (this.belt.length < BELT_MAX) { this.belt.push(this._rollBelt()); this.audio.play("plant", 0.25); }
        }
      } else {
        this.skySunTimer -= dt;
        if (this.skySunTimer <= 0) {
          this.skySunTimer = this.waves.opening ? rand(4, 5) : rand(6.5, 9.5);
          const x = rand(BOARD_X + 34, BOARD_RIGHT - 34);
          this.suns.push({
            x, y: HUD_H + 8, targetY: rand(BOARD_Y + 70, BOARD_BOTTOM - 40), value: SUN_VALUE,
            kind: "sun", state: "fall", t: rand(0, 6), life: SUN_LIFETIME, radius: 22,
            flyT: 0, origin: [x, HUD_H + 8], target: [64, 44],
          });
        }
      }

      this._updatePlants(dt);
      this._updateZombies(dt);
      this._updatePeas(dt);
      this._updateMowers(dt);
      this._updateFires(dt);
      this._updateSuns(dt);
      this._updateEffects(dt);
      this._cleanup();

      for (const z of this.zombies) {
        if (z.x < MOWER_TRIGGER_X) {
          const m = this.mowers[z.row];
          if (m.state === "idle") { m.state = "running"; m.t = 0; this.audio.play("mower", 0.8); }
          else if (z.x < HOUSE_X) { this.lose(); return; }
        }
      }
      if (this.waves.finished && this.liveZombies().length === 0) {
        this.winDelay += dt;
        if (this.winDelay >= 1.2) this.win();
      }
    }

    _plantLanes(p) {
      if (p.kind !== "threepeater") return [p.row];
      const out = [];
      for (const r of [p.row - 1, p.row, p.row + 1]) if (r >= 0 && r < ROWS) out.push(r);
      return out;
    }

    _shootFrom(p) {
      const snow = p.kind === "snowpea";
      for (const row of this._plantLanes(p)) {
        const targetY = A.laneCenter(row) - 16;
        const startY = p.kind === "threepeater" ? p.cy - 16 + (row - p.row) * 20 : targetY;
        this.peas.push({ origin: p.cx, x: p.cx + 30, y: startY, targetY, row, damage: p.spec.dmg, snow, t: 0, dead: false });
        for (let i = 0; i < 3; i++) {
          this.particles.push({
            x: p.cx + 32, y: startY, vx: rand(30, 90), vy: rand(-40, 40), life: 0.18, maxLife: 0.18,
            color: snow ? "rgb(196,240,255)" : "rgb(148,232,86)", size: 2.2, gravity: 0,
          });
        }
      }
      this.audio.play("shoot", 0.5);
    }

    _gardenTargets(p) {
      const water = WATER_PLANTS.includes(p.kind);
      const left = p.kind === "twin" ? 0 : p.cx - (p.kind === "quake" ? CELL_W : CELL_W / 2);
      const visible = this.zombies.filter(z => !z.dead && !z.jumping &&
        z.x >= left && z.x <= SCREEN_W - 8 && (water ? z.water : !z.submerged))
        .sort((a, b) => a.x - b.x);
      const lane = visible.filter(z => z.row === p.row);
      if (p.kind === "twin") {
        return lane.filter(z => z.x >= p.cx).slice(0, 1).concat(lane.filter(z => z.x < p.cx).slice(-1));
      }
      if (p.kind === "quake") {
        return visible.filter(z => Math.abs(z.row - p.row) <= 1 && z.x <= p.cx + CELL_W);
      }
      if (p.kind === "scout" || p.kind === "hive") {
        return visible.filter(z => Math.abs(z.row - p.row) <= 1)
          .sort((a, b) => p.kind === "scout" ? b.hp - a.hp : a.hp - b.hp).slice(0, 1);
      }
      if (p.kind === "comet") return lane.length > 1 ? [lane[lane.length - 1], lane[0]] : lane;
      if (p.kind === "coral") visible.sort((a, b) => Number(b.submerged) - Number(a.submerged));
      if (["fan", "tide", "coral"].includes(p.kind)) {
        const first = new Map();
        for (const z of visible) {
          if (Math.abs(z.row - p.row) <= 1 && !first.has(z.row)) first.set(z.row, z);
        }
        return [...first.values()];
      }
      if (p.kind === "pearl") return lane.concat(visible.filter(z => z.row !== p.row)).slice(0, 3);
      if (["briar", "moss", "anchor"].includes(p.kind)) return lane.filter(z => z.x <= p.cx + CELL_W);
      if (p.kind === "whirl" && visible.length) {
        const center = lane[0] || visible[0];
        return [center, ...visible.filter(z => z !== center && Math.abs(z.x - center.x) <= CELL_W)];
      }
      if (lane.length && (p.kind === "ember" || (p.kind === "drum" && p.attacks % 3 === 2))) {
        return visible.filter(z => Math.abs(z.row - p.row) <= 1 && Math.abs(z.x - lane[0].x) <= CELL_W);
      }
      if (p.kind === "prism" || p.kind === "blade") return lane;
      return lane.slice(0, p.kind === "frostbell" ? 2 : 1);
    }

    _healNeighbor(p) {
      const ally = this.plants.filter(a => !a.dead && a.hp < a.maxHp &&
        Math.abs(a.col - p.col) <= 1 && Math.abs(a.row - p.row) <= 1)
        .sort((a, b) => a.hp / a.maxHp - b.hp / b.maxHp)[0];
      if (!ally) return;
      const amount = Math.min(45, ally.maxHp - ally.hp);
      ally.hp += amount;
      this.addText("+" + Math.round(amount), ally.cx, ally.cy - 30, "#7eff8f", 19, 0.6, -45);
    }

    _gardenStrike(p, z, primary) {
      let damage = p.spec.damage;
      switch (p.kind) {
        case "hammer": if (z.armorHp && !z.armorBroken) damage *= 2; break;
        case "siphon": p.hp = Math.min(p.maxHp, p.hp + 20); break;
        case "gust": this._push(z); break;
        case "drum": if (p.attacks % 3 === 0) damage *= 2; break;
        case "ivy": z.rooted = Math.max(z.rooted, z.spec.smash ? 0.3 : 0.9); break;
        case "anchor": if (p.attacks % 3 === 0) z.rooted = Math.max(z.rooted, 1.5); break;
        case "velvet": if (z.slow > 0) damage += 64; break;
        case "comet": if (z !== primary) damage /= 2; break;
        case "lance":
          p.streak = p.focus === z ? Math.min(4, p.streak + 1) : 0;
          p.focus = z;
          damage += 15 * p.streak;
          break;
        case "hive": if (z.hp < z.maxHp / 2) damage *= 2; break;
        case "moss": if (p.hp < p.maxHp / 2) damage += 60; break;
        case "bubble": if (z.spec.diver) z.surfaced = Math.max(z.surfaced, 3); break;
        case "whirl": z.x += (primary.x - z.x) * 0.5; break;
        case "coral": if (z.submerged) damage *= 2; break;
      }
      const before = z.hp;
      this.damageZombie(z, damage, ["frostbell", "tide", "quake"].includes(p.kind));
      if (p.kind === "acid") z.marked = Math.max(z.marked, 3);
      return Math.round(before - z.hp);
    }

    _gardenAttack(p, dt) {
      p.timer -= dt;
      // Acquire live targets again on each shot and on the return pass.
      const followup = p.followups > 0;
      if (followup) {
        p.delay -= dt;
        if (p.delay > 0) return;
        p.followups--;
        p.delay = 0.16;
      } else if (p.timer > 0) return;
      const targets = this._gardenTargets(p);
      if (!targets.length) return;
      if (!followup) {
        p.attacks++;
        p.timer = p.spec.interval / (p.boost > 0 ? 3 : 1);
        if (p.kind === "flurry") { p.followups = 2; p.delay = 0.16; }
        if (p.kind === "blade") { p.followups = 1; p.delay = 0.45; }
        if (p.kind === "clover" && p.attacks % 4 === 0) this.spawnSunFromPlant(p);
        if (p.kind === "medic") this._healNeighbor(p);
      }
      const color = p.spec.color;
      let start = [p.cx, p.cy - 12];
      for (const z of targets) {
        const end = [z.x, z.y + (z.submerged ? 18 : -12)];
        let points = [start, end];
        if (followup && p.kind === "blade") points.reverse();
        if (["ember", "pearl", "hammer", "comet", "clover", "hive", "medic", "bubble"].includes(p.kind)) {
          points = Array.from({length: 13}, (_, i) => [
            start[0] + (end[0] - start[0]) * i / 12,
            start[1] + (end[1] - start[1]) * i / 12 - i * (12 - i)
          ]);
        }
        this.bolts.push({points, color, kind: p.kind, life: Math.min(0.2, p.spec.interval * 0.7)});
        if (p.kind === "pearl") start = end;
        const damage = this._gardenStrike(p, z, targets[0]);
        this.burst(end[0], end[1], 6, color, 86, 4);
        this.addText("-" + damage, end[0], end[1] - 22, color, 19, 0.55, -45);
      }
      this.audio.play("shoot", 0.4);
    }

    _waterAttack(p, dt) {
      p.timer -= dt;
      if (p.timer > 0) return;
      const reed = p.kind === "sparkreed";
      const reach = reed ? SCREEN_W - 8 : p.cx + CELL_W * 0.8;
      // Include the full tile: a biting enemy can already be left of center.
      let target = null;
      for (const z of this.zombies) {
        if (z.dead || z.row !== p.row || z.x < p.cx - CELL_W / 2 || z.x > reach) continue;
        if (!target || z.x < target.x) target = z;
      }
      if (!target) return;
      p.timer = p.spec.interval / (reed && p.boost > 0 ? 3 : 1);
      const color = reed ? "#78faff" : "#ffbcf1";
      const y = target.y + (target.submerged ? 20 : -12);
      if (reed) {
        const points = [];
        for (let i = 0; i <= 12; i++) {
          const t = i / 12;
          const jitter = i === 0 || i === 12 ? 0 : (i % 2 ? -6 : 6);
          points.push([p.cx + (target.x - p.cx) * t, (p.cy - 23) * (1 - t) + y * t + jitter]);
        }
        this.bolts.push({points, life: 0.22});
      }
      this.burst(target.x, y, 10, color, 95, 4);
      this.addText("-" + p.spec.damage, target.x, y - 24, color, 22, 0.65, -40);
      this.damageZombie(target, p.spec.damage);
      this.audio.play(reed ? "shoot" : "hit", 0.45);
    }

    _updatePlants(dt) {
      for (const bolt of this.bolts) bolt.life -= dt;
      if (this.bolts.length) this.bolts = this.bolts.filter(b => b.life > 0);
      for (const p of this.lilies.concat(this.plants)) {
        p.t += dt;
        if (p.flash > 0) p.flash = Math.max(0, p.flash - dt * 4);
        if (p.boost > 0) {
          p.boost = Math.max(0, p.boost - dt);
          p.sparkle -= dt;
          if (p.sparkle <= 0) {
            p.sparkle = 0.12;
            this.particles.push({
              x: p.cx + rand(-26, 26), y: p.cy + rand(10, 40), vx: rand(-10, 10), vy: rand(-70, -30),
              life: 0.5, maxLife: 0.5, color: "rgb(150,255,170)", size: 2.6, gravity: 0,
            });
          }
        }
        if (p.dead) continue;
        if (p.kind === "lilypad") continue;

        if (p.kind === "sunflower") {
          p.timer -= dt;
          if (p.timer <= 0) { p.timer = p.spec.sunInt; this.spawnSunFromPlant(p); }
        } else if (GARDEN.includes(p.kind)) {
          this._gardenAttack(p, dt);
        } else if (p.kind === "sparkreed" || p.kind === "shellroot") {
          this._waterAttack(p, dt);
        } else if (p.spec.fire) {
          if (p.pendingShots > 0) {
            p.pending -= dt;
            if (p.pending <= 0) { p.pendingShots--; this._shootFrom(p); p.pending = 0.14; }
          }
          p.timer -= dt;
          const lanes = this._plantLanes(p);
          const hasTarget = this.zombies.some((z) => !z.dead && !z.submerged && lanes.includes(z.row) && z.x >= p.cx - CELL_W / 2 && z.x <= SCREEN_W - 8);
          if (p.timer <= 0 && hasTarget) {
            this._shootFrom(p);
            const rate = p.boost > 0 ? 3.0 : 1.0;
            p.timer = p.spec.fire / rate;
            p.pendingShots = (p.spec.burst || 1) - 1;
            p.pending = 0.14 / rate;
          }
          if (p.timer < -1) p.timer = -1;
        } else if (p.kind === "cherrybomb") {
          p.fuse -= dt;
          if (p.fuse <= 0) { p.dead = true; this.explode(p.cx, p.cy, CHERRY_RADIUS, CHERRY_DAMAGE, false, p.row); }
        } else if (p.kind === "jalapeno") {
          p.fuse -= dt;
          if (p.fuse <= 0) { p.dead = true; this.fireLane(p.row, p.cx); }
        } else if (p.kind === "mine") {
          if (!p.armed) {
            p.arm = Math.min(1, p.arm + dt / MINE_ARM_TIME);
            if (p.arm >= 1) {
              p.armed = true;
              this.burst(p.cx, p.cy + 28, 10, "rgb(170,120,80)", 90, 3);
              this.audio.play("plant", 0.5);
            }
          }
          if (p.armed) {
            for (const z of this.zombies) {
              if (z.row === p.row && !z.dead && !z.jumping && z.x >= p.cx - 56 && z.x <= p.cx + 70) {
                this.explodeMine(p);
                break;
              }
            }
          }
        } else if (p.kind === "chomper") {
          if (p.chew > 0) { p.chew = Math.max(0, p.chew - dt * (p.boost > 0 ? 3 : 1)); continue; }
          let target = null;
          for (const z of this.zombies) {
            if (z.row === p.row && !z.dead && !z.jumping && !z.submerged && z.x >= p.cx - CELL_W / 2 && z.x <= p.cx + CHOMP_RANGE) {
              if (!target || z.x < target.x) target = z;
            }
          }
          if (target) {
            this.audio.play("chomp", 0.8);
            if (target.spec.smash) {
              this.damageZombie(target, CHOMP_VS_GIANT);
              p.chew = 2.5;
              this.burst(target.x - 10, target.y - 10, 8, "rgb(200,60,70)", 100, 3);
            } else {
              target.swallowed = true;
              this.burst(target.x, target.y - 10, 12, "rgb(200,150,240)", 120, 3);
              this.killZombie(target);
              p.chew = CHOMP_TIME;
            }
          }
        }
      }
    }

    _damagePlant(p, amount) {
      if (p.dead) return;
      if (p.kind === "cherrybomb" || p.kind === "jalapeno") return;
      if (p.kind === "mine" && p.armed) {
        this.explodeMine(p);
        return;
      }
      p.hp -= amount;
      if (p.flash < 0.15) p.flash = 1;
      if (p.hp <= 0) {
        p.hp = 0; p.dead = true;
        this.burst(p.cx, p.cy, 10, "rgb(108,188,62)", 90, 3);
      }
    }

    _updateZombies(dt) {
      for (const z of this.zombies) {
        z.t += dt;
        if (z.flash > 0) z.flash = Math.max(0, z.flash - dt * 4);
        if (z.slow > 0) z.slow = Math.max(0, z.slow - dt);
        if (z.dead) continue;
        z.marked = Math.max(0, z.marked - dt);
        z.surfaced = Math.max(0, z.surfaced - dt);
        if (z.rooted > 0) {
          z.rooted = Math.max(0, z.rooted - dt);
          continue;
        }
        const factor = z.slow > 0 ? SLOW_FACTOR : 1.0;

        if (z.rageStun > 0) {
          z.rageStun = Math.max(0, z.rageStun - dt);
          z.eating = false;
          continue;
        }
        if (z.jumping) {
          z.jumpT += dt * factor;
          const k = Math.min(1, z.jumpT / JUMP_TIME);
          z.x = z.jumpFrom - JUMP_DIST * k;
          z.jumpY = -Math.sin(Math.PI * k) * 52;
          if (k >= 1) { z.jumping = false; z.pole = false; z.jumpY = 0; }
          continue;
        }

        const col = colAt(z.x - 14);
        let target = (col >= 0 && col < COLS && this.grid[z.row][col] && !this.grid[z.row][col].dead)
          ? this.grid[z.row][col] : null;
        if (!target) {
          for (const pl of this.plants) {
            if (pl.row === z.row && !pl.dead && z.x >= pl.cx - 22 && z.x <= pl.cx + 62) { target = pl; break; }
          }
        }
        if (!target && col >= 0 && col < COLS && this.lilyGrid[z.row][col] && !this.lilyGrid[z.row][col].dead) {
          target = this.lilyGrid[z.row][col];
        }
        if (!target) {
          for (const lily of this.lilies) {
            if (lily.row === z.row && !lily.dead && z.x >= lily.cx - 22 && z.x <= lily.cx + 62) { target = lily; break; }
          }
        }
        if (target) {
          if (z.pole) {
            z.jumping = true; z.jumpT = 0; z.jumpFrom = z.x; z.eating = false;
            this.audio.play("jump", 0.5);
            continue;
          }
          z.eating = true;
          if (z.spec.smash) {
            z.smashTimer -= dt * factor;
            if (z.smashTimer <= 0) {
              z.smashTimer = z.spec.smashInt;
              this._damagePlant(target, z.spec.smash);
              this.shake = Math.max(this.shake, 0.22);
              this.audio.play("hit", 0.7);
              this.burst(target.cx, target.cy + 20, 10, "rgb(150,120,84)", 120, 3.2);
            }
          } else {
            this._damagePlant(target, ZOMBIE_ATTACK_DPS * factor * dt);
            z.eatSfx -= dt * factor;
            if (z.eatSfx <= 0) { z.eatSfx = 0.65; this.audio.play("eat", 0.35); }
          }
        } else {
          z.eating = false;
          let sp = z.speed;
          if (z.pole) sp = z.spec.runSpeed;
          else if (z.raged) sp *= z.spec.rageSpeed;
          z.x -= sp * factor * dt;
        }
      }
    }

    _updatePeas(dt) {
      for (const pea of this.peas) {
        pea.t += dt;
        // Include the full plant tile on the first frame, even behind the muzzle.
        const left = pea.origin == null ? pea.x - 34 : pea.origin - CELL_W / 2;
        pea.origin = null;
        pea.x += PEA_SPEED * dt;
        if (Math.abs(pea.targetY - pea.y) > 0.5) pea.y += (pea.targetY - pea.y) * Math.min(1, dt * 11);
        else pea.y = pea.targetY;
        let target = null;
        for (const z of this.zombies) {
          if (z.dead || z.row !== pea.row || z.jumping || z.submerged) continue;
          if (z.x <= SCREEN_W + 12 && left <= z.x && z.x <= pea.x + 28) {
            if (!target || z.x < target.x) target = z;
          }
        }
        if (target) {
          this.damageZombie(target, pea.damage, pea.snow);
          this.audio.play("hit", 0.35);
          this.burst(pea.x + 6, pea.y, 6, pea.snow ? "rgb(180,236,255)" : "rgb(136,222,74)", 76, 2.6);
          pea.dead = true;
        } else if (pea.x > SCREEN_W + 30) {
          pea.dead = true;
        }
      }
    }

    _updateMowers(dt) {
      for (const m of this.mowers) {
        m.t += dt;
        if (m.state !== "running") continue;
        const prevX = m.x;
        m.x += 820 * dt;
        for (const z of this.zombies) {
          if (z.row === m.row && !z.dead && z.x >= prevX - 72 && z.x <= m.x + 66) this.killZombie(z);
        }
        if (m.x > SCREEN_W + 80) m.state = "done";
      }
    }

    _updateFires(dt) {
      for (const f of this.fires) {
        f.age += dt;
        if (f.left > BOARD_X - 30) f.left = Math.max(BOARD_X - 30, f.left - 1700 * dt);
        if (f.right < SCREEN_W + 80) f.right = Math.min(SCREEN_W + 80, f.right + 1700 * dt);
        for (const z of this.zombies) {
          if (z.row === f.row && !z.dead && !f.hit.has(z) && z.x >= f.left && z.x <= f.right) {
            f.hit.add(z);
            z.slow = 0;
            this.damageZombie(z, FIRE_DAMAGE);
            this.burst(z.x, z.y - 10, 10, "rgb(255,170,60)", 140, 3.2);
          }
        }
        if (f.age > 1.3) f.dead = true;
      }
    }

    _updateSuns(dt) {
      for (const s of this.suns) {
        s.t += dt;
        if (s.state === "fall") {
          if (s.hop) {
            s.x = Math.max(BOARD_X + 20, Math.min(BOARD_RIGHT - 20, s.x + s.vx * dt));
            s.vy += 420 * dt;
            s.y += s.vy * dt;
            if (s.vy > 0 && s.y >= s.targetY) { s.y = s.targetY; s.state = "idle"; }
          } else {
            s.y += SUN_FALL_SPEED * dt;
            if (s.y >= s.targetY) { s.y = s.targetY; s.state = "idle"; }
          }
        } else if (s.state === "idle") {
          s.life -= dt;
          if (s.life <= 0) s.state = "gone";
        } else if (s.state === "collect") {
          s.flyT += dt / 0.32;
          const k = Math.min(1, s.flyT), ease = 1 - Math.pow(1 - k, 3);
          s.x = s.origin[0] + (s.target[0] - s.origin[0]) * ease;
          s.y = s.origin[1] + (s.target[1] - s.origin[1]) * ease;
          if (k >= 1) s.state = "gone";
        }
      }
    }

    _updateEffects(dt) {
      for (const pt of this.particles) {
        pt.x += pt.vx * dt; pt.y += pt.vy * dt; pt.vy += pt.gravity * dt; pt.vx *= 0.99; pt.life -= dt;
      }
      for (const tx of this.texts) { tx.y += tx.vy * dt; tx.vy *= 0.94; tx.life -= dt; }
      for (const c of this.corpses) { c.t += dt; c.life -= dt; }
    }

    _cleanup() {
      for (const p of this.plants) if (p.dead && this.grid[p.row][p.col] === p) this.grid[p.row][p.col] = null;
      for (const l of this.lilies) if (l.dead && this.lilyGrid[l.row][l.col] === l) this.lilyGrid[l.row][l.col] = null;
      this.plants = this.plants.filter((p) => !p.dead);
      this.lilies = this.lilies.filter((l) => !l.dead);
      this.zombies = this.zombies.filter((z) => !z.dead);
      this.peas = this.peas.filter((p) => !p.dead);
      this.suns = this.suns.filter((s) => s.state !== "gone");
      this.fires = this.fires.filter((f) => !f.dead);
      this.particles = this.particles.filter((p) => p.life > 0);
      this.texts = this.texts.filter((t) => t.life > 0);
      this.corpses = this.corpses.filter((c) => c.life > 0);
    }

    // ---------------- 渲染 ----------------
    draw() {
      const ctx = this.ctx;
      ctx.save();
      if (this.shake > 0) {
        ctx.translate(rand(-6, 6), rand(-6, 6));
      }
      if (this.state === "menu") {
        this._drawMenu(ctx);
      } else if (this.state === "choosing") {
        ctx.drawImage(this._currentBg(), 0, 0);
        this._drawPicker(ctx);
      } else {
        ctx.drawImage(this._currentBg(), 0, 0);
        this._drawWorld(ctx);
        this._drawHud(ctx);
        this._drawBottomBar(ctx);
        if (this.state === "paused") this._drawPause(ctx);
        else if (this.state === "won") this._drawEnd(ctx, true);
        else if (this.state === "lost") this._drawEnd(ctx, false);
      }
      ctx.restore();
    }

    _currentBg() {
      if (this.mode === "pool") {
        if (!this.poolBg) this.poolBg = A.makePoolBackground();
        return this.poolBg;
      }
      return this.bg;
    }

    _drawPlantEntity(ctx, p) {
      if (p.boost > 0) {
        ctx.strokeStyle = "rgb(150,255,170)";
        ctx.lineWidth = 2.5 + Math.sin(p.t * 9) * 1.2;
        ctx.beginPath(); ctx.ellipse(p.cx, p.cy + 43, 36, 11, 0, 0, Math.PI * 2); ctx.stroke();
      }
      const aux = p.kind === "mine" ? (p.armed ? 1 : p.arm) : (p.kind === "chomper" && p.chew > 0 ? 1 : 0);
      A.drawPlant(ctx, p.kind, p.cx, p.cy, p.t, p.hp / p.maxHp, p.flash, true, aux);
      if (p.hp < p.maxHp) {
        const ratio = p.hp / p.maxHp;
        A.fillRR(ctx, p.cx - 20, p.cy + 47, 40, 4, 2, "rgb(52,40,26)");
        A.fillRR(ctx, p.cx - 20, p.cy + 47, Math.max(1, 40 * ratio), 4, 2,
          ratio > 0.5 ? "rgb(96,196,72)" : (ratio > 0.25 ? "rgb(255,214,92)" : "rgb(206,66,54)"));
      } else if (p.hp > p.maxHp) {
        A.fillRR(ctx, p.cx - 20, p.cy + 47, 40, 4, 2, "rgb(112,246,206)");
      }
      if (p.kind === "mine" && !p.armed) {
        A.fillRR(ctx, p.cx - 20, p.cy + 52, 40, 4, 2, "rgb(54,34,18)");
        A.fillRR(ctx, p.cx - 20, p.cy + 52, Math.max(1, 40 * Math.min(1, p.arm)), 4, 2, "rgb(255,178,66)");
      } else if (p.kind === "chomper" && p.chew > 0) {
        A.fillRR(ctx, p.cx - 20, p.cy + 52, 40, 4, 2, "rgb(46,20,66)");
        A.fillRR(ctx, p.cx - 20, p.cy + 52, Math.max(1, 40 * (1 - Math.min(1, p.chew / CHOMP_TIME))), 4, 2, "rgb(198,126,250)");
      }
    }

    _drawWorld(ctx) {
      if (this.pool) A.drawPoolWater(ctx, this.time);
      for (const m of this.mowers) if (m.state !== "done") A.drawMower(ctx, m.x, m.y, m.state === "running", m.t, m.pool);

      for (let row = 0; row < ROWS; row++) {
        for (const p of this.lilies) {
          if (p.row !== row) continue;
          this._drawPlantEntity(ctx, p);
        }
        for (const p of this.plants) {
          if (p.row !== row) continue;
          this._drawPlantEntity(ctx, p);
        }
        for (const c of this.corpses) {
          if (c.row !== row) continue;
          const k = Math.min(1, c.t / 0.45);
          const ang = (Math.PI * 0.48) * (1 - (1 - k) * (1 - k));
          ctx.save();
          ctx.globalAlpha = Math.max(0, Math.min(1, c.life / 0.4));
          ctx.translate(c.x, c.y);
          ctx.rotate(ang);
          A.drawZombie(ctx, 0, -40, c.kind, 0.3, false, false, 0, 1, c.raged, false, 0, 0, false);
          ctx.restore();
        }
        for (const z of this.zombies) {
          if (z.row !== row) continue;
          const sp = z.spec.smash ? 1 - Math.max(0, z.smashTimer) / z.spec.smashInt : 0;
          const ducky = z.water && !z.spec.diver;
          A.drawZombie(ctx, z.x, z.y, this._visualKind(z), z.t, z.eating, z.slow > 0, z.flash,
            Math.max(0, z.hp / z.maxHp), z.raged, z.pole, z.jumpY, sp, true, ducky, z.submerged);
          if (z.marked || z.rooted) {
            ctx.lineWidth = 3;
            if (z.marked) {
              ctx.beginPath(); ctx.arc(z.x, z.y - 51, 7, 0, Math.PI * 2);
              ctx.strokeStyle = "#c9ff44"; ctx.stroke();
            }
            if (z.rooted) {
              ctx.beginPath(); ctx.ellipse(z.x, z.y + 32, 24, 7, 0, 0, Math.PI * 2);
              ctx.strokeStyle = "#96e84d"; ctx.stroke();
            }
          }
        }
      }

      for (const bolt of this.bolts) {
        if (!bolt.color) A.drawPolyline(ctx, bolt.points, "#0874ba", 8);
        if (bolt.kind !== "briar") {
          A.drawPolyline(ctx, bolt.points, bolt.color || "#8cffff", 5);
          A.drawPolyline(ctx, bolt.points, "white", 2);
        }
        if (bolt.kind === "blade") {
          const [[x0, y0], [x1, y1]] = bolt.points;
          const progress = 1 - bolt.life / 0.2;
          const x = x0 + (x1 - x0) * progress, y = y0 + (y1 - y0) * progress;
          const dx = 13 * Math.cos(12 * progress), dy = 13 * Math.sin(12 * progress);
          A.drawPolyline(ctx, [[x + dx,y + dy],[x,y],[x - dy,y + dx]], bolt.color, 6);
          ctx.beginPath(); ctx.arc(x, y, 3, 0, Math.PI * 2);
          ctx.fillStyle = "white"; ctx.fill();
        } else if (["briar", "ember", "tide", "hammer", "drum", "quake", "whirl", "anchor", "gust", "moss"].includes(bolt.kind)) {
          const end = bolt.points[bolt.points.length - 1];
          ctx.beginPath();
          ctx.arc(end[0], end[1], 40 - 140 * bolt.life, 0, Math.PI * 2);
          ctx.strokeStyle = bolt.color;
          ctx.lineWidth = 3;
          ctx.stroke();
        } else if (["pearl", "bubble", "comet", "clover", "hive", "medic"].includes(bolt.kind)) {
          ctx.beginPath();
          ctx.arc(...bolt.points[6], 7, 0, Math.PI * 2);
          ctx.fillStyle = "white";
          ctx.fill();
          ctx.strokeStyle = bolt.color;
          ctx.lineWidth = 3;
          ctx.stroke();
        }
      }
      // 火爆辣椒全行烈焰
      for (const f of this.fires) {
        const baseY = A.laneCenter(f.row) + 38;
        let x = Math.max(BOARD_X - 10, f.left), i = 0;
        const endX = Math.min(f.right, SCREEN_W + 20);
        while (x < endX) {
          const local = f.age - Math.abs(x - f.origin) / 1700;
          if (local >= 0) {
            const fade = Math.max(0, 1 - local / 0.95);
            const h = (34 + 22 * (0.5 + 0.5 * Math.sin(f.age * 24 + i * 1.7))) * fade;
            if (h > 3) {
              const w = 15 * (0.4 + 0.6 * fade), sw = Math.sin(f.age * 18 + i) * 4;
              A.drawPoly(ctx, [[x - w, baseY], [x - w * 0.5 + sw * 0.3, baseY - h * 0.55], [x + sw, baseY - h], [x + w * 0.5, baseY - h * 0.5], [x + w, baseY]], "rgb(255,120,36)");
              A.drawPoly(ctx, [[x - w * 0.55, baseY], [x + sw * 0.7, baseY - h * 0.68], [x + w * 0.55, baseY]], "rgb(255,214,92)");
            }
          }
          x += 24; i++;
        }
      }

      for (const pea of this.peas) A.drawPea(ctx, pea.x, pea.y, pea.t, pea.snow);
      for (const s of this.suns) {
        if (s.state === "gone") continue;
        if (s.state === "idle" && s.life < 2 && Math.floor(s.life * 6) % 2 === 0) continue;
        const sc = s.state === "collect" ? Math.max(0.25, 1 - s.flyT * 0.55) : 1;
        if (s.kind === "food") A.drawFoodIcon(ctx, s.x, s.y + (s.state === "idle" ? Math.sin(s.t * 3) * 2 : 0), s.radius * sc, s.t);
        else A.drawSun(ctx, s.x, s.y, s.t, s.radius, sc);
      }

      this._drawPlacement(ctx);
      for (const pt of this.particles) {
        const k = Math.max(0, pt.life / pt.maxLife);
        ctx.beginPath();
        ctx.arc(pt.x, pt.y, Math.max(1, pt.size * (0.4 + 0.6 * k)), 0, Math.PI * 2);
        ctx.fillStyle = pt.color;
        ctx.fill();
      }
      for (const tx of this.texts) {
        ctx.save();
        ctx.globalAlpha = Math.max(0, Math.min(1, (tx.life / tx.maxLife) * 1.4));
        drawText(ctx, tx.text, tx.x, tx.y, tx.size, tx.color, "center", true, 3, "rgba(24,18,12,0.85)");
        ctx.restore();
      }
      if (this.announceTimer > 0 && this.announceText) {
        const fi = Math.min(1, (this.announceMax - this.announceTimer) / 0.22);
        const fo = Math.min(1, this.announceTimer / 0.55);
        ctx.save();
        ctx.globalAlpha = Math.min(fi, fo);
        const cy = BOARD_Y + BOARD_H * 0.5 - 20;
        A.fillRR(ctx, BOARD_X + 120, cy - 36, BOARD_W - 240, 72, 14, "rgba(18,28,12,0.58)");
        drawText(ctx, this.announceText, BOARD_X + BOARD_W * 0.5, cy, 40, this.announceColor, "center", true, 6, "rgb(36,14,10)");
        ctx.restore();
      }
    }

    _drawPlacement(ctx) {
      if (this.state !== "playing" || !this.selected || !inBoard(this.mouse.x, this.mouse.y)) return;
      const col = colAt(this.mouse.x), row = rowAt(this.mouse.y);
      const x = BOARD_X + col * CELL_W, y = BOARD_Y + row * CELL_H;
      if (this.selected === "shovel" || this.selected === "food") {
        const target = this.grid[row][col] || (this.isWater(row) ? this.lilyGrid[row][col] : null);
        if (target) {
          const sh = this.selected === "shovel";
          A.fillRR(ctx, x + 3, y + 3, CELL_W - 6, CELL_H - 6, 8, sh ? "rgba(255,120,90,0.22)" : "rgba(120,255,150,0.22)",
            sh ? "rgb(255,154,120)" : "rgb(140,255,170)", 3);
        }
        return;
      }
      const valid = this.canPlace(col, row);
      if (valid) {
        ctx.fillStyle = "rgba(220,255,180,0.08)";
        ctx.fillRect(BOARD_X, y, BOARD_W, CELL_H);
        ctx.fillRect(x, BOARD_Y, CELL_W, BOARD_H);
      }
      ctx.fillStyle = valid ? "rgba(240,255,210,0.2)" : "rgba(230,84,72,0.22)";
      ctx.fillRect(x, y, CELL_W, CELL_H);
      ctx.save();
      ctx.globalAlpha = valid ? 0.62 : 0.34;
      A.drawPlant(ctx, this.selected, x + CELL_W * 0.5, y + CELL_H * 0.5, 0, 1, 0, false, 1);
      ctx.restore();
    }

    _drawHud(ctx) {
      drawWoodFrame(ctx, TRAY_RECT.x, TRAY_RECT.y, TRAY_RECT.w, TRAY_RECT.h, 12, true);
      drawWell(ctx, SUN_PANEL.x, SUN_PANEL.y, SUN_PANEL.w, SUN_PANEL.h, 9, "rgb(52,32,18)");
      if (this.mode === "conveyor") {
        drawBeltLogo(ctx, SUN_PANEL.x + SUN_PANEL.w * 0.5, SUN_PANEL.y + 34, this.time);
        A.fillRR(ctx, SUN_PANEL.x + 5, SUN_PANEL.y + SUN_PANEL.h - 29, SUN_PANEL.w - 10, 23, 7, "rgb(238,226,192)", "rgb(72,46,24)", 2);
        drawText(ctx, "传送带", SUN_PANEL.x + SUN_PANEL.w * 0.5, SUN_PANEL.y + SUN_PANEL.h - 17, 13, "rgb(54,34,14)", "center", true);
      } else {
        const pulse = 1 + 0.18 * Math.max(0, this.sunPulse);
        A.drawSun(ctx, SUN_PANEL.x + SUN_PANEL.w * 0.5, SUN_PANEL.y + 32, this.time, 18, pulse);
        A.fillRR(ctx, SUN_PANEL.x + 5, SUN_PANEL.y + SUN_PANEL.h - 30, SUN_PANEL.w - 10, 25, 8, "rgb(248,238,204)", "rgb(78,50,24)", 2);
        drawText(ctx, String(this.sun), SUN_PANEL.x + SUN_PANEL.w * 0.5, SUN_PANEL.y + SUN_PANEL.h - 17, 19, "rgb(54,34,14)", "center", true);
      }

      const wellX = SEED_X0 - 4, wellW = 10 * SEED_W + 9 * SEED_GAP + 8;
      const cards = this.cards();
      const layoutCount = this.mode === "conveyor" ? 10 : cards.length;
      if (this.mode === "conveyor") {
        A.fillRR(ctx, wellX, SEED_Y - 3, wellW, SEED_H + 6, 10, "rgb(36,38,44)", "rgb(22,24,28)", 3);
        const off = (this.time * 42) % 20;
        for (let x = wellX + 8 - off; x < wellX + wellW - 6; x += 20) {
          if (x >= wellX + 4) A.drawLine(ctx, x, SEED_Y + 1, x - 4, SEED_Y + SEED_H - 1, "rgb(62,66,74)", 3);
        }
      } else {
        drawWell(ctx, wellX, SEED_Y - 3, wellW, SEED_H + 6, 8, "rgb(44,26,14)");
        for (let i = 0; i < layoutCount; i++) {
          const sr = seedRect(i, layoutCount);
          A.fillRR(ctx, sr.x, sr.y, sr.w, sr.h, 6, "rgb(34,20,10)");
        }
      }

      for (let i = 0; i < cards.length; i++) {
        const key = cards[i], spec = PLANTS[key], r = seedRect(i, layoutCount);
        const free = this.mode === "conveyor";
        const cd = free ? 0 : this.cooldowns[key];
        const ratio = (!free && spec.cd > 0) ? cd / spec.cd : 0;
        const affordable = free || this.sun >= spec.cost;
        const selected = free ? (this.selected === key && this.selectedSlot === i) : (this.selected === key);
        const hovered = inRect(this.mouse.x, this.mouse.y, r);
        const ry = r.y + (selected ? -4 : (hovered && affordable ? -1 : 0));

        A.fillRR(ctx, r.x, ry + 2, r.w, r.h, 7, "rgb(24,18,10)");
        A.fillRR(ctx, r.x, ry, r.w, r.h, 7, affordable ? "rgb(154,182,118)" : "rgb(112,122,98)");
        ctx.drawImage(this.cardBg, r.x + 4, ry + 4, r.w - 8, r.h - 27);
        A.fillRR(ctx, r.x + 4, ry + 4, r.w - 8, r.h - 27, 4, null, "rgb(68,92,48)", 1);
        const ic = A.getPlantIcon(key);
        const iw = Math.min(64, r.w - 8);
        ctx.drawImage(ic, r.x + r.w * 0.5 - iw / 2, ry + 4 + (r.h - 27 - iw) / 2, iw, iw);
        drawText(ctx, "1234567890-=B"[i], r.x + 8, ry + 13, 11, "rgb(48,72,38)", "left", true);

        const py = ry + r.h - 22;
        A.fillRR(ctx, r.x + 4, py, r.w - 8, 18, 4, affordable ? "rgb(248,240,210)" : "rgb(186,178,156)", "rgb(96,76,46)", 1);
        if (free) {
          drawText(ctx, spec.name.slice(0, 4), r.x + r.w * 0.5, py + 9.5, 12, "rgb(48,34,16)", "center", true);
        } else {
          const compact = r.w < SEED_W;
          drawText(ctx, String(spec.cost), r.x + (compact ? 5 : 11), py + 9.5, compact ? 12 : 14,
            affordable ? "rgb(42,28,12)" : "rgb(138,36,28)", "left", true);
          A.drawSun(ctx, r.x + r.w - (compact ? 11 : 15), py + 9, 0.2, compact ? 5.2 : 5.8);
        }

        if (!affordable && ratio <= 0) {
          A.fillRR(ctx, r.x, ry, r.w, r.h, 7, "rgba(14,16,12,0.38)");
        }
        if (ratio > 0) {
          A.fillRR(ctx, r.x, ry, r.w, r.h, 7, "rgba(12,14,12,0.34)");
          const ch = Math.max(1, r.h * Math.min(1, ratio));
          ctx.fillStyle = "rgba(8,10,8,0.58)";
          ctx.fillRect(r.x + 1, ry + 1, r.w - 2, ch);
          A.drawLine(ctx, r.x + 2, ry + ch, r.x + r.w - 2, ry + ch, "rgb(214,236,172)", 1.2);
          drawText(ctx, String(Math.ceil(cd)), r.x + r.w * 0.5, ry + 34, 19, "#fff", "center", true, 3, "rgb(20,24,18)");
        }
        A.fillRR(ctx, r.x, ry, r.w, r.h, 7, null,
          selected ? "rgb(255,214,92)" : (hovered && affordable ? "rgb(255,246,192)" : "rgb(58,46,28)"),
          selected ? 3 : 2);
      }

      // 能量豆木槽
      const fSel = this.selected === "food", fHov = inRect(this.mouse.x, this.mouse.y, FOOD_PANEL);
      const fy = FOOD_PANEL.y + (fSel ? -3 : 0);
      drawWoodFrame(ctx, FOOD_PANEL.x, fy, FOOD_PANEL.w, FOOD_PANEL.h, 11, false);
      drawWell(ctx, FOOD_PANEL.x + 8, fy + 8, FOOD_PANEL.w - 16, 56, 8, "rgb(24,48,26)");
      if (fSel || fHov) A.fillRR(ctx, FOOD_PANEL.x, fy, FOOD_PANEL.w, FOOD_PANEL.h, 11, null, fSel ? "rgb(255,214,92)" : "rgb(178,246,162)", 3);
      A.drawFoodIcon(ctx, FOOD_PANEL.x + FOOD_PANEL.w * 0.5, fy + 36, 15, this.time);
      for (let i = 0; i < FOOD_MAX; i++) {
        const px = FOOD_PANEL.x + FOOD_PANEL.w * 0.5 + (i - 1) * 17, py = fy + FOOD_PANEL.h - 26;
        ctx.beginPath(); ctx.arc(px, py, 6, 0, Math.PI * 2); ctx.fillStyle = "rgb(32,22,12)"; ctx.fill();
        ctx.beginPath(); ctx.arc(px, py, 4.4, 0, Math.PI * 2); ctx.fillStyle = i < this.food ? "rgb(74,226,98)" : "rgb(58,44,30)"; ctx.fill();
      }
      drawText(ctx, "能量豆", FOOD_PANEL.x + FOOD_PANEL.w * 0.5, fy + FOOD_PANEL.h - 10, 12, "rgb(238,220,184)", "center", true);

      // 铁铲木槽
      const sSel = this.selected === "shovel", sHov = inRect(this.mouse.x, this.mouse.y, SHOVEL_RECT);
      const sy = SHOVEL_RECT.y + (sSel ? -3 : 0);
      drawWoodFrame(ctx, SHOVEL_RECT.x, sy, SHOVEL_RECT.w, SHOVEL_RECT.h, 11, false);
      drawWell(ctx, SHOVEL_RECT.x + 8, sy + 8, SHOVEL_RECT.w - 16, 66, 20, "rgb(48,30,16)");
      if (sSel || sHov) A.fillRR(ctx, SHOVEL_RECT.x, sy, SHOVEL_RECT.w, SHOVEL_RECT.h, 11, null, sSel ? "rgb(255,214,92)" : "rgb(255,238,186)", 3);
      if (!sSel) A.drawShovelIcon(ctx, SHOVEL_RECT.x + SHOVEL_RECT.w * 0.5, sy + 42, 0.96);
      drawText(ctx, "铁铲", SHOVEL_RECT.x + SHOVEL_RECT.w * 0.5, sy + SHOVEL_RECT.h - 12, 13, "rgb(238,220,184)", "center", true);

      // 菜单按钮 & 得分牌
      drawButton(ctx, TOP_MENU_BTN, "菜单", inRect(this.mouse.x, this.mouse.y, TOP_MENU_BTN), 17, "stone");
      drawWoodFrame(ctx, SCORE_PANEL.x, SCORE_PANEL.y, SCORE_PANEL.w, SCORE_PANEL.h, 10, false);
      drawWell(ctx, SCORE_PANEL.x + 6, SCORE_PANEL.y + 6, SCORE_PANEL.w - 12, SCORE_PANEL.h - 12, 6, "rgb(44,26,14)");
      drawText(ctx, "得分", SCORE_PANEL.x + SCORE_PANEL.w * 0.5, SCORE_PANEL.y + 17, 11, "rgb(206,182,142)", "center", true);
      drawText(ctx, String(this.score), SCORE_PANEL.x + SCORE_PANEL.w * 0.5, SCORE_PANEL.y + 36, 17, "rgb(255,214,92)", "center", true);
    }

    _drawBottomBar(ctx) {
      const y = SCREEN_H - 25;
      let key = this.selected;
      if (!key) {
        const cards = this.cards();
        for (let i = 0; i < cards.length; i++) if (inRect(this.mouse.x, this.mouse.y, seedRect(i, cards.length))) key = cards[i];
        if (inRect(this.mouse.x, this.mouse.y, SHOVEL_RECT)) key = "shovel";
        if (inRect(this.mouse.x, this.mouse.y, FOOD_PANEL)) key = "food";
      }
      let txt = "点击收集阳光 · 选卡种植物 · 右键取消   |   点击右上角「菜单」可暂停或静音";
      if (key && PLANTS[key]) {
        const sp = PLANTS[key];
        txt = `${sp.name}${this.mode === "conveyor" ? "" : ` · ${sp.cost} 阳光`}  —  ${sp.desc}`;
      } else if (key === "shovel") txt = "铁铲  —  铲除一株已种下的植物";
      else if (key === "food") txt = "能量豆  —  喂给任意植物，激发潜能大招";
      drawText(ctx, txt, 22, y, 15, "rgb(222,236,208)", "left", false, 0, null);

      // 右下角原版自右向左推进旗帜进度条
      const pr = PROGRESS_RECT, w = this.waves;
      const wLabel = w.index < 0
        ? `准备阶段 · ${Math.max(1, Math.ceil(w.timer))}s`
        : (w.endless ? `无尽 · 第 ${w.waveNumber} 波` : `第 ${w.waveNumber} / ${w.waveCount} 波`);
      drawText(ctx, wLabel, pr.x - 14, pr.y + pr.h * 0.5, 16, "rgb(238,232,198)", "right", true);

      A.fillRR(ctx, pr.x, pr.y + 2, pr.w, pr.h, 11, "rgb(22,32,16)");
      A.fillRR(ctx, pr.x, pr.y, pr.w, pr.h, 11, "rgb(88,104,68)", "rgb(42,54,30)", 2);
      const ix = pr.x + 4, iy = pr.y + 4, iw = pr.w - 8, ih = pr.h - 8;
      A.fillRR(ctx, ix, iy, iw, ih, 7, "rgb(32,42,24)");
      const fw = Math.round(iw * w.progress);
      if (fw > 0) {
        A.fillRR(ctx, ix + iw - fw, iy, fw, ih, 7, "rgb(124,204,58)");
        A.fillRR(ctx, ix + iw - fw, iy + 1, fw, 4, 2, "rgb(186,242,118)");
      }
      for (const mark of w.flagMarks) {
        if (mark >= 0.999) continue;
        const fx = ix + iw - iw * mark;
        const lift = w.progress >= mark ? 5 : 0;
        A.drawLine(ctx, fx, iy + ih + 2, fx, iy - 10 - lift, "rgb(214,196,152)", 2);
        A.drawPoly(ctx, [[fx, iy - 10 - lift], [fx - 11, iy - 6 - lift], [fx, iy - 2 - lift]], "rgb(224,56,46)", "rgb(112,22,18)", 1);
      }
      const hx = pr.x + 2, hy = pr.y + pr.h * 0.5;
      A.fillRR(ctx, hx - 7, hy - 3, 13, 10, 1, "rgb(232,216,184)");
      A.drawPoly(ctx, [[hx - 9, hy - 2], [hx, hy - 10], [hx + 8, hy - 2]], "rgb(192,68,46)", "rgb(78,28,18)", 1);
      A.drawZombieHead(ctx, Math.max(ix + 8, ix + iw - fw), iy + ih * 0.5, 9.5);

      // 手持跟随图标
      if (this.state === "playing" && this.selected && (this.mouse.y >= HUD_H || this.dragging)) {
        if (this.selected === "shovel") A.drawShovelIcon(ctx, this.mouse.x + 10, this.mouse.y - 10, 1.05);
        else if (this.selected === "food") A.drawFoodIcon(ctx, this.mouse.x, this.mouse.y, 17, this.time);
        else if (PLANTS[this.selected]) {
          ctx.save(); ctx.globalAlpha = 0.82;
          A.drawPlant(ctx, this.selected, this.mouse.x, this.mouse.y - 6, 0, 1, 0, false, 1);
          ctx.restore();
        }
      }
    }

    _drawGuide(ctx) {
      const key = this.inspectKey, spec = PLANTS[key];
      A.fillRR(ctx,834,174,326,415,14,"#162827","#5e9178",2);
      ctx.drawImage(A.getPlantIcon(key),842,180,82,82);
      drawText(ctx,spec.name,931,205,25,"#ffda62","left",true);
      drawText(ctx,spec.cost + " 阳光   " + spec.cd + "秒冷却",931,238,17,"#e7e8c3","left");
      const terrain = WATER_PLANTS.includes(key) ? "水面直种" : "草地或睡莲";
      drawText(ctx,terrain + "    ·    " + spec.hp + " 生命",997,267,17,"#b1d5e4");
      GUIDE[key].forEach((text, i) => {
        const y = 298 + i * 75;
        drawText(ctx,["技能","怎么用","能量豆"][i],851,y,17,"#98e594","left",true);
        text.split("\n").forEach((line, j) => drawText(ctx,line,851,y+24+j*24,19,"white","left"));
      });
    }

    _drawPicker(ctx) {
      drawStoneDialog(ctx, {x:12,y:30,w:1176,h:710});
      const adv = this.mode === "adventure";
      const title = adv ? "冒险模式   " + this.stage + " / " + STAGE_WAVES.length +
        "    " + this.waves.waveCount + " 波    准备 " + this.waves.timer + " 秒" :
        (this.pool ? "泳池关卡" : "无尽生存");
      drawText(ctx,title + "    已选 " + this.deck.length + " / " + this.capacity,600,36,23,"#ffda62","center",true);
      for (let i = 0; i < this.capacity; i++) {
        const r = slotRect(i, this.capacity);
        A.fillRR(ctx,r.x,r.y,r.w,r.h,10,"#172221","#749163",2);
        if (this.deck[i]) ctx.drawImage(A.getPlantIcon(this.deck[i]),r.x+8,r.y+1,72,72);
        else drawText(ctx,String(i+1),r.x+44,r.y+39,23,"#87a090");
      }
      const unlocked = this.unlocked;
      this.catalog.forEach((key,i) => {
        const spec = PLANTS[key], r = pickRect(i), x = r.x + r.w / 2, y = r.y;
        const locked = !unlocked.includes(key), slot = this.deck.indexOf(key);
        const bg = locked ? "#464f5e" : slot >= 0 ? "#b8e686" : WATER_PLANTS.includes(key) ? "#a4e2ef" : "#f9e7bd";
        const ink = locked ? "#dae0eb" : "#2b2e1c";
        A.fillRR(ctx,r.x,y,r.w,r.h,10,bg,slot >= 0 ? "#51ab4e" : "#615746",2);
        if (key === this.inspectKey) A.fillRR(ctx,r.x,y,r.w,r.h,10,null,"#ffda62",4);
        ctx.save();
        if (locked) ctx.globalAlpha = 0.48;
        ctx.drawImage(A.getPlantIcon(key),x-24,y,48,48);
        ctx.restore();
        if (i < SEED_KEYS.length) drawText(ctx,"1234567890-=B"[i],r.x+11,y+13,12,ink,"center",true);
        drawText(ctx,spec.name,x,y+52,17,ink,"center",true);
        drawText(ctx,locked ? "过第" + unlockStage(key) + "关" : spec.cost + " 阳光",x,y+71,15,ink);
        if (slot >= 0) {
          A.fillRR(ctx,r.x+60,y+1,20,20,10,"#266833");
          drawText(ctx,String(slot+1),r.x+70,y+11,13,"white","center",true);
        }
      });
      if (this.pool) {
        drawText(ctx,"下排水生植物",735,465,16,"#98e1f5","center",true);
        drawText(ctx,"▼",735,487,16,"#98e1f5");
      } else {
        A.fillRR(ctx,41,513,777,83,10,"#1f262e");
        drawText(ctx,adv ? "本关敌人" : "可能来袭",130,554,18,"#d9dcbe","center",true);
        ctx.save();
        ctx.translate(218,513);
        ctx.scale(0.5,0.5);
        this.enemies.forEach((kind,i) => {
          const x = 550 + (2 * i - this.enemies.length + 1) * 68;
          A.drawZombie(ctx,x,kind === "giant" ? 110 : 99,kind,this.time,false,false,0,1,false,false);
        });
        ctx.restore();
      }
      this._drawGuide(ctx);
      let hint = "点卡片查看技能，点右侧加入阵容，点上方卡槽移除";
      if (adv && this.stage > this.cleared && REWARDS[this.stage - 1]) {
        hint += "    首胜解锁  " + stageRewards(this.stage);
      }
      drawText(ctx,this.pickHint || hint,600,617,18,this.pickHint ? "#ffda62" : "white");
      for (const [action,r] of Object.entries(pickButtons(this))) {
        const size = action === "go" || action === "toggle" ? 23 : 18;
        drawButton(ctx,r,r.label,inRect(this.mouse.x,this.mouse.y,r),size,r.primary ? "green" : "stone");
      }
    }

    _drawMenu(ctx) {
      ctx.drawImage(this.menuBg, 0, 0);
      const t = this.menuTime;
      drawText(ctx, "植物大战僵尸", 600, 104, 64, "rgb(255,220,72)", "center", true, 8, "rgb(62,34,12)");
      A.fillRR(ctx, 410, 154, 380, 34, 10, "rgb(46,98,34)", "rgb(146,212,92)", 2);
      drawText(ctx, "前院与泳池防线 · 2.5D 触屏版", 600, 171, 17, "rgb(242,252,224)", "center", true);
      drawText(ctx, "守卫前院与泳池，绝不能让僵尸闯进家门！", 600, 258, 21, "rgb(250,248,228)", "center", true, 4, "rgb(26,48,22)");

      for (const [mode, rect] of Object.entries(MODE_BUTTONS)) {
        drawTombstone(ctx, rect, mode, inRect(this.mouse.x, this.mouse.y, rect), t, this.save);
      }
      A.drawPlant(ctx, "sunflower", 72, 512, t * 0.95);
      A.drawPlant(ctx, "peashooter", 118, 622, t * 1.1);
      A.drawPlant(ctx, "wallnut", 232, 648, t * 0.8);
      A.drawPlant(ctx, "chomper", 346, 656, t * 1.05);
      A.drawSun(ctx, 152, 466 + Math.sin(t * 2.2) * 5, t, 19);

      A.drawZombie(ctx, 1118, 496, "flag", t * 0.9);
      A.drawZombie(ctx, 1068, 632, "cone", t * 1.05);
      A.drawZombie(ctx, 948, 650, "paper", t * 0.85);

      A.fillRR(ctx, 270, 694, 660, 52, 10, "rgba(16,34,14,0.68)", "rgb(96,146,68)", 2);
      drawText(ctx, "点击阳光收集 · 选卡或拖拽种植物 · 点击能量豆释放大招", 600, 711, 14, "rgb(226,242,212)", "center");
      drawText(ctx, "手机横握自动满屏畅玩 · 电脑支持 1~0 与 - 选卡 / F 能量豆 / 空格 暂停", 600, 732, 13, "rgb(186,214,172)", "center");
    }

    _drawPause(ctx) {
      const box = { x: 360, y: 176, w: 480, h: 404 };
      const { header, well } = drawStoneDialog(ctx, box);
      drawText(ctx, "游戏暂停", header.x + header.w * 0.5, header.y + header.h * 0.5, 24, "rgb(255,214,92)", "center", true, 3, "rgb(36,20,8)");
      drawText(ctx, "点击按钮继续或调整声音", well.x + well.w * 0.5, well.y + 42, 18, "rgb(226,236,244)", "center");
      drawButton(ctx, PAUSE_RESUME_BTN, "继续游戏", inRect(this.mouse.x, this.mouse.y, PAUSE_RESUME_BTN), 21, "green");
      drawButton(ctx, PAUSE_MUTE_BTN, this.audio.muted ? "音效：已静音（点此开启）" : "音效：已开启（点此静音）",
        inRect(this.mouse.x, this.mouse.y, PAUSE_MUTE_BTN), 19, "stone");
      drawButton(ctx, PAUSE_RESTART_BTN, "再玩一次", inRect(this.mouse.x, this.mouse.y, PAUSE_RESTART_BTN), 21, "stone");
      drawButton(ctx, PAUSE_MENU_BTN, "返回主菜单", inRect(this.mouse.x, this.mouse.y, PAUSE_MENU_BTN), 21, "stone");
    }

    _drawEnd(ctx, victory) {
      const box = { x: 306, y: 184, w: 588, h: 396 };
      const { header, well } = drawStoneDialog(ctx, box);
      drawText(ctx, victory ? "胜利凯旋" : "防线失守", header.x + header.w * 0.5, header.y + header.h * 0.5, 22,
        victory ? "rgb(255,214,92)" : "rgb(255,138,122)", "center", true, 3, "rgb(36,20,8)");
      if (this.reward) ctx.drawImage(A.getPlantIcon(this.reward), 562, well.y + 14, 76, 76);
      else if (victory) A.drawSun(ctx, well.x + well.w * 0.5, well.y + 52, this.time, 22);
      else A.drawZombieHead(ctx, well.x + well.w * 0.5, well.y + 52, 22);

      drawText(ctx, victory ? "关卡胜利！" : "僵尸吃掉了你的脑子！", well.x + well.w * 0.5, well.y + 112, 36,
        victory ? "rgb(255,214,92)" : "rgb(255,122,104)", "center", true, 5, "rgb(24,16,14)");
      let sub = this.waves.endless ? `你在尸潮中坚守了 ${Math.max(0, this.waves.index)} 波`
        : (victory ? "你成功守住了庭院，僵尸大军溃不成军！" : "防线失守了，重整旗鼓再来一局吧。");
      const next = victory && this.mode === "adventure" && this.stage < STAGE_WAVES.length;
      if (this.reward) sub = "新植物已解锁  " + stageRewards(this.stage);
      else if (victory && this.mode === "adventure" && !next) sub = "冒险通关，全部庭院植物已解锁！";
      drawText(ctx, sub, well.x + well.w * 0.5, well.y + 158, 18, "rgb(226,234,240)", "center");

      const sx = well.x + 56, sy = well.y + 186, sw = well.w - 112;
      A.fillRR(ctx, sx, sy, sw, 74, 10, "rgb(30,36,44)", "rgb(78,88,104)", 2);
      drawText(ctx, `得分 ${this.score}`, sx + sw * 0.5, sy + 26, 23, "rgb(198,242,164)", "center", true);
      if (this.waves.endless) {
        drawText(ctx, this.newRecord ? "刷新最高纪录！" : `最高纪录：第 ${this.save.endlessWave || 0} 波 · ${this.save.endlessScore || 0} 分`,
          sx + sw * 0.5, sy + 54, this.newRecord ? 18 : 15, this.newRecord ? "rgb(255,214,92)" : "rgb(176,192,204)", "center", true);
      } else {
        drawText(ctx, `第 ${this.waves.waveNumber} / ${this.waves.waveCount} 波`, sx + sw * 0.5, sy + 54, 16, "rgb(176,192,204)", "center");
      }
      drawButton(ctx, RESTART_BTN, next ? "下一关" : "再玩一次", inRect(this.mouse.x, this.mouse.y, RESTART_BTN), 22, "green");
      drawButton(ctx, MENU_BTN, "返回主菜单", inRect(this.mouse.x, this.mouse.y, MENU_BTN), 22, "stone");
    }
  }

  // ---------------- 公共 UI 绘制工具 ----------------
  function drawText(ctx, text, x, y, size, color, align = "center", bold = false, strokeW = 0, strokeColor = null) {
    ctx.save();
    ctx.font = `${bold ? "700 " : ""}${size}px -apple-system, BlinkMacSystemFont, "PingFang SC", "Hiragino Sans GB", "Microsoft YaHei", sans-serif`;
    ctx.textAlign = align;
    ctx.textBaseline = "middle";
    if (strokeW > 0 && strokeColor) {
      ctx.lineWidth = strokeW;
      ctx.strokeStyle = strokeColor;
      ctx.lineJoin = "round";
      ctx.strokeText(text, x, y);
    }
    ctx.fillStyle = color;
    ctx.fillText(text, x, y);
    ctx.restore();
  }

  function drawWoodFrame(ctx, x, y, w, h, r, rivets) {
    A.fillRR(ctx, x + 2, y + 5, w, h, r, "rgba(12,18,10,0.38)");
    A.fillRR(ctx, x, y, w, h, r, "rgb(44,26,14)");
    A.vgrad(ctx, x + 3, y + 3, w - 6, h - 6, "rgb(132,88,50)", "rgb(96,62,34)");
    for (let ly = y + 9; ly < y + h - 6; ly += 11) {
      A.drawLine(ctx, x + 6, ly, x + w - 6, ly, "rgb(84,52,28)", 1);
      A.drawLine(ctx, x + 8, ly + 1, x + w - 8, ly + 1, "rgb(144,98,58)", 1);
    }
    A.drawLine(ctx, x + 8, y + 4, x + w - 8, y + 4, "rgb(176,128,78)", 2);
    A.fillRR(ctx, x, y, w, h, r, null, "rgb(48,28,14)", 3);
    if (rivets) {
      for (const rx of [x + 8, x + w - 8]) {
        for (const ry of [y + 8, y + h - 8]) {
          ctx.beginPath(); ctx.arc(rx, ry, 3.2, 0, Math.PI * 2); ctx.fillStyle = "rgb(186,152,96)"; ctx.fill();
          ctx.beginPath(); ctx.arc(rx - 1, ry - 1, 1.2, 0, Math.PI * 2); ctx.fillStyle = "rgb(238,216,158)"; ctx.fill();
        }
      }
    }
  }

  function drawWell(ctx, x, y, w, h, r, fill) {
    A.fillRR(ctx, x, y, w, h, r, fill, "rgb(28,16,8)", 2);
  }

  function drawButton(ctx, rect, label, hovered, size = 22, tone = "green") {
    const ry = rect.y + (hovered ? -2 : 0);
    A.fillRR(ctx, rect.x + 2, ry + 5, rect.w, rect.h, 14, "rgba(8,12,10,0.45)");
    const [topC, botC, edgeC, hiC] = tone === "stone"
      ? [hovered ? "rgb(138,148,168)" : "rgb(112,122,140)", hovered ? "rgb(86,94,112)" : "rgb(70,78,94)", "rgb(38,42,54)", "rgb(186,198,218)"]
      : [hovered ? "rgb(136,214,72)" : "rgb(106,182,52)", hovered ? "rgb(78,148,34)" : "rgb(62,124,26)", "rgb(32,68,16)", "rgb(196,246,132)"];
    A.fillRR(ctx, rect.x, ry, rect.w, rect.h, 14, edgeC);
    ctx.save();
    ctx.beginPath();
    const rad = 11;
    const x = rect.x + 3, y = ry + 3, w = rect.w - 6, h = rect.h - 6;
    ctx.moveTo(x + rad, y); ctx.arcTo(x + w, y, x + w, y + h, rad); ctx.arcTo(x + w, y + h, x, y + h, rad);
    ctx.arcTo(x, y + h, x, y, rad); ctx.arcTo(x, y, x + w, y, rad); ctx.closePath(); ctx.clip();
    A.vgrad(ctx, x, y, w, h, topC, botC);
    A.fillRR(ctx, x + 6, y + 3, w - 12, 6, 3, hiC);
    ctx.restore();
    A.fillRR(ctx, rect.x, ry, rect.w, rect.h, 14, null, hovered ? "rgb(255,224,106)" : edgeC, 3);
    drawText(ctx, label, rect.x + rect.w * 0.5, ry + rect.h * 0.5, size, "#fff", "center", true, 3, tone === "stone" ? "rgb(28,32,42)" : "rgb(26,38,16)");
  }

  function drawBeltLogo(ctx, cx, cy, t) {
    A.fillRR(ctx, cx - 30, cy - 11, 60, 22, 11, "rgb(64,68,76)", "rgb(30,32,38)", 2);
    for (let i = 0; i < 6; i++) {
      const x = cx - 25 + ((i * 10 + t * 24) % 52);
      A.drawLine(ctx, x, cy - 8, x, cy + 8, "rgb(132,138,148)", 2);
    }
    for (const gx of [cx - 21, cx + 21]) {
      ctx.beginPath(); ctx.arc(gx, cy, 7, 0, Math.PI * 2); ctx.fillStyle = "rgb(206,164,66)"; ctx.fill();
      ctx.beginPath(); ctx.arc(gx, cy, 3, 0, Math.PI * 2); ctx.fillStyle = "rgb(96,72,24)"; ctx.fill();
    }
  }

  function makeCardBackdrop() {
    const c = document.createElement("canvas");
    c.width = SEED_W - 8;
    c.height = SEED_H - 27;
    const ctx = c.getContext("2d");
    A.vgrad(ctx, 0, 0, c.width, c.height, "rgb(156,218,250)", "rgb(218,244,255)");
    ctx.beginPath(); ctx.arc(c.width * 0.76, c.height * 0.24, 10, 0, Math.PI * 2); ctx.fillStyle = "rgb(244,252,255)"; ctx.fill();
    ctx.beginPath(); ctx.arc(c.width * 0.62, c.height * 0.28, 8, 0, Math.PI * 2); ctx.fill();
    ctx.beginPath(); ctx.ellipse(c.width * 0.5, c.height - 6, c.width * 0.65, 16, 0, 0, Math.PI * 2); ctx.fillStyle = "rgb(118,198,62)"; ctx.fill();
    ctx.beginPath(); ctx.ellipse(c.width * 0.5, c.height, c.width * 0.62, 13, 0, 0, Math.PI * 2); ctx.fillStyle = "rgb(92,168,44)"; ctx.fill();
    return c;
  }

  function drawTombstone(ctx, rect, mode, hovered, t, save) {
    const ry = rect.y + (hovered ? -5 : 0);
    const archR = rect.w * 0.5 - 6, cx = rect.x + rect.w * 0.5, archCy = ry + archR + 6;
    const pts = [[rect.x + 10, ry + rect.h]];
    for (let i = 0; i <= 18; i++) {
      const a = Math.PI + (i * Math.PI) / 18;
      pts.push([cx + Math.cos(a) * archR, archCy + Math.sin(a) * archR * 0.78]);
    }
    pts.push([rect.x + rect.w - 10, ry + rect.h]);
    A.drawPoly(ctx, pts.map(([px, py]) => [px + 4, py + 3]), "rgb(78,84,96)");
    A.drawPoly(ctx, pts, hovered ? "rgb(138,146,160)" : "rgb(118,126,138)", hovered ? "rgb(255,222,98)" : "rgb(42,48,56)", hovered ? 4 : 3);
    ctx.beginPath(); ctx.arc(rect.x + 24, ry + rect.h - 18, 9, 0, Math.PI * 2); ctx.fillStyle = "rgb(78,136,52)"; ctx.fill();
    ctx.beginPath(); ctx.arc(rect.x + rect.w - 26, ry + rect.h - 14, 11, 0, Math.PI * 2); ctx.fillStyle = "rgb(86,148,56)"; ctx.fill();

    const medY = ry + 52;
    ctx.beginPath(); ctx.arc(cx, medY, 24, 0, Math.PI * 2); ctx.fillStyle = "rgb(68,74,86)"; ctx.fill();
    if (mode === "adventure") A.drawSun(ctx, cx, medY, t, 14);
    else if (mode === "endless") A.drawZombieHead(ctx, cx, medY, 14);
    else if (mode === "conveyor") drawBeltLogo(ctx, cx, medY, t);
    else A.drawWaterIcon(ctx, cx, medY, 14);

    const tx = rect.x + 22, ty = ry + 86, tw = rect.w - 44, th = 96;
    A.fillRR(ctx, tx, ty, tw, th, 10, "rgb(58,64,74)", hovered ? "rgb(176,186,200)" : "rgb(86,94,106)", 2);
    drawText(ctx, rect.title, cx, ty + 26, 22, hovered ? "rgb(255,232,118)" : "rgb(244,246,250)", "center", true, 3, "rgb(28,32,38)");
    const descLines = rect.desc.split("\n");
    descLines.slice(0, 2).forEach((line, li) => drawText(ctx, line, cx, ty + 54 + li * 20, 11, "rgb(206,218,228)", "center"));

    if (mode === "endless" && save.endlessWave) {
      A.fillRR(ctx, rect.x + 16, ry + rect.h - 36, rect.w - 32, 22, 6, "rgb(46,58,36)", "rgb(148,198,92)", 1);
      drawText(ctx, `最高纪录：第 ${save.endlessWave} 波 · ${save.endlessScore || 0} 分`, cx, ry + rect.h - 25, 10, "rgb(255,214,92)", "center", true);
    }
    for (let gx = rect.x + 18; gx < rect.x + rect.w - 14; gx += 22) {
      const gy = rect.y + rect.h + 2;
      A.drawPoly(ctx, [[gx - 8, gy], [gx - 2, gy - 14], [gx + 5, gy]], "rgb(46,108,26)");
      A.drawPoly(ctx, [[gx - 3, gy], [gx + 4, gy - 16], [gx + 10, gy]], "rgb(88,168,44)");
    }
  }

  function drawStoneDialog(ctx, rect) {
    ctx.fillStyle = "rgba(8,16,10,0.64)";
    ctx.fillRect(0, 0, SCREEN_W, SCREEN_H);
    A.fillRR(ctx, rect.x + 4, rect.y + 8, rect.w, rect.h, 20, "rgba(0,0,0,0.5)");
    A.fillRR(ctx, rect.x, rect.y, rect.w, rect.h, 20, "rgb(38,42,50)");
    A.fillRR(ctx, rect.x + 3, rect.y + 3, rect.w - 6, rect.h - 6, 17, "rgb(104,112,126)", "rgb(176,186,202)", 2);
    const header = { x: rect.x + 28, y: rect.y - 18, w: rect.w - 56, h: 48 };
    drawWoodFrame(ctx, header.x, header.y, header.w, header.h, 12, true);
    const well = { x: rect.x + 16, y: rect.y + 34, w: rect.w - 32, h: rect.h - 48 };
    A.fillRR(ctx, well.x, well.y, well.w, well.h, 14, "rgb(42,48,58)", "rgb(28,32,40)", 3);
    return { header, well };
  }

  // ---------------- 微信自适应视口（竖屏自动 90° 横放铺满） ----------------
  const stage = document.getElementById("stage");
  const canvas = document.getElementById("game");
  let rotated = false;

  function resize() {
    const vw = window.innerWidth;
    const vh = window.innerHeight;
    rotated = vh > vw;
    const availW = rotated ? vh : vw;
    const availH = rotated ? vw : vh;
    const scale = Math.min(availW / SCREEN_W, availH / SCREEN_H);
    const w = Math.round(SCREEN_W * scale);
    const h = Math.round(SCREEN_H * scale);
    stage.style.width = w + "px";
    stage.style.height = h + "px";
    stage.style.transform = rotated
      ? "translate(-50%, -50%) rotate(90deg)"
      : "translate(-50%, -50%)";
  }

  function mapPoint(clientX, clientY) {
    const rect = canvas.getBoundingClientRect();
    if (!rotated) {
      return [
        ((clientX - rect.left) / rect.width) * SCREEN_W,
        ((clientY - rect.top) / rect.height) * SCREEN_H,
      ];
    }
    // 顺时针旋转 90° 后：屏幕 Y 轴正向 -> 画布 X 轴正向；屏幕 X 轴反向 -> 画布 Y 轴正向
    const x = ((clientY - rect.top) / rect.height) * SCREEN_W;
    const y = (1 - (clientX - rect.left) / rect.width) * SCREEN_H;
    return [x, y];
  }

  window.addEventListener("resize", resize);
  window.addEventListener("orientationchange", () => setTimeout(resize, 120));
  resize();

  const game = new Game(canvas);
  window.__pvzGame = game;

  canvas.addEventListener("contextmenu", (e) => e.preventDefault());
  canvas.addEventListener("pointerdown", (e) => {
    e.preventDefault();
    const [x, y] = mapPoint(e.clientX, e.clientY);
    game.onPointerDown(x, y, e.button);
  });
  window.addEventListener("pointermove", (e) => {
    const [x, y] = mapPoint(e.clientX, e.clientY);
    game.onPointerMove(x, y);
  });
  window.addEventListener("pointerup", (e) => {
    const [x, y] = mapPoint(e.clientX, e.clientY);
    game.onPointerUp(x, y);
  });
  window.addEventListener("keydown", (e) => {
    if (["Space", "ArrowUp", "ArrowDown"].includes(e.code)) e.preventDefault();
    if (!e.repeat) game.onKeyDown(e.code);
  });

  // 微信内防止双指缩放和下拉回弹
  document.addEventListener("touchmove", (e) => e.preventDefault(), { passive: false });

  let last = performance.now();
  function loop(now) {
    const dt = Math.min(0.05, (now - last) / 1000);
    last = now;
    game.update(dt);
    game.draw();
    requestAnimationFrame(loop);
  }
  requestAnimationFrame(loop);
})();
