// 原版风格 2.5D 立体植物、西装僵尸、前院庭院场景与图标（纯 Canvas 2D，零外部素材）
(function () {
  "use strict";

  const SCREEN_W = 1200;
  const SCREEN_H = 760;
  const COLS = 9;
  const ROWS = 5;
  const CELL_W = 96;
  const CELL_H = 112;
  const BOARD_X = 240;
  const BOARD_Y = 140;
  const BOARD_W = COLS * CELL_W;
  const BOARD_H = ROWS * CELL_H;
  const BOARD_RIGHT = BOARD_X + BOARD_W;
  const BOARD_BOTTOM = BOARD_Y + BOARD_H;
  const WATER_ROWS = [2, 3];

  function laneCenter(row) {
    return BOARD_Y + row * CELL_H + CELL_H * 0.5;
  }

  function rgb(c, a) {
    if (a === undefined) return `rgb(${c[0]},${c[1]},${c[2]})`;
    return `rgba(${c[0]},${c[1]},${c[2]},${a})`;
  }

  function mix(a, b, k) {
    k = Math.max(0, Math.min(1, k));
    return [
      Math.round(a[0] + (b[0] - a[0]) * k),
      Math.round(a[1] + (b[1] - a[1]) * k),
      Math.round(a[2] + (b[2] - a[2]) * k),
    ];
  }

  function withFlash(c, flash) {
    return flash > 0 ? mix(c, [255, 255, 255], Math.min(1, flash) * 0.52) : c;
  }

  function rrPath(ctx, x, y, w, h, r) {
    const rad = Math.min(r, w * 0.5, h * 0.5);
    ctx.beginPath();
    ctx.moveTo(x + rad, y);
    ctx.arcTo(x + w, y, x + w, y + h, rad);
    ctx.arcTo(x + w, y + h, x, y + h, rad);
    ctx.arcTo(x, y + h, x, y, rad);
    ctx.arcTo(x, y, x + w, y, rad);
    ctx.closePath();
  }

  function fillRR(ctx, x, y, w, h, r, fill, stroke, lw) {
    rrPath(ctx, x, y, w, h, r);
    if (fill) {
      ctx.fillStyle = fill;
      ctx.fill();
    }
    if (stroke) {
      ctx.strokeStyle = stroke;
      ctx.lineWidth = lw || 2;
      ctx.stroke();
    }
  }

  function vgrad(ctx, x, y, w, h, topC, botC) {
    const g = ctx.createLinearGradient(0, y, 0, y + h);
    g.addColorStop(0, topC);
    g.addColorStop(1, botC);
    ctx.fillStyle = g;
    ctx.fillRect(x, y, w, h);
  }

  function hgrad(ctx, x, y, w, h, leftC, rightC) {
    const g = ctx.createLinearGradient(x, 0, x + w, 0);
    g.addColorStop(0, leftC);
    g.addColorStop(1, rightC);
    ctx.fillStyle = g;
    ctx.fillRect(x, y, w, h);
  }

  function drawPoly(ctx, pts, fill, stroke, lw) {
    if (!pts.length) return;
    ctx.beginPath();
    ctx.moveTo(pts[0][0], pts[0][1]);
    for (let i = 1; i < pts.length; i++) ctx.lineTo(pts[i][0], pts[i][1]);
    ctx.closePath();
    if (fill) {
      ctx.fillStyle = fill;
      ctx.fill();
    }
    if (stroke) {
      ctx.strokeStyle = stroke;
      ctx.lineWidth = lw || 2;
      ctx.lineJoin = "round";
      ctx.stroke();
    }
  }

  function drawLine(ctx, x0, y0, x1, y1, color, lw) {
    ctx.beginPath();
    ctx.moveTo(x0, y0);
    ctx.lineTo(x1, y1);
    ctx.strokeStyle = color;
    ctx.lineWidth = lw;
    ctx.lineCap = "round";
    ctx.lineJoin = "round";
    ctx.stroke();
  }

  function drawPolyline(ctx, pts, color, lw) {
    if (pts.length < 2) return;
    ctx.beginPath();
    ctx.moveTo(pts[0][0], pts[0][1]);
    for (let i = 1; i < pts.length; i++) ctx.lineTo(pts[i][0], pts[i][1]);
    ctx.strokeStyle = color;
    ctx.lineWidth = lw;
    ctx.lineCap = "round";
    ctx.lineJoin = "round";
    ctx.stroke();
  }

  function groundShadow(ctx, cx, cy, rx = 28, ry = 8.5) {
    ctx.save();
    ctx.translate(cx + 4, cy);
    ctx.scale(rx, ry);
    const g = ctx.createRadialGradient(-0.15, 0, 0, 0, 0, 1.32);
    g.addColorStop(0, "rgba(15,24,38,.5)");
    g.addColorStop(0.67, "rgba(15,24,38,.23)");
    g.addColorStop(1, "rgba(15,24,38,0)");
    ctx.fillStyle = g;
    ctx.fillRect(-1.32, -1.32, 2.64, 2.64);
    ctx.restore();
  }

  // Keep the light fixed in world space, including on rotating petals and thin parts.
  function shadedOval(ctx, cx, cy, rx, ry, base, dark, light, outline, angle = 0, flash = 0, spec = true, outlineW = 2.1) {
    base = withFlash(base, flash);
    dark = withFlash(dark, flash);
    light = withFlash(light, flash);
    const ca = Math.cos(angle), sa = Math.sin(angle);
    const ux = -0.34 * ca - 0.41 * sa, uy = 0.34 * sa - 0.41 * ca;
    ctx.save();
    ctx.translate(cx, cy);
    if (angle) ctx.rotate(angle);
    if (outlineW) {
      ctx.beginPath();
      ctx.ellipse(0, 0, rx + outlineW, ry + outlineW, 0, 0, Math.PI * 2);
      ctx.fillStyle = rgb(withFlash(outline, flash));
      ctx.fill();
    }
    ctx.scale(rx, ry);
    const g = ctx.createRadialGradient(ux, uy, 0, 0, 0, 1);
    g.addColorStop(0.15, rgb(light));
    g.addColorStop(0.64, rgb(base));
    g.addColorStop(0.90, rgb(mix(dark, [38,21,74], 0.09)));
    g.addColorStop(1, rgb(mix(dark, light, 0.35)));
    ctx.beginPath();
    ctx.arc(0, 0, 1, 0, Math.PI * 2);
    ctx.fillStyle = g;
    ctx.fill();
    if (spec && Math.min(rx, ry) >= 6) {
      ctx.fillStyle = rgb(mix(light, [255,255,255], 0.83));
      ctx.beginPath();
      ctx.ellipse(ux, uy, 0.20, 0.12, -0.34, 0, Math.PI * 2);
      ctx.fill();
      if (Math.min(rx, ry) >= 12) {
        ctx.beginPath();
        ctx.arc(ux+0.26, uy+0.13, 0.065, 0, Math.PI*2);
        ctx.fill();
      }
    }
    ctx.restore();
  }

  // 锥形 2.5D 立体圆柱段（茎秆、僵尸四肢、木棒）
  function shadedCapsule(ctx, p0, p1, r0, r1, base, dark, light, outline, flash = 0) {
    base = withFlash(base, flash);
    dark = withFlash(dark, flash);
    light = withFlash(light, flash);
    outline = withFlash(outline, flash);

    const dx = p1[0] - p0[0];
    const dy = p1[1] - p0[1];
    const dist = Math.hypot(dx, dy);
    if (dist < 0.5) {
      shadedOval(ctx, p0[0], p0[1], r0, r0, base, dark, light, outline, 0, flash, false);
      return;
    }
    let nx = -dy / dist;
    let ny = dx / dist;
    if (nx * -0.55 + ny * -0.83 < 0) {
      nx = -nx;
      ny = -ny;
    }
    const rMax = Math.max(r0, r1);
    const mx = (p0[0] + p1[0]) * 0.5;
    const my = (p0[1] + p1[1]) * 0.5;
    const g = ctx.createLinearGradient(mx + nx * rMax, my + ny * rMax, mx - nx * rMax, my - ny * rMax);
    g.addColorStop(0, rgb(light));
    g.addColorStop(0.42, rgb(base));
    g.addColorStop(1, rgb(dark));

    const ang = Math.atan2(dy, dx);
    ctx.beginPath();
    ctx.arc(p0[0], p0[1], r0, ang + Math.PI * 0.5, ang + Math.PI * 1.5);
    ctx.arc(p1[0], p1[1], r1, ang - Math.PI * 0.5, ang + Math.PI * 0.5);
    ctx.closePath();
    ctx.fillStyle = g;
    ctx.fill();
    ctx.strokeStyle = rgb(outline);
    ctx.lineWidth = 2.0;
    ctx.lineJoin = "round";
    ctx.stroke();
  }

  function plumpLeaf(ctx, x, y, angle, length, width,
                     base = [84, 178, 42], dark = [42, 112, 20], light = [156, 228, 84],
                     outline = [22, 62, 12], flash = 0, curl = 0.16) {
    base = withFlash(base, flash);
    dark = withFlash(dark, flash);
    light = withFlash(light, flash);
    outline = withFlash(outline, flash);

    const ca = Math.cos(angle);
    const sa = Math.sin(angle);
    const nx = -sa;
    const ny = ca;
    const steps = 10;
    const upper = [];
    const lower = [];
    const spine = [];
    for (let i = 0; i <= steps; i++) {
      const u = i / steps;
      const bend = Math.sin(u * Math.PI) * curl * width + u * u * curl * width * 0.8;
      const prof = Math.sin(Math.PI * Math.pow(u, 0.72)) * (1 - 0.05 * u);
      const hw = width * 0.5 * prof;
      const px = x + ca * (length * u) + nx * bend;
      const py = y + sa * (length * u) + ny * bend;
      spine.push([px, py]);
      upper.push([px - nx * hw, py - ny * hw]);
      lower.push([px + nx * hw, py + ny * hw]);
    }
    const full = upper.concat(lower.slice().reverse());
    drawPoly(ctx, spine.concat(lower.slice().reverse()), rgb(dark));
    drawPoly(ctx, upper.concat(spine.slice().reverse()), rgb(base));
    drawPolyline(ctx, spine.slice(0, -1), rgb(light), 1.8);
    drawPoly(ctx, full, null, rgb(outline), 2.0);
  }

  function leafRosette(ctx, cx, cy, scale = 1, flash = 0,
                       base = [84, 178, 42], dark = [42, 112, 20], light = [160, 232, 86],
                       outline = [22, 62, 12]) {
    const bBase = mix(base, dark, 0.28);
    const bLight = mix(light, base, 0.35);
    plumpLeaf(ctx, cx - 2 * scale, cy - 1 * scale, -2.48, 33 * scale, 18 * scale, bBase, dark, bLight, outline, flash, -0.12);
    plumpLeaf(ctx, cx + 2 * scale, cy - 1 * scale, -0.66, 33 * scale, 18 * scale, bBase, dark, bLight, outline, flash, 0.12);
    plumpLeaf(ctx, cx - 3 * scale, cy + 2 * scale, 3.01, 32 * scale, 19.5 * scale, base, dark, light, outline, flash, 0.15);
    plumpLeaf(ctx, cx + 3 * scale, cy + 2 * scale, 0.13, 32 * scale, 19.5 * scale, base, dark, light, outline, flash, -0.15);
  }

  function cartoonEye(ctx, x, y, rx, ry, px = 1, py = 0,
                      sclera = [255, 255, 252], pupil = [20, 24, 18], outline = [28, 32, 22], flash = 0) {
    sclera = withFlash(sclera, flash);
    outline = withFlash(outline, flash);
    ctx.beginPath();
    ctx.ellipse(x, y, rx, ry, 0, 0, Math.PI * 2);
    ctx.fillStyle = rgb(sclera);
    ctx.fill();
    ctx.strokeStyle = rgb(outline);
    ctx.lineWidth = 1.6;
    ctx.stroke();

    const prx = Math.max(1.5, rx * 0.54);
    const pry = Math.max(1.7, ry * 0.58);
    ctx.beginPath();
    ctx.ellipse(x + px, y + py, prx, pry, 0, 0, Math.PI * 2);
    ctx.fillStyle = rgb(pupil);
    ctx.fill();

    ctx.beginPath();
    ctx.arc(x + px - prx * 0.32, y + py - pry * 0.34, Math.max(1.0, prx * 0.35), 0, Math.PI * 2);
    ctx.fillStyle = "#fff";
    ctx.fill();
  }

  // ---------------- 阳光 & 豌豆 & 能量豆 & 铁铲 & 割草机 ----------------
  function drawSun(ctx, cx, cy, t = 0, radius = 22, scale = 1) {
    const r = radius * scale;
    const glow = ctx.createRadialGradient(cx, cy, r * 0.6, cx, cy, r * 1.75);
    glow.addColorStop(0, "rgba(255,224,92,0.34)");
    glow.addColorStop(1, "rgba(255,224,92,0)");
    ctx.beginPath();
    ctx.arc(cx, cy, r * 1.75, 0, Math.PI * 2);
    ctx.fillStyle = glow;
    ctx.fill();

    const n = 12;
    const outer = [];
    for (let i = 0; i < n * 2; i++) {
      const a = t * 0.55 + (i * Math.PI) / n;
      const rad = r * (i % 2 === 0 ? 1.44 : 1.06);
      outer.push([cx + Math.cos(a) * rad, cy + Math.sin(a) * rad]);
    }
    drawPoly(ctx, outer, "rgb(255,168,24)", "rgb(192,106,12)", 1.6);

    const inner = [];
    for (let i = 0; i < n * 2; i++) {
      const a = -t * 0.35 + ((i + 0.5) * Math.PI) / n;
      const rad = r * (i % 2 === 0 ? 1.24 : 0.96);
      inner.push([cx + Math.cos(a) * rad, cy + Math.sin(a) * rad]);
    }
    drawPoly(ctx, inner, "rgb(255,212,48)");
    shadedOval(ctx, cx, cy, r * 0.88, r * 0.88, [255, 222, 58], [236, 162, 20], [255, 248, 168], [188, 108, 14], 0, 0, true, 1.5);
  }

  function drawPea(ctx, x, y, t = 0, snow = false, source = "") {
    if (source === "repeater") {
      for (const dy of [-4, 4]) drawLine(ctx, x - 29, y + dy, x - 5, y + dy, "#ffef74", 2);
    } else if (source === "threepeater") {
      for (const sign of [-1, 1]) drawPoly(ctx, [[x - 4, y], [x - 22, y + sign * 11], [x - 15, y]], "#a0f7d5");
    }
    if (snow) {
      for (let i = 0; i < 3; i++) {
        const ox = x - 11 - i * 4.5;
        const oy = y + Math.sin(t * 9 + i * 1.8) * 2.2;
        const s = 3.6 - i * 0.8;
        drawPoly(ctx, [[ox - s, oy], [ox, oy - s * 0.8], [ox + s, oy], [ox, oy + s * 0.8]],
          `rgba(196,242,255,${0.75 - i * 0.18})`);
      }
      shadedOval(ctx, x, y, 9.2, 8.8, [98, 204, 248], [38, 124, 186], [224, 250, 255], [22, 74, 122], 0, 0, true, 1.8);
    } else {
      ctx.beginPath();
      ctx.ellipse(x - 11, y, 8, 4, 0, 0, Math.PI * 2);
      ctx.fillStyle = "rgba(162,238,92,0.45)";
      ctx.fill();
      shadedOval(ctx, x, y, 9.2, 8.8, [114, 210, 46], [52, 132, 20], [204, 252, 118], [24, 70, 12], 0, 0, true, 1.8);
    }
  }

  function drawFoodIcon(ctx, cx, cy, r = 16, t = 0) {
    const glow = ctx.createRadialGradient(cx, cy, r * 0.5, cx, cy, r * 1.6);
    glow.addColorStop(0, "rgba(126,255,142,0.38)");
    glow.addColorStop(1, "rgba(126,255,142,0)");
    ctx.beginPath();
    ctx.arc(cx, cy, r * 1.6, 0, Math.PI * 2);
    ctx.fillStyle = glow;
    ctx.fill();
    shadedOval(ctx, cx, cy, r, r, [62, 206, 92], [24, 122, 48], [184, 255, 172], [16, 74, 28], 0, 0, true, 1.8);
    plumpLeaf(ctx, cx - r * 0.43, cy + r * 0.36, -0.72, r * 1.14, r * 0.7,
      [214, 255, 120], [124, 216, 62], [255, 255, 224], [32, 116, 42], 0, -0.12);
    for (let i = 0; i < 3; i++) {
      const a = t * 1.9 + i * 2.09;
      ctx.beginPath();
      ctx.arc(cx + Math.cos(a) * r * 1.18, cy + Math.sin(a) * r * 0.82, Math.max(1.2, r * 0.1), 0, Math.PI * 2);
      ctx.fillStyle = "rgb(232,255,204)";
      ctx.fill();
    }
  }

  function drawShovelIcon(ctx, cx, cy, scale = 1) {
    ctx.save();
    ctx.translate(cx, cy);
    ctx.scale(scale, scale);
    shadedCapsule(ctx, [14, -22], [-3, 1], 3.6, 3.2, [192, 138, 78], [116, 76, 36], [238, 194, 134], [52, 32, 14]);
    shadedCapsule(ctx, [8, -28], [22, -18], 3.6, 3.6, [188, 46, 38], [118, 22, 18], [242, 108, 96], [48, 14, 12]);
    const blade = [[-13, -2], [7, 10], [2, 22], [-11, 28], [-19, 18], [-21, 7]];
    drawPoly(ctx, blade, "rgb(152,162,178)");
    drawPoly(ctx, [[-12, 1], [-1, 8], [-10, 25], [-18, 15]], "rgb(218,226,238)");
    drawPoly(ctx, [[-12, 3], [-6, 7], [-14, 18]], "#fff");
    drawPoly(ctx, blade, null, "rgb(46,52,62)", 2.0);
    spade(ctx, 0, 0);
    ctx.restore();
  }

  function drawWaterWake(ctx, cx, cy, rx = 30, ry = 7) {
    ctx.beginPath(); ctx.ellipse(cx, cy, rx, ry, 0, 0, Math.PI * 2); ctx.fillStyle = "rgb(32,108,146)"; ctx.fill();
    ctx.beginPath(); ctx.ellipse(cx, cy + 1.5, rx - 2, ry - 1.5, 0, 0, Math.PI * 2); ctx.fillStyle = "rgb(128,202,234)"; ctx.fill();
    ctx.beginPath(); ctx.ellipse(cx, cy - 0.5, rx * 0.72, ry * 0.35, 0, 0, Math.PI * 2);
    ctx.strokeStyle = "rgb(228,246,255)"; ctx.lineWidth = 1; ctx.stroke();
  }

  function drawMower(ctx, x, y, running = false, t = 0, pool = false) {
    if (pool) drawWaterWake(ctx, x, y + 12, 30, 8);
    else groundShadow(ctx, x, y + 13, 27, 6);
    const by = y + (running ? Math.sin(t * 42) * 0.9 : 0);
    drawPolyline(ctx, [[x - 14, by - 8], [x - 31, by - 29], [x - 24, by - 31]], "rgb(46,50,58)", 5);
    drawPolyline(ctx, [[x - 14, by - 8], [x - 31, by - 29], [x - 24, by - 31]], "rgb(198,206,218)", 2.4);
    drawLine(ctx, x - 33, by - 28, x - 23, by - 32, pool ? "rgb(44,142,212)" : "rgb(196,40,34)", 4.2);

    const spin = running ? t * 26 : 0.4;
    for (let i = 0; i < 3; i++) {
      const a = spin + (i * Math.PI) / 3;
      drawLine(ctx, x + 17, by + 4, x + 17 + Math.cos(a) * 11, by + 4 + Math.sin(a) * 5.5, "rgb(214,220,228)", 3);
    }
    const chassis = [[x - 23, by + 7], [x + 22, by + 7], [x + 20, by - 7], [x - 19, by - 9]];
    const mainC = pool ? "rgb(42,126,198)" : "rgb(196,38,32)";
    const hiC = pool ? "rgb(112,198,246)" : "rgb(242,92,78)";
    const outC = pool ? "rgb(16,50,86)" : "rgb(58,14,14)";
    drawPoly(ctx, chassis, mainC);
    drawPoly(ctx, [[x - 18, by - 7], [x + 17, by - 6], [x + 15, by - 1], [x - 19, by - 1]], hiC);
    drawPoly(ctx, chassis, null, outC, 2);
    if (pool) {
      shadedOval(ctx, x, by + 13, 27, 6.5, [236, 244, 250], [150, 178, 198], [255, 255, 255], [36, 66, 92], 0, 0, false, 1.6);
    }
    shadedOval(ctx, x - 2, by - 12, 11.5, 6.5, [92, 98, 108], [48, 52, 60], [176, 184, 196], [28, 30, 36], 0, 0, false, 1.6);
    shadedOval(ctx, x - 2, by - 15, 6.5, 3.6, [236, 186, 46], [168, 118, 18], [255, 232, 132], [68, 44, 10], 0, 0, false, 1.3);
    if (pool) return mowerParts(ctx, x, by, spin, true);
    for (const [wx, wr] of [[x - 14, 8.2], [x + 13, 7.2]]) {
      shadedOval(ctx, wx, y + 8, wr, wr, [56, 58, 66], [28, 30, 36], [108, 112, 124], [18, 20, 24], 0, 0, false, 1.5);
      shadedOval(ctx, wx, y + 8, wr * 0.48, wr * 0.48, [242, 196, 54], [172, 122, 18], [255, 238, 142], [64, 42, 10], 0, 0, false, 1.1);
    }
    mowerParts(ctx, x, by, spin, false);
  }

  function mowerParts(ctx, x, y, spin, pool) {
    const steel = [45, 60, 79];
    const chrome = [202, 224, 232];
    const brass = [254, 207, 62];
    stroke(ctx, x+15, y-9, x+21, y-14, steel, 6);
    stroke(ctx, x+15, y-9, x+21, y-14, chrome, 3);
    stroke(ctx, x+17, y-15, x+23, y-13, steel, 3);
    for (let i = -1; i < 2; i++) {
      stroke(ctx, x+i*4-1, y-5, x+i*4-2, y+2, steel, 2.8);
    }
    pin(ctx, x+20, y-2, 4, steel);
    pin(ctx, x+21, y-3, 2.8, [255, 247, 160]);
    if (pool) {
      for (const s of [-1, 1]) {
        pin(ctx, x+s*16, y+5, 6.5, steel);
        pin(ctx, x+s*16, y+5, 5, [73, 157, 240]);
        for (let i = 0; i < 3; i++) {
          const a = spin+i*(2*Math.PI)/3;
          stroke(ctx, x+s*16, y+5, x+s*16+4*Math.cos(a), y+5+4*Math.sin(a), chrome, 2);
        }
      }
      stroke(ctx, x-12, y+10, x+12, y+10, steel, 3);
      stroke(ctx, x-7, y+14, x+7, y+14, [55, 148, 213], 2);
    } else {
      for (const s of [-1, 1]) {
        for (let i = 0; i < 5; i++) {
          const a = spin+i*(2*Math.PI)/5;
          pin(ctx, x+s*13.5-0.5+5.7*Math.cos(a), y+8+5.7*Math.sin(a), 1, chrome);
        }
        pin(ctx, x+s*13.5-0.5, y+8, 2, brass);
      }
    }
  }
  function spade(ctx, x, y) {
    stroke(ctx, x-3, y+4, x-11, y+23, [77, 98, 122], 2);
    stroke(ctx, x-1, y+5, x-9, y+22, [247, 255, 255], 1.6);
    stroke(ctx, x-5, y+3, x+1, y-5, [53, 56, 68], 8);
    stroke(ctx, x-5, y+3, x+1, y-5, [140, 158, 184], 5);
    pin(ctx, x-3, y, 1.6, [255, 224, 138]);
  }

  function drawWaterIcon(ctx, cx, cy, r = 10) {
    shadedOval(ctx, cx, cy, r, r * 0.96, [84, 178, 226], [28, 104, 164], [172, 232, 250], [18, 58, 92], 0, 0, true, 1.8);
    for (const oy of [-r * 0.34, r * 0.10, r * 0.52]) {
      const pts = [];
      for (let k = 0; k <= 8; k++) {
        const a = -Math.PI + (k * Math.PI) / 8;
        pts.push([cx + Math.cos(a) * r * 0.72, cy + oy + Math.sin(a) * r * 0.14]);
      }
      drawPolyline(ctx, pts, "rgb(224,248,255)", Math.max(1.4, r * 0.11));
    }
    shadedOval(ctx, cx - r * 0.14, cy + r * 0.20, r * 0.42, r * 0.18, [92, 186, 72], [42, 118, 44], [162, 232, 106], [20, 68, 30], 0, 0, false, 1.2);
    ctx.beginPath(); ctx.arc(cx + r * 0.14, cy + r * 0.12, Math.max(1.5, r * 0.12), 0, Math.PI * 2);
    ctx.fillStyle = "rgb(255,176,208)"; ctx.fill();
  }

  function drawZombieHead(ctx, cx, cy, r = 10) {
    shadedOval(ctx, cx, cy, r, r * 0.96, [144, 172, 114], [92, 118, 68], [192, 218, 158], [36, 48, 26], 0, 0, true, 1.8);
    cartoonEye(ctx, cx - r * 0.34, cy - r * 0.12, r * 0.32, r * 0.34, -0.4, 0, [255, 248, 204], [22, 24, 18], [36, 48, 26]);
    cartoonEye(ctx, cx + r * 0.30, cy - r * 0.14, r * 0.25, r * 0.27, -0.3, 0, [255, 248, 204], [22, 24, 18], [36, 48, 26]);
    fillRR(ctx, cx - r * 0.42, cy + r * 0.34, r * 0.84, r * 0.28, 1, "rgb(46,24,24)");
    ctx.fillStyle = "rgb(238,232,186)";
    ctx.fillRect(cx - r * 0.28, cy + r * 0.34, r * 0.18, r * 0.18);
    ctx.fillRect(cx + r * 0.08, cy + r * 0.34, r * 0.18, r * 0.18);
  }

  // ---------------- 十种原版 2.5D 经典植物 ----------------
  function drawSunflower(ctx, cx, cy, t, flash) {
    const sway = Math.sin(t * 2.3) * 3.6;
    const bob = Math.cos(t * 4.6) * 1.3;
    leafRosette(ctx, cx, cy + 32, 0.94, flash);
    const hx = cx + sway;
    const hy = cy - 11 + bob;
    const mid = [cx - 3 + sway * 0.35, cy + 16];
    plumpLeaf(ctx, mid[0] - 1, mid[1] + 3, -2.55, 19, 9.5, [84, 178, 42], [42, 112, 20], [156, 228, 84], [22, 62, 12], flash, -0.15);
    plumpLeaf(ctx, mid[0] + 2, mid[1] + 1, -0.55, 19, 9.5, [84, 178, 42], [42, 112, 20], [156, 228, 84], [22, 62, 12], flash, 0.15);
    shadedCapsule(ctx, [cx, cy + 34], mid, 5.2, 4.6, [78, 170, 38], [38, 104, 18], [152, 224, 80], [22, 60, 12], flash);
    shadedCapsule(ctx, mid, [hx, hy + 14], 4.6, 4.2, [86, 180, 42], [42, 110, 20], [160, 232, 86], [22, 60, 12], flash);

    const n = 12;
    for (let layer = 0; layer < 2; layer++) {
      for (let i = 0; i < n; i++) {
        const a = ((i + (layer === 0 ? 0.5 : 0)) * 2 * Math.PI) / n + sway * 0.015;
        const dist = layer === 0 ? 24.5 : 25.0;
        const px = hx + Math.cos(a) * dist;
        const py = hy + Math.sin(a) * dist * 0.95;
        if (layer === 0) {
          shadedOval(ctx, px, py, 12.4, 6.8, [240, 148, 22], [196, 104, 12], [255, 196, 68], [112, 54, 8], a, flash, false, 1.5);
        } else {
          shadedOval(ctx, px, py, 12.7, 7.4, [255, 208, 34], [228, 146, 16], [255, 246, 142], [124, 62, 10], a, flash, false, 1.5);
        }
      }
    }
    shadedOval(ctx, hx, hy, 20.5, 19.2, [188, 101, 31], [124, 59, 22], [248, 182, 83], [58, 28, 10], 0, flash, false, 2.0);
    for (const side of [-1, 1]) {
      const ex = hx + side * 7.2;
      const ey = hy - 2.6;
      ctx.beginPath();
      ctx.ellipse(hx + side * 11.5, hy + 3.6, 3.8, 2.5, 0, 0, Math.PI * 2);
      ctx.fillStyle = rgb(withFlash([228, 122, 54], flash));
      ctx.fill();
      ctx.beginPath();
      ctx.ellipse(ex, ey, 3.4, 4.3, 0, 0, Math.PI * 2);
      ctx.fillStyle = "rgb(22,18,14)";
      ctx.fill();
      ctx.beginPath();
      ctx.arc(ex - 1.1, ey - 1.4, 1.4, 0, Math.PI * 2);
      ctx.fillStyle = "#fff";
      ctx.fill();
    }
    drawPolyline(ctx, [[hx - 9.5, hy + 4.8], [hx - 6, hy + 8.6], [hx, hy + 10.2], [hx + 6, hy + 8.6], [hx + 9.5, hy + 4.8]],
      rgb(withFlash([48, 22, 10], flash)), 2.4);
  }

  function peashooterHead(ctx, hx, hy, scale, t, flash, variant = "pea", tilt = 0) {
    let base, dark, light, out, bore;
    if (variant === "snow") {
      base = [98, 202, 246]; dark = [42, 126, 184]; light = [212, 248, 255]; out = [22, 72, 114]; bore = [18, 56, 88];
    } else if (variant === "repeater") {
      base = [88, 188, 38]; dark = [40, 114, 18]; light = [182, 242, 98]; out = [20, 62, 10]; bore = [18, 46, 10];
    } else {
      base = [108, 206, 44]; dark = [48, 128, 20]; light = [196, 248, 108]; out = [24, 68, 12]; bore = [20, 50, 12];
    }
    const ca = Math.cos(tilt), sa = Math.sin(tilt);
    const tr = (dx, dy) => [hx + (dx * ca - dy * sa) * scale, hy + (dx * sa + dy * ca) * scale];

    if (variant === "snow") {
      const crystals = [
        [[-14, -8], [-33, -20], [-29, -8], [-18, -1]],
        [[-15, -2], [-36, -5], [-30, 5], [-16, 5]],
        [[-12, -13], [-25, -29], [-17, -25], [-9, -14]],
      ];
      for (const poly of crystals) {
        const pts = poly.map(([px, py]) => tr(px, py));
        drawPoly(ctx, pts, rgb(withFlash([168, 234, 255], flash)), rgb(withFlash(out, flash)), 1.8);
      }
    } else if (variant === "repeater") {
      plumpLeaf(ctx, ...tr(-14, -10), -2.52 + tilt, 24 * scale, 12 * scale, [66, 158, 30], [32, 92, 14], [144, 218, 76], out, flash, -0.22);
      plumpLeaf(ctx, ...tr(-16, -2), -2.98 + tilt, 25 * scale, 12 * scale, base, dark, light, out, flash, -0.18);
    } else {
      plumpLeaf(ctx, ...tr(-15, -7), -2.68 + tilt, 23 * scale, 11.5 * scale, base, dark, light, out, flash, -0.24);
    }
    plumpLeaf(ctx, ...tr(-2, 16), 2.35 + tilt, 14 * scale, 8 * scale, base, dark, light, out, flash, 0.1);

    const puff = Math.sin(t * 4.2) * 1.2;
    const snoutBase = tr(11, 1.0);
    const snoutTip = tr(30.5 + puff, 2.0);
    const [lipX, lipY] = tr(32.5 + puff, 2.2);

    shadedCapsule(ctx, snoutBase, snoutTip, 10.2 * scale, 8.8 * scale, base, dark, light, out, flash);
    shadedOval(ctx, hx, hy, 20.5 * scale, 19.2 * scale, base, dark, light, out, tilt, flash, true, 2.0);

    // 无缝融合桥接块
    const [bx, by] = tr(17.5, 1.4);
    ctx.save();
    ctx.translate(bx, by);
    ctx.rotate(tilt);
    ctx.beginPath();
    ctx.ellipse(0, 0, 8.2 * scale, 7.6 * scale, 0, 0, Math.PI * 2);
    ctx.fillStyle = rgb(withFlash(base, flash));
    ctx.fill();
    ctx.restore();

    shadedOval(ctx, lipX, lipY, 8.3 * scale, 13.6 * scale, base, dark, light, out, tilt, flash, true, 1.9);
    ctx.save();
    ctx.translate(lipX + 1.2 * scale, lipY);
    ctx.rotate(tilt);
    ctx.beginPath();
    ctx.ellipse(0, 0, 4.6 * scale, 8.7 * scale, 0, 0, Math.PI * 2);
    ctx.fillStyle = rgb(withFlash(bore, flash));
    ctx.fill();
    ctx.restore();

    const e1 = tr(2.6, -5.8);
    const e2 = tr(13.2, -5.4);
    cartoonEye(ctx, e2[0], e2[1], 3.8 * scale, 5.2 * scale, 0.9 * scale, 0, [255, 255, 252], [20, 24, 18], out, flash);
    cartoonEye(ctx, e1[0], e1[1], 4.9 * scale, 6.1 * scale, 1.2 * scale, 0, [255, 255, 252], [20, 24, 18], out, flash);

    if (variant === "repeater") {
      const [b0, b1, b2] = [tr(-1, -12.5), tr(10.5, -8.2), tr(17.5, -11.8)];
      drawPolyline(ctx, [b0, b1, b2], rgb(withFlash(out, flash)), 5);
      drawPolyline(ctx, [b0, b1, b2], rgb(withFlash([58, 148, 26], flash)), 2.5);
    }
  }

  function drawPeashooter(ctx, cx, cy, t, flash, variant, kick) {
    const sway = Math.sin(t * 2.6) * 2.8;
    const bob = Math.cos(t * 5.2) * 1.4;
    const [sb, sd, sl, so] = variant === "snow"
      ? [[72, 168, 192], [34, 102, 132], [164, 232, 246], [20, 62, 86]]
      : [[80, 174, 38], [38, 106, 18], [154, 226, 82], [22, 60, 12]];
    leafRosette(ctx, cx - 2, cy + 37, 1.02, flash, sb, sd, sl, so);
    const hx = cx - 5 + sway - 6*kick;
    const hy = cy - 12 + bob - 2*kick;
    const knee = [cx - 10 + sway * 0.4, cy + 16];
    shadedCapsule(ctx, [cx - 2, cy + 34], knee, 5.6, 5.0, sb, sd, sl, so, flash);
    shadedCapsule(ctx, knee, [hx - 2, hy + 15], 5.0, 4.6, sb, sd, sl, so, flash);
    peashooterHead(ctx, hx, hy, 1.0, t, flash, variant);
  }

  function drawThreepeater(ctx, cx, cy, t, flash, kick) {
    const recoil = 5 * kick;
    leafRosette(ctx, cx - 4, cy + 36, 1.04, flash);
    const sb = [80, 174, 38], sd = [38, 106, 18], sl = [154, 226, 82], so = [22, 60, 12];
    const heads = [
      [cx - 5 - recoil + Math.sin(t * 2.5 + 1.1) * 2.4, cy - 28 + Math.cos(t * 4.2) * 1.1, 0.72, -0.14],
      [cx + 6 - recoil + Math.sin(t * 2.7) * 2.6, cy - 6 + Math.cos(t * 4.8) * 1.2, 0.82, 0.0],
      [cx - 4 - recoil + Math.sin(t * 2.4 + 2.3) * 2.4, cy + 16 + Math.cos(t * 4.5 + 1.0) * 1.1, 0.74, 0.12],
    ];
    const root = [cx - 4, cy + 34];
    heads.forEach(([hx, hy, sc], idx) => {
      const ctrl = [cx - 14 + idx * 3, root[1] + (hy - root[1]) * 0.54];
      shadedCapsule(ctx, root, ctrl, 5.0, 4.2, sb, sd, sl, so, flash);
      shadedCapsule(ctx, ctrl, [hx - 3, hy + 12 * sc], 4.2, 3.8 * sc, sb, sd, sl, so, flash);
    });
    heads.forEach(([hx, hy, sc, tilt], idx) => {
      peashooterHead(ctx, hx, hy, sc, t + idx * 0.6, flash, "pea", tilt);
    });
  }

  function drawWallnut(ctx, cx, cy, t, hpRatio, flash) {
    const bob = Math.sin(t * 1.7) * 1.0;
    const bx = cx, by = cy + 7 + bob;
    const base = withFlash([178, 120, 56], flash);
    const dark = withFlash([118, 72, 28], flash);
    const light = withFlash([228, 178, 108], flash);
    const out = withFlash([58, 32, 12], flash);

    const pts = [];
    for (let i = 0; i < 28; i++) {
      const a = (2 * Math.PI * i) / 28;
      const ca = Math.cos(a), sa = Math.sin(a);
      const taper = sa < 0 ? 0.87 : 1 + 0.09 * sa;
      const bump = 1 + 0.03 * Math.cos(3 * a) + 0.02 * Math.sin(5 * a);
      let x = bx + ca * 29.5 * taper * bump;
      let y = by + sa * 34.5 * bump;
      if (hpRatio < 0.33 && a > Math.PI*2 - 1.05 && a < Math.PI*2 - 0.25) { x -= 6.5; y += 4.5; }
      pts.push([x, y]);
    }
    const g = ctx.createRadialGradient(bx - 10, by - 14, 4, bx, by, 38);
    g.addColorStop(0, rgb(light));
    g.addColorStop(0.55, rgb(base));
    g.addColorStop(1, rgb(dark));
    drawPoly(ctx, pts, g, rgb(out), 2.3);

    drawPolyline(ctx, [[bx - 16, by - 22], [bx - 20, by - 4], [bx - 17, by + 18]], rgb(dark), 1.5);
    drawPolyline(ctx, [[bx + 17, by - 19], [bx + 20, by - 2], [bx + 16, by + 19]], rgb(dark), 1.5);

    if (hpRatio < 0.66) {
      drawPolyline(ctx, [[bx - 23, by - 16], [bx - 14, by - 8], [bx - 19, by + 3]], rgb(out), 2.2);
    }
    if (hpRatio < 0.33) {
      drawPolyline(ctx, [[bx + 14, by - 15], [bx + 9, by - 4], [bx + 15, by + 8]], rgb(out), 2.2);
      drawPolyline(ctx, [[bx - 8, by + 28], [bx - 2, by + 18], [bx + 5, by + 23]], rgb(out), 2.0);
    }
    cartoonEye(ctx, bx - 8.5, by - 5.0, 7.2, 8.2, 1.4, 0.4, [255, 255, 252], [20, 24, 18], out, flash);
    cartoonEye(ctx, bx + 8.8, by - 4.0, 5.6, 6.6, 0.8, 0.4, [255, 255, 252], [20, 24, 18], out, flash);

    if (hpRatio >= 0.66) {
      drawPolyline(ctx, [[bx - 7, by + 11], [bx - 2, by + 14.5], [bx + 3, by + 14.5], [bx + 8, by + 11]], rgb(out), 2.3);
    } else if (hpRatio >= 0.33) {
      drawLine(ctx, bx - 7, by + 13, bx + 7, by + 12, rgb(out), 2.3);
    } else {
      drawPolyline(ctx, [[bx - 8, by + 15], [bx - 3, by + 12], [bx + 2, by + 15], [bx + 7, by + 12.5]], rgb(out), 2.3);
    }
  }

  function drawCherryBomb(ctx, cx, cy, t, flash) {
    const pulse = 1 + 0.06 * Math.sin(t * 14);
    const lx = cx - 16, ly = cy + 15;
    const rx = cx + 17, ry = cy + 18;
    const top = [cx + 1, cy - 30];
    plumpLeaf(ctx, top[0] + 1, top[1] + 2, -0.35, 22, 10.5, [84, 178, 42], [42, 112, 20], [156, 228, 84], [22, 62, 12], flash, 0.18);
    shadedCapsule(ctx, [lx + 2, ly - 17 * pulse], top, 3.2, 3.6, [86, 178, 40], [38, 104, 18], [156, 228, 82], [22, 58, 10], flash);
    shadedCapsule(ctx, [rx - 2, ry - 15 * pulse], top, 3.0, 3.4, [86, 178, 40], [38, 104, 18], [156, 228, 82], [22, 58, 10], flash);

    const drawBerry = (bx, by, rad, big) => {
      shadedOval(ctx, bx, by, rad, rad * 0.96, [224, 34, 42], [136, 14, 22], [255, 104, 100], [68, 8, 14], 0, flash, true, 2.1);
      cartoonEye(ctx, bx - (big ? 6.5 : 5.5), by - 3.5, big ? 4.4 : 4.6, big ? 4.8 : 5.2, big ? 1 : -0.6, 0.3, [255, 246, 186], [20, 14, 12], [64, 10, 14], flash);
      cartoonEye(ctx, bx + (big ? 6.5 : 5.8), by - 3.2, big ? 4.8 : 3.4, big ? 5.2 : 3.8, -0.5, 0.3, [255, 246, 186], [20, 14, 12], [64, 10, 14], flash);
      drawLine(ctx, bx - (big ? 13 : 10), by - 11, bx - 2, by - 6, "rgb(54,8,12)", 2.8);
      drawLine(ctx, bx + (big ? 13 : 10), by - 11, bx + 2, by - 6, "rgb(54,8,12)", 2.8);
      const mw = big ? 10 : 8;
      drawPoly(ctx, [[bx - mw, by + 6], [bx + mw, by + 5], [bx + mw - 2, by + 13], [bx - mw + 2, by + 13]], "rgb(58,8,12)");
      ctx.fillStyle = "#fff";
      for (let gx = -mw + 4; gx <= mw - 4; gx += 4) ctx.fillRect(bx + gx - 1.4, by + 6.5, 2.6, 4.8);
    };
    drawBerry(rx, ry, 19.2 * pulse, false);
    drawBerry(lx, ly, 22.0 * pulse, true);
  }

  function drawDirtMound(ctx, cx, cy, scale, flash) {
    for (const [dx, dy, rx, ry] of [[-19, 3, 13, 8], [18, 3, 13, 8], [-9, 0, 14, 9.5], [9, 0, 14, 9.5], [0, 4, 16, 9]]) {
      shadedOval(ctx, cx + dx * scale, cy + dy * scale, rx * scale, ry * scale,
        [134, 90, 48], [84, 52, 26], [178, 130, 78], [48, 28, 14], 0, flash, false, 1.6);
    }
  }

  function drawPotatoMine(ctx, cx, cy, t, flash, arm) {
    if (arm < 1) {
      drawDirtMound(ctx, cx, cy + 32, 1.06, flash);
      const topY = cy + 12 - arm * 8;
      shadedCapsule(ctx, [cx, cy + 28], [cx, topY], 2.8, 2.2, [142, 148, 156], [78, 84, 92], [218, 224, 232], [38, 40, 46], flash);
      const pulse = 0.5 + 0.5 * Math.sin(t * (3 + arm * 8));
      shadedOval(ctx, cx, topY - 3, 5.2, 5.2, mix([138, 46, 38], [255, 164, 72], pulse), [96, 26, 22], [255, 224, 150], [48, 16, 14], 0, flash, true, 1.5);
      return;
    }
    const px = cx, py = cy + 15 + Math.sin(t * 3.4) * 1.1;
    const antTop = [px, py - 37];
    shadedCapsule(ctx, [px, py - 18], antTop, 2.8, 2.2, [150, 156, 164], [82, 86, 94], [224, 228, 236], [38, 42, 48], flash);
    const blink = Math.sin(t * 10) > -0.15;
    if (blink) {
      ctx.beginPath();
      ctx.arc(antTop[0], antTop[1] - 4, 13, 0, Math.PI * 2);
      ctx.fillStyle = "rgba(255,64,54,0.36)";
      ctx.fill();
    }
    shadedOval(ctx, antTop[0], antTop[1] - 4, 6.4, 6.4, blink ? [250, 52, 42] : [150, 32, 30], [136, 18, 20], [255, 196, 180], [58, 12, 14], 0, flash, true, 1.6);
    shadedOval(ctx, px, py, 26.5, 21.5, [196, 146, 84], [132, 90, 44], [238, 198, 134], [62, 38, 16], 0, flash, true, 2.1);
    cartoonEye(ctx, px - 9.5, py - 3.5, 4.8, 5.2, 1.0, 0.3, [255, 255, 252], [20, 24, 18], [56, 34, 14], flash);
    cartoonEye(ctx, px + 9.5, py - 3.5, 4.8, 5.2, -1.0, 0.3, [255, 255, 252], [20, 24, 18], [56, 34, 14], flash);
    drawLine(ctx, px - 15, py - 10, px - 4, py - 7, "rgb(56,34,14)", 2.5);
    drawLine(ctx, px + 15, py - 10, px + 4, py - 7, "rgb(56,34,14)", 2.5);
    drawPolyline(ctx, [[px - 9, py + 6], [px, py + 4.5], [px + 9, py + 6]], "rgb(56,34,14)", 2.2);
    for (const tx of [-3.6, 3.2]) {
      fillRR(ctx, px + tx - 2.8, py + 5.2, 5.6, 7.2, 2, "#fff", "rgb(56,34,14)", 1.6);
    }
    drawDirtMound(ctx, cx, cy + 40, 1.04, flash);
  }

  function drawChomper(ctx, cx, cy, t, flash, chew) {
    leafRosette(ctx, cx - 5, cy + 35, 1.05, flash, [66, 158, 34], [30, 92, 16], [142, 218, 72], [18, 52, 10]);
    const sway = Math.sin(t * (chew > 0 ? 2.2 : 3.0)) * 2.2;
    const p0 = [cx - 6, cy + 34], p1 = [cx - 19, cy + 16], p2 = [cx - 7, cy - 6 + sway];
    shadedCapsule(ctx, p0, p1, 6.5, 5.8, [72, 166, 36], [34, 98, 16], [148, 222, 76], [20, 56, 10], flash);
    shadedCapsule(ctx, p1, p2, 5.8, 5.6, [78, 172, 40], [36, 102, 18], [154, 226, 80], [20, 56, 10], flash);

    const hx = p2[0] + 5, hy = p2[1] - 4;
    for (const sa of [-2.5, -2.95, 2.75]) {
      drawPoly(ctx, [[hx - 8, hy - 7], [hx + Math.cos(sa) * 28, hy + Math.sin(sa) * 24], [hx - 8, hy + 5]],
        rgb(withFlash([96, 38, 146], flash)), "rgb(38,14,62)", 1.8);
    }
    for (const la of [-2.3, 2.35, 3.05]) {
      plumpLeaf(ctx, hx - 8, hy + 2, la, 19, 9.5, [74, 168, 38], [34, 98, 16], [150, 224, 78], [20, 56, 10], flash);
    }
    const pBase = [138, 62, 202], pDark = [82, 30, 132], pLight = [198, 134, 248], pOut = [40, 14, 66];
    const open = chew > 0 ? (0.05 + 0.05 * Math.abs(Math.sin(t * 7.8))) : (0.52 + 0.09 * Math.sin(t * 3.1));

    const upTip = [hx + Math.cos(-open - 0.15) * 32, hy + Math.sin(-open - 0.15) * 30];
    const loTip = [hx + Math.cos(open + 0.10) * 31, hy + Math.sin(open + 0.10) * 29];
    if (chew <= 0) {
      drawPoly(ctx, [[hx - 2, hy], upTip, loTip], rgb(withFlash([118, 20, 46], flash)));
      const tw = Math.sin(t * 5) * 3;
      drawPolyline(ctx, [[hx + 3, hy + 2], [hx + 16, hy + 3 + tw * 0.5], [hx + 27, hy + tw]], "rgb(112,22,46)", 7);
      drawPolyline(ctx, [[hx + 3, hy + 2], [hx + 16, hy + 3 + tw * 0.5], [hx + 27, hy + tw]], rgb(withFlash([238, 106, 138], flash)), 4);
    }

    // 统一外轮廓 + 无缝紫球瓣
    const loCx = hx + 8, loCy = hy + 6 + open * 10, loAng = open * 0.75;
    const upCx = hx + 7, upCy = hy - 6 - open * 10, upAng = -open * 0.85;
    const drawOutlineOval = (x, y, rx, ry, ang) => {
      ctx.save(); ctx.translate(x, y); ctx.rotate(ang);
      ctx.beginPath(); ctx.ellipse(0, 0, rx + 2.2, ry + 2.2, 0, 0, Math.PI * 2);
      ctx.fillStyle = rgb(withFlash(pOut, flash)); ctx.fill(); ctx.restore();
    };
    drawOutlineOval(loCx, loCy, 22, 13.5, loAng);
    drawOutlineOval(upCx, upCy, 23.5, 15.0, upAng);
    drawOutlineOval(hx - 3, hy, 16.5, 17.5, 0);

    shadedOval(ctx, loCx, loCy, 22, 13.5, pBase, pDark, pLight, pOut, loAng, flash, true, 0);
    shadedOval(ctx, upCx, upCy, 23.5, 15.0, pBase, pDark, pLight, pOut, upAng, flash, true, 0);
    shadedOval(ctx, hx - 3, hy, 16.5, 17.5, pBase, pDark, pLight, pOut, 0, flash, false, 0);

    for (const [sx, sy, sr] of [[-7, -6, 3.3], [3, -12 - open * 7, 2.8], [-5, 7, 2.7], [7, 10 + open * 6, 2.5]]) {
      ctx.beginPath();
      ctx.arc(hx + sx, hy + sy, sr, 0, Math.PI * 2);
      ctx.fillStyle = rgb(withFlash([76, 24, 120], flash));
      ctx.fill();
    }
    for (let i = 0; i < 4; i++) {
      const k = (i + 0.7) / 4.4;
      const ux = hx + 2 + k * 25, uy = hy - 2 - open * (6 + k * 15);
      drawPoly(ctx, [[ux - 3.2, uy], [ux + 3.2, uy - 1], [ux + 0.6, uy + 7.5]], "#fff", rgb(pOut), 1.4);
      const lx = hx + 4 + k * 23, ly = hy + 2 + open * (6 + k * 14);
      drawPoly(ctx, [[lx - 3.0, ly], [lx + 3.0, ly + 1], [lx + 0.5, ly - 7.0]], "#fff", rgb(pOut), 1.4);
    }
  }

  function drawJalapeno(ctx, cx, cy, t, flash) {
    const pulse = 1 + 0.05 * Math.sin(t * 16);
    const bx = cx + 2, by = cy + 4;
    const out = withFlash([68, 10, 12], flash);
    const dark = withFlash([144, 16, 18], flash);
    const base = withFlash([224, 32, 24], flash);
    const light = withFlash([255, 116, 66], flash);

    const left = [], right = [];
    for (let i = 0; i <= 18; i++) {
      const u = i / 18;
      const sx = bx + 2 - Math.pow(u, 2.3) * 23;
      const sy = by - 25 * pulse + u * 64 * pulse;
      const rad = u < 0.16
        ? (0.55 + 0.45 * Math.sin((u / 0.16) * Math.PI * 0.5)) * 19.8 * pulse
        : Math.pow(Math.max(0.01, 1 - (u - 0.16) / 0.88), 0.85) * 19.8 * pulse;
      const ang = 0.55 * Math.pow(u, 1.5);
      const nx = -Math.cos(ang), ny = -Math.sin(ang);
      left.push([sx + nx * rad, sy + ny * rad]);
      right.push([sx - nx * rad, sy - ny * rad]);
    }
    const pts = [[bx + 2, by - 28.5 * pulse]].concat(right, left.reverse());
    const g = ctx.createLinearGradient(bx - 20, by - 10, bx + 20, by + 10);
    g.addColorStop(0, rgb(light));
    g.addColorStop(0.45, rgb(base));
    g.addColorStop(1, rgb(dark));
    drawPoly(ctx, pts, g, rgb(out), 2.3);
    drawPolyline(ctx, [[bx - 10, by - 17], [bx - 11, by - 2], [bx - 13, by + 13], [bx - 17, by + 25]],
      rgb(mix(light, [255, 255, 255], 0.6)), 3.0);

    const capY = by - 31 * pulse;
    shadedCapsule(ctx, [bx + 1, capY], [bx + 9, capY - 14], 3.8, 2.8, [82, 174, 38], [36, 102, 16], [154, 226, 80], [20, 56, 10], flash);
    for (const ang of [2.35, 1.85, 1.55, 1.25, 0.80]) {
      plumpLeaf(ctx, bx + 1, capY + 2, ang, 13, 6.8, [84, 178, 42], [42, 112, 20], [156, 228, 84], [22, 62, 12], flash, 0.05);
    }
    cartoonEye(ctx, bx - 7.5, by - 11, 6.2, 6.8, 1.0, 0.4, [255, 246, 190], [24, 14, 12], out, flash);
    cartoonEye(ctx, bx + 7.5, by - 10.5, 5.0, 5.6, -0.8, 0.4, [255, 246, 190], [24, 14, 12], out, flash);
    drawLine(ctx, bx - 15, by - 19, bx - 2, by - 14, rgb(out), 3.2);
    drawLine(ctx, bx + 14, by - 18, bx + 2, by - 14, rgb(out), 3.2);
    drawPoly(ctx, [[bx - 11, by + 2], [bx + 11, by + 1], [bx + 8, by + 14], [bx - 9, by + 14]], rgb(out));
    drawPoly(ctx, [[bx - 8, by + 4], [bx + 8, by + 4], [bx + 6, by + 12], [bx - 6, by + 12]], "rgb(255,164,34)");
    for (const tx of [-6, -1, 4]) {
      drawPoly(ctx, [[bx + tx - 2, by + 2.5], [bx + tx + 2, by + 2.5], [bx + tx, by + 7]], "#fff");
    }
  }

  function drawLilyPad(ctx, cx, cy, t, flash) {
    const bob = Math.sin(t * 1.9) * 1.4;
    const px = cx, py = cy + 24 + bob;
    const rx = 38, ry = 21;
    for (let i = 0; i < 2; i++) {
      const k = (t * 0.4 + i * 0.5) % 1;
      const rw = rx + 3 + k * 8, rh = ry + 2 + k * 4;
      ctx.beginPath(); ctx.ellipse(px, py + 1, rw, rh, 0, 0, Math.PI * 2);
      ctx.strokeStyle = "rgb(196,236,252)"; ctx.lineWidth = 1 + i; ctx.stroke();
    }
    shadedOval(ctx, px, py, rx, ry, [88, 178, 66], [42, 118, 40], [160, 228, 102], [20, 68, 28], 0, flash, false, 2.2);
    drawPoly(ctx, [[px - 4, py + 2], [px + 37, py - 8], [px + 36, py + 4]], "rgb(34,98,52)");
    drawPolyline(ctx, [[px - 4, py + 2], [px + 37, py - 8]], "rgb(22,70,30)", 1.8);
    drawPolyline(ctx, [[px - 4, py + 2], [px + 36, py + 4]], "rgb(22,70,30)", 1.8);
    for (const ang of [-1.95, -1.25, -0.62, 0.1, 0.72, 1.4, 2.1, 2.75]) {
      drawLine(ctx, px - 3, py + 1, px - 3 + Math.cos(ang) * (rx - 8), py + Math.sin(ang) * (ry - 4), "rgb(176,236,124)", 1.4);
    }
    ctx.beginPath(); ctx.arc(px - 3, py + 1, 2.6, 0, Math.PI * 2); ctx.fillStyle = "rgb(206,242,150)"; ctx.fill();
    drawPolyline(ctx, [[px - 24, py - 8], [px - 16, py - 13], [px - 6, py - 15]], "rgb(214,246,176)", 2.2);
    const fx = px - 2, fy = py - ry - 3;
    shadedOval(ctx, fx, fy + 4, 9, 4.5, [246, 150, 186], [190, 86, 128], [255, 214, 232], [120, 42, 78], 0, flash, false, 1.4);
    for (const [ox, ang] of [[-7, -0.55], [0, 0], [7, 0.55]]) {
      shadedOval(ctx, fx + ox, fy - 3 - (ox === 0 ? 1 : 0), 4.6, 7.5, [252, 168, 200], [206, 98, 140], [255, 232, 242], [132, 50, 86], ang, flash, false, 1.2);
    }
    ctx.beginPath(); ctx.arc(fx, fy + 1, 2.6, 0, Math.PI * 2); ctx.fillStyle = "rgb(255,226,128)"; ctx.fill();
  }

  function drawAquatic(ctx, kind, x, y, t, flash) {
    y += Math.sin(t * 3) * 2;
    drawWaterWake(ctx, x, y + 27, 35, 8);
    for (const side of [-1, 1]) {
      shadedOval(ctx, x + side * 15, y + 17, 20, 9, [49,196,139], [14,99,95], [144,247,161], [13,62,69], side * -0.45, flash);
    }
    const reed = kind === "sparkreed";
    if (reed) {
      drawLine(ctx, x, y + 24, x, y - 12, "#1e7861", 9);
      drawPoly(ctx, [[x+7,y-43],[x-11,y-25],[x,y-25],[x-4,y-13],[x+13,y-32],[x+4,y-32]], "#ffe756");
      shadedOval(ctx, x, y - 6, 18, 17, [67,211,241], [27,109,183], [187,255,255], [14,68,98], 0, flash);
    } else {
      for (const i of [-2,2,-1,1,0]) {
        shadedOval(ctx, x + i * 10, y - 6 + i * i * 3, 12, 24, [200,147,246], [104,66,166], [255,227,252], [69,44,114], i * 0.36, flash);
      }
      shadedOval(ctx, x, y + 12, 25, 14, [255,193,150], [179,90,100], [255,241,201], [89,52,97], 0, flash);
    }
    for (const side of [-1,1]) {
      const ey = y + (reed ? -5 : 11);
      for (const [dx, dy, r, color] of [[0,0,3.6,"#1c1e43"], [1,-1,1.3,"white"]]) {
        ctx.beginPath(); ctx.arc(x + side * 7 + dx, ey + dy, r, 0, Math.PI * 2);
        ctx.fillStyle = color; ctx.fill();
      }
    }
  }

  const gardenColors = {
    moonbud: [255, 228, 149],
    stardust: [163, 244, 237],
    dreambell: [199, 157, 255],
    glowlamp: [255, 176, 93],
    duskfern: [125, 199, 252],
    watchvine: [128, 208, 152],
    firefly: [222, 246, 115],
    eclipse: [242, 133, 175],
    starfall: [142, 156, 255],
    clover: [139, 200, 71],
    twin: [146, 175, 247],
    medic: [255, 229, 135],
    gust: [126, 227, 204],
    flurry: [244, 119, 156],
    drum: [255, 149, 88],
    scout: [255, 199, 76],
    ivy: [135, 191, 101],
    velvet: [170, 223, 255],
    comet: [250, 105, 74],
    acid: [211, 232, 81],
    quake: [189, 151, 123],
    lance: [190, 153, 244],
    hive: [255, 172, 41],
    blade: [79, 212, 171],
    moss: [117, 155, 178],
    bubble: [101, 221, 243],
    whirl: [99, 145, 235],
    coral: [255, 135, 120],
    anchor: [151, 162, 234],
    "needle": [101, 205, 100], "briar": [223, 102, 125], "frostbell": [102, 218, 250], "ember": [255, 128, 54], "prism": [176, 136, 253], "siphon": [237, 66, 113], "fan": [36, 200, 149], "hammer": [242, 182, 55], "tide": [33, 188, 217], "pearl": [239, 162, 244]};

  const beam = drawLine;
  function ring(ctx, x, y, w, h, tint, width) {
    ctx.beginPath();
    ctx.ellipse(x,y,w,h,0,0,Math.PI*2);
    ctx.strokeStyle = tint;
    ctx.lineWidth = width;
    ctx.stroke();
  }
  function orb(ctx, x, y, r, tint) {
    ctx.beginPath();
    ctx.arc(x,y,r,0,Math.PI*2);
    ctx.strokeStyle = "#1f2b41"; ctx.lineWidth = 2; ctx.stroke();
    ctx.fillStyle = tint; ctx.fill();
    if (r >= 5) {
      ctx.beginPath(); ctx.arc(x-r*0.28,y-r*0.32,r*0.27,0,Math.PI*2);
      ctx.fillStyle = "white"; ctx.fill();
    }
  }
  function spark(ctx, x, y, r, angle, tint) {
    const points = [];
    for (let i=0; i<10; i++) {
      const size = i%2 === 0 ? r : r*0.45, a = angle + Math.PI*i/5;
      points.push([x+size*Math.cos(a), y+size*Math.sin(a)]);
    }
    drawPoly(ctx, points, tint, "#262a4d", 1);
  }

  function drawFlight(ctx, kind, start, end, t) {
    const color = rgb(gardenColors[kind]), gold = "#ffd15d", ink = "#281f47", white = "white";
    let a, angle, dx, dy, x, y;
    x = start[0] + (end[0]-start[0])*t;
    y = start[1] + (end[1]-start[1])*t;
    angle = Math.atan2(end[1]-start[1], end[0]-start[0]);
    if (kind === "starfall") {
      // Fixed impact warning, then a falling star.
      ring(ctx, end[0], end[1]+24, 60, 13, color, 2);
      ring(ctx, end[0], end[1]+24, 58*(1-t)+2, 8, white, 1);
      x = end[0]+34*(1-t*t);
      y = end[1]-132*(1-t*t);
      beam(ctx, x+7, y-35, x, y, color, 8);
      spark(ctx, x, y, 13, 4*t, gold);
      return;
    }
    if (kind === "eclipse") {
      // A dark core and three pulses travelling back from the victim.
      ring(ctx, end[0], end[1], 30-12*t, 34-14*t, color, 3);
      beam(ctx, start[0], start[1], end[0], end[1], ink, 6);
      beam(ctx, start[0], start[1], end[0], end[1], color, 2);
      orb(ctx, start[0]+end[0]-x, start[1]+end[1]-y, 7, color);
      return;
    }
    if (["pearl", "ember", "hammer", "comet", "medic", "acid"].includes(kind)) {
      y -= 4*t*(1-t)*Math.min(90, 24+Math.abs(end[0]-start[0])*0.13);
    }
    if (["firefly", "hive", "stardust", "twin"].includes(kind)) {
      y -= 17*Math.sin(Math.PI*t);
    }
    if (kind === "firefly" || kind === "hive") {
      for (const s of [-1, 1]) {
        orb(ctx, x-3, y+s*(6+3*Math.sin(t*25)), 5, white);
      }
      orb(ctx, x, y, 8, color);
      orb(ctx, x+3, y-1, 3, ink);
      beam(ctx, x-8, y, x-16, y+4, gold, 3);
    } else if (["stardust", "frostbell", "velvet"].includes(kind)) {
      spark(ctx, x, y, 11, t*10, color);
      spark(ctx, x, y, 6, t*10+0.5, white);
    } else if (["needle", "coral", "fan"].includes(kind)) {
      dx = Math.cos(angle);
      dy = Math.sin(angle);
      beam(ctx, x-22*dx, y-22*dy, x, y, ink, 7);
      beam(ctx, x-21*dx, y-21*dy, x, y, color, 4);
      for (const s of [-1, 1]) {
        beam(ctx, x-8*dx-s*6*dy, y-8*dy+s*6*dx, x, y, white, 3);
      }
    } else if (kind === "hammer") {
      a = t*8;
      beam(ctx, x, y, x+18*Math.sin(a), y+18*Math.cos(a), ink, 6);
      beam(ctx, x+11*Math.cos(a), y-11*Math.sin(a), x-11*Math.cos(a), y+11*Math.sin(a), gold, 13);
      orb(ctx, x, y, 5, color);
    } else if (kind === "bubble" || kind === "pearl") {
      ring(ctx, x, y, 13, 13, color, 3);
      orb(ctx, x-5, y-5, 3, white);
      if (kind === "pearl") {
        orb(ctx, x, y, 9, "#f9ddff");
      } else {
        ring(ctx, x-14, y+9, 5, 5, color, 2);
      }
    } else if (kind === "ember" || kind === "comet") {
      for (const i of [3, 2, 1]) {
        orb(ctx, x-i*8, y-i*3, 10-i*2, color);
      }
      orb(ctx, x, y, 11, gold);
    } else if (kind === "twin") {
      orb(ctx, x, y, 11, color);
      orb(ctx, x+4, y-3, 8, ink);
    } else {
      orb(ctx, x, y, 8, color);
      if (kind === "medic") {
        beam(ctx, x-5, y, x+5, y, ink, 3);
        beam(ctx, x, y-5, x, y+5, ink, 3);
      } else if (kind === "acid") {
        orb(ctx, x-7, y-10, 4, color);
      } else {
        spark(ctx, x-7, y-6, 5, t*8, gold);
      }
    }
  }

  function drawCast(ctx, kind, start, ends, t, returning, boosted) {
    const color = rgb(gardenColors[kind]), gold = "#ffd15d", ink = "#281f47", white = "white";
    let a, bend, mid, progress, r, reach, tx, ty, u, v, x, y;
    x = start[0];
    y = start[1];
    tx = ends[0][0];
    ty = ends[0][1];
    if (kind === "duskfern") {
      reach = boosted ? SCREEN_W-x-12 : Math.min(SCREEN_W-x-12, CELL_W*4);
      for (let i = 0; i < 13; i++) {
        u = x-32+(reach+6)*(i+t)/13;
        v = y+29+9*Math.sin(3*i+6*t);
        ring(ctx, u, v, 17+12*t, 7+t*5, color, 2);
        orb(ctx, u+6, v-15-13*t, 2, white);
      }
      return;
    }
    if (["glowlamp", "quake", "dreambell", "drum"].includes(kind)) {
      if (kind === "glowlamp" || kind === "quake") {
        tx = x;
        ty = y;
      }
      r = 14+109*t;
      ring(ctx, tx, ty+8, r, r*0.84, color, 4);
      ring(ctx, tx, ty+8, r*0.72, r*0.6, white, 2);
      if (kind === "dreambell") {
        for (let i = 0; i < 3; i++) {
          spark(ctx, tx+23*i-20, ty-17-28*t, 7, t+i, color);
        }
      } else if (kind === "glowlamp") {
        for (let i = 0; i < 8; i++) {
          a = i*Math.PI/4;
          beam(ctx, x+r*Math.cos(a), y+r*Math.sin(a), x+0.48*r*Math.cos(a), y+0.48*r*Math.sin(a), gold, 3);
        }
      }
      return;
    }
    if (kind === "prism") {
      for (const s of [-1, 0, 1]) {
        beam(ctx, x, y, SCREEN_W-6, y+s*9, color, 4);
      }
      beam(ctx, x, y, SCREEN_W-6, y, white, 2);
      return;
    }
    if (kind === "blade") {
      progress = returning ? 1-t : t;
      tx = x+(ends[ends.length-1][0]-x)*progress;
      spark(ctx, tx, y, 17, 13*t, color);
      ring(ctx, tx, y, 20, 10, white, 2);
      return;
    }
    for (const end of ends) {
      tx = end[0];
      ty = end[1];
      if (kind === "watchvine" || kind === "anchor") {
        bend = y-36*Math.sin(t*Math.PI);
        mid = (x+tx)/2;
        beam(ctx, x, y, mid, bend, ink, 11);
        beam(ctx, mid, bend, tx, ty, ink, 11);
        beam(ctx, x, y, mid, bend, color, 7);
        beam(ctx, mid, bend, tx, ty, color, 7);
        spark(ctx, tx, ty, 15, t*6, gold);
      } else if (kind === "briar" || kind === "ivy" || kind === "moss") {
        for (const i of [-1, 0, 1]) {
          beam(ctx, tx+i*9, ty+42, tx+i*14, ty+12+17*t, color, 6);
        }
        ring(ctx, tx, ty+40, 30*t+9, 8, color, 2);
      } else if (kind === "whirl" || kind === "tide") {
        for (let i = 0; i < 3; i++) {
          ring(ctx, tx+7*Math.sin(5*t+i), ty+12+i*9, 35-7*i, 9, color, 3);
        }
        for (const s of [-1, 1]) {
          orb(ctx, tx+s*27*Math.sin(7*t), ty-12*t, 5, white);
        }
      } else if (kind === "gust") {
        for (const i of [-1, 0, 1]) {
          ring(ctx, tx-20+45*t, ty+i*11, 25-Math.abs(i)*9, 6, color, 2);
        }
      } else if (kind === "scout") {
        ring(ctx, tx, ty, 22, 22, color, 3);
        beam(ctx, tx-29, ty, tx+29, ty, white, 2);
        beam(ctx, tx, ty-29, tx, ty+29, white, 2);
      } else if (kind === "siphon") {
        for (let i = 0; i < 3; i++) {
          u = (t+i/3)%1;
          orb(ctx, tx+(x-tx)*u, ty+(y-ty)*u-17*Math.sin(u*Math.PI), 6, color);
        }
      } else if (kind === "lance") {
        beam(ctx, x, y, tx, ty, color, 6);
        beam(ctx, x, y-2, tx, ty-2, white, 2);
        spark(ctx, tx, ty, 13, t, gold);
      }
    }
  }

  function drawGarden(ctx, kind, x, y, t, flash) {
    const color = gardenColors[kind], ink = [38,44,64], leaf = [76,179,70], gold = [255,207,79];
    const white = [255,255,255];
    const water = ["tide", "pearl", "bubble", "whirl", "coral", "anchor"].includes(kind);
    y += 2 * Math.sin(3*t);
    if (water) drawWaterWake(ctx, x, y+32, 39, 8);
    function oval(dx, dy, w, h, base = color, angle = 0) {
      const dark = mix(base, [22,26,73], 0.48), light = base.map(c => Math.min(255,c+70));
      shadedOval(ctx, x+dx, y+dy, w, h, base, dark, light, ink, angle, flash, Math.min(w,h) >= 8, 1.9);
    }
    function shard(dx, dy, w, h, base) {
      const a = x+dx, b = y+dy;
      const top = [a,b-h], right = [a+w,b], bottom = [a,b+h], left = [a-w,b];
      const center = [a-w*0.16, b+h*0.12];
      drawPoly(ctx, [top,right,bottom,left], rgb(mix(base,ink,0.37)));
      drawPoly(ctx, [top,right,center,bottom,left], rgb(base));
      drawPoly(ctx, [top,center,left], rgb(mix(base,white,0.85)));
      drawPoly(ctx, [top,right,bottom,left], null, rgb(ink), 1.6);
    }
    function line(ax, ay, bx, by, tint, width) {
      drawLine(ctx, x+ax, y+ay, x+bx, y+by, rgb(tint), width);
    }
    function dot(dx, dy, r, tint) {
      ctx.beginPath();
      ctx.arc(x+dx, y+dy, r, 0, Math.PI*2);
      ctx.fillStyle = rgb(tint);
      ctx.fill();
    }
    function frond(ax, ay, bx, by, width, tint, bend = 0) {
      plumpLeaf(ctx, x+ax, y+ay, Math.atan2(by-ay,bx-ax), Math.hypot(bx-ax,by-ay), width,
        tint, mix(tint,[15,38,72],0.45), mix(tint,[255,255,179],0.5), mix(tint,[17,24,53],0.8), flash, bend);
    }
    function face(dx, dy, gap, mood) {
      for (const s of [-1, 1]) {
        const u = dx + gap*s;
        if (mood === "sleep" || Math.sin(t*3) < -0.988) {
          line(u-3, dy, u, dy+2, ink, 2.3);
          line(u, dy+2, u+3, dy, ink, 2.3);
        } else {
          dot(u, dy, 4.2, ink);
          dot(u+0.5, dy+1.6, 2.0, [64, 89, 128]);
          dot(u-1.1, dy-1.4, 1.6, white);
          if (mood === "sharp") {
            line(u-s*3.7, dy-2.2, u+s*4.4, dy-6.2, ink, 2.6);
          }
        }
        if (mood === "happy" || mood === "sleep") {
          line(u+2*s, dy+5, u+5*s, dy+4, [245, 132, 141], 2.6);
        }
      }
      if (mood === "happy" || mood === "sleep") {
        line(dx-3, dy+5, dx, dy+7, ink, 1.8);
        line(dx, dy+7, dx+3, dy+5, ink, 1.8);
      }
    }
    function bud(ax, ay, radius, tint) {
      dot(ax, ay, radius+1.3, ink);
      dot(ax, ay, radius, tint);
      dot(ax-radius*0.28, ay-radius*0.35, radius*0.33, white);
    }
    const sea = [29, 186, 165];
    const jade = [34, 161, 102];
    const frost = [135, 238, 255];
    const orchid = [154, 110, 244];
    const wave = Math.sin(3*t);
    if (kind === "moonbud") {
      for (const s of [-1, 1]) {
        frond(0, 33, 40*s, 10, 23, sea, s*0.35);
        frond(0, 28, 30*s, -23+wave*3, 28, orchid, s*0.37);
      }
      oval(0, 13, 23, 18, [189, 159, 254]);
      face(0, 12, 8, "sleep");
      const moon = -22+wave*3;
      oval(-2, moon, 21, 21, gold);
      oval(5, moon-5, 16, 16, [64, 61, 142]);
      shard(8, moon-5, 6, 11, color);
      for (const s of [-1, 1]) {
        shard(31*s, -18+s*wave*4, 4, 7, white);
        frond(0, 35, 32*s, 27, 13, [121, 119, 246], s*0.2);
      }
      return;
    } else if (kind === "stardust") {
      for (const s of [-1, 1]) {
        frond(0, 33, 34*s, -3, 18, sea, s*0.3);
        frond(0, 34, 36*s, 18, 18, jade);
      }
      oval(0, 15, 20, 16, [62, 199, 187]);
      for (let i = 0; i < 5; i++) {
        const a = i*(2*Math.PI)/5 + 0.5*wave;
        frond(0, -12, 37*Math.sin(a), -12-37*Math.cos(a), 21, color, 0.23);
        bud(28*Math.sin(a), -12-28*Math.cos(a), 3.7, gold);
      }
      oval(0, -12, 16, 15, gold);
      face(0, -11, 6, "sharp");
      shard(0, 17, 6, 10, gold);
      return;
    } else if (kind === "dreambell") {
      oval(-3, 1, 5, 35, sea, -0.16);
      for (const s of [-1, 1]) {
        frond(0, 35, 36*s, 8, 21, sea, s*0.37);
        frond(0, -38, 29*s, -21, 12, jade, -s*0.32);
        const swing = s*(22+3*wave);
        oval(swing, -10, 16, 19, orchid, s*0.15);
        oval(swing, 3, 20, 7, color);
        oval(swing, 6, 15, 4, [65, 37, 112]);
        bud(swing+4*wave, 10, 5.6, gold);
        face(swing, -10, 6, "sleep");
      }
      shard(0, -35, 7, 11, gold);
      return;
    } else if (kind === "glowlamp") {
      for (const s of [-1, 1]) {
        frond(0, 29, 34*s, 17, 12, [84, 126, 193]);
      }
      oval(0, 31, 25, 7, [68, 76, 121]);
      oval(0, 19, 9, 14, gold);
      oval(0, -4, 30, 27, [202, 58, 56]);
      for (const s of [-1, 1]) {
        oval(21*s, -4, 6, 22, [246, 131, 45]);
        line(33*s, -21, 38*s, 4+wave*s*4, gold, 1.8);
        shard(38*s, 7+wave*s*4, 5, 9, gold);
      }
      oval(0, -4, 18+2*wave, 26, [255, 231, 123]);
      face(0, -5, 8, "happy");
      oval(0, -35, 7, 10, gold);
      oval(0, -27, 27, 7, [64, 63, 112]);
      oval(0, 20, 21, 6, [67, 72, 114]);
      for (let i = -2; i < 3; i++) {
        dot(i*8, -24, 1.8, gold);
      }
      return;
    } else if (kind === "duskfern") {
      for (let i = 0; i < 5; i++) {
        frond(-13+i*6, 16, -42+10*i, 5-i*12+wave*3, 20, [46, 140+20*i, 186+13*i], -0.4);
      }
      oval(-3, 17, 31, 17, [74, 173, 186]);
      oval(17, 4, 17, 10, color, -0.46);
      oval(31, -2, 9, 14, [98, 154, 214], -0.38);
      oval(34, -3, 5, 9, ink, -0.38);
      face(-7, 15, 9, "sleep");
      for (let i = 0; i < 3; i++) {
        bud(32+4*Math.sin(3*t+i), -18-10*i+3*Math.cos(3*t+i), 3+i, frost);
      }
      return;
    } else if (kind === "watchvine") {
      oval(0, 20, 34, 16, [27, 98, 103]);
      for (const s of [-1, 1]) {
        frond(10*s, 25, 39*s, -26+wave*4, 21, sea, s*0.5);
        oval(31*s, -18, 10, 13, color);
        shard(32*s, -29+3*wave, 8, 16, gold);
        shard(18*s, -12, 6, 13, white);
      }
      oval(0, 4, 24, 23, [35, 72, 103]);
      oval(0, 6, 21, 12, color);
      face(0, 5, 9, "sharp");
      for (const s of [-1, 1]) {
        frond(0, 24, s*31, 21, 12, sea, s*0.3);
      }
      shard(0, -14, 5, 9, gold);
      return;
    } else if (kind === "firefly") {
      for (const s of [-1, 1]) {
        frond(0, 34, s*34, 13, 19, sea, s*0.27);
        oval(s*22, 0, 11, 25, [119, 223, 205], s*(0.7+0.33*Math.sin(6*t)));
        line(6*s, -13, s*12, -29, ink, 3);
        bud(s*12, -29, 3, gold);
      }
      oval(0, 7, 15, 24, [101, 143, 54]);
      oval(0, 18, 14, 12, color);
      oval(0, -6, 17, 15, [159, 216, 98]);
      face(0, -7, 7, "happy");
      for (let i = 0; i < 3; i++) {
        const a = i*(2*Math.PI)/3+2*t;
        bud(32*Math.cos(a), -30+11*Math.sin(a), 4, color);
      }
      return;
    } else if (kind === "eclipse") {
      oval(0, 28, 23, 9, [105, 53, 123]);
      for (let i = 0; i < 10; i++) {
        const a = i*(2*Math.PI)/10 + 0.9*t;
        frond(21*Math.sin(a), -7-21*Math.cos(a), 43*Math.sin(a+0.24), -7-43*Math.cos(a+0.24), 18, [231, 53, 102], 0.33);
      }
      oval(0, -7, 31, 31, [244, 116, 84]);
      oval(3, -10, 27, 27, [45, 27, 87]);
      oval(4, -8, 21, 12+wave*3, color);
      oval(5+3*wave, -8, 7, 11+wave*2, ink);
      shard(5+3*wave, -10, 3, 6, white);
      return;
    } else if (kind === "starfall") {
      for (let i = -2; i < 3; i++) {
        frond(0, 30, i*21, -16+7*i*i, 25, [113, 76, 213], i*0.15);
        shard(i*16, -27+4*i*i+4*Math.sin(t*3+i), 5, 10, frost);
      }
      oval(0, 16, 25, 16, color);
      face(0, 15, 8, "happy");
      shard(0, -24+4*wave, 13, 23, frost);
      shard(0, -24+4*wave, 20, 7, gold);
      bud(0, -24+4*wave, 6, white);
      return;
    }
    if (water) {
      oval(0, 25, 35, 9, [25, 117, 135]);
      for (const s of [-1, 1]) {
        frond(0, 31, 41*s, 12+wave*3, 18, sea, s*0.41);
        bud(35*s, 16+wave*s*4, 3, frost);
      }
    } else if (["briar", "quake", "moss", "hammer"].includes(kind)) {
      for (const s of [-1, 1]) {
        frond(0, 33, 42*s, 12, 21, jade, s*0.32);
        oval(15*s, 30, 16, 9, [124, 76, 45], -s*0.16);
      }
    } else {
      const cold = ["velvet", "frostbell", "prism", "twin"].includes(kind);
      const stem = cold ? sea : jade;
      const tip = cold ? frost : [132, 211, 54];
      oval(0, 15, 6, 21, stem);
      for (const s of [-1, 1]) {
        frond(0, 33, s*32, 1+s*wave*4, 17, stem, s*0.32);
        frond(0, 37, s*39, 21+s*wave*3, 18, tip, s*0.32);
      }
    }
    if (kind === "needle") {
      for (let i = 0; i < 3; i++) {
        for (const s of [-1, 1]) {
          frond(-4, -43+14*i, -4+s*(18+8*i), -18+i*17, 20, [36, 136+20*i, 88], -s*0.3);
        }
      }
      shard(-4, -40, 6, 11, gold);
      oval(-5, 4, 20, 18, color);
      face(-6, 3, 8, "sharp");
      for (let i = 0; i < 3; i++) {
        line(14, 6, 40-3*Math.abs(i-1), 6+(i-1)*6, ink, 4);
        line(14, 6, 40-3*Math.abs(i-1), 6+(i-1)*6, gold, 2);
      }
      oval(14, 5, 6, 10, jade);
    } else if (kind === "briar") {
      for (let i = 0; i < 12; i++) {
        const a = i*Math.PI/6;
        frond(19*Math.cos(a), 19*Math.sin(a), 42*Math.cos(a), 42*Math.sin(a), 16, gold);
      }
      oval(0, 0, 30, 29, color);
      face(0, 3, 12, "sharp");
      for (const s of [-1, 1]) {
        shard(12*s, -17, 6, 9, white);
        oval(s*17, 21, 11, 8, color, -s*0.46);
      }
    } else if (kind === "frostbell") {
      for (const s of [-1, 1]) {
        frond(0, 13, 22*s, -42, 23, [68, 158, 242], -s*0.33);
        shard(27*s, -6, 8, 17, frost);
      }
      shard(0, -29, 12, 19, white);
      oval(0, 0, 21, 22, color);
      oval(0, 17, 28, 7, [89, 167, 235]);
      bud(wave*5, 22, 6, gold);
      face(0, -1, 8, "happy");
    } else if (["ember", "comet"].includes(kind)) {
      if (kind === "ember") {
        for (let i = -1; i < 2; i++) {
          frond(7*i, -5, 24*i+5*wave, -49+14*i*i, 26, [247, 72, 34], 0.26);
        }
        shard(1, -28, 9, 15, gold);
        oval(0, 3, 25, 21, color);
        face(-2, 0, 10, "sharp");
        oval(6, 11, 5, 4, ink);
      } else {
        for (let i = 0; i < 3; i++) {
          frond(9, 1, -38+i*6, 6-25*i+3*wave, 21, [252, 135+32*i, 32], -0.24);
        }
        oval(7, -5, 26, 23, [212, 57, 47], 0.45);
        oval(12, -6, 21, 18, color);
        face(12, -6, 9, "sharp");
        shard(30, -27, 7, 13, gold);
      }
    } else if (kind === "prism") {
      for (let i = -2; i < 3; i++) {
        const tint = i % 2 ? orchid : frost;
        shard(i*15, -26+i*i*6, 11, 20, tint);
      }
      oval(0, 2, 24, 21, color);
      oval(4, 1, 18, 16, ink);
      shard(5, 1, 14, 16, frost);
      shard(6, 1, 6, 11, white);
    } else if (kind === "siphon") {
      for (const s of [-1, 1]) {
        oval(14*s, -17, 17, 18, color);
        frond(4*s, 18, s*36, -19, 19, [153, 37, 76], s*0.5);
      }
      oval(0, 1, 20, 22, color);
      face(1, -3, 9, "sharp");
      for (const s of [-1, 1]) {
        shard(s*8, 11, 4, 7, white);
      }
      bud(0, -27, 6, [252, 48, 76]);
    } else if (kind === "fan") {
      for (let i = -3; i < 4; i++) {
        const a = i*(0.42+0.04*wave);
        frond(0, 3, 45*Math.sin(a), 3-46*Math.cos(a), 18, color, 0.15);
        bud(34*Math.sin(a), 3-34*Math.cos(a), 4, gold);
      }
      oval(0, 7, 21, 16, jade);
      face(0, 4, 8, "sharp");
      shard(1, 14, 6, 6, gold);
    } else if (kind === "hammer") {
      for (const s of [-1, 1]) {
        line(s*21, 20, s*34, -18, ink, 8);
        line(s*21, 20, s*34, -18, [180, 103, 32], 4);
        oval(32*s, -15, 11, 17, gold, -s*0.42);
        line(26*s, -14, 38*s, -20, white, 3);
      }
      oval(0, 3, 26, 24, color);
      oval(0, -2, 23, 10, ink);
      for (const s of [-1, 1]) {
        line(s*6, 0, s*15, -4, gold, 4);
        bud(s*14, 14, 3, white);
      }
      oval(0, -23, 16, 8, [163, 95, 36]);
      shard(0, -29, 7, 13, gold);
    } else if (kind === "tide") {
      for (const s of [-1, 1]) {
        for (let i = 0; i < 3; i++) {
          frond(12*s, 20, (41-8*i+4*wave)*s, 8-21*i, 17, [32, 159+18*i, 185], -s*0.55);
        }
      }
      oval(0, -18, 11, 17, sea);
      bud(1, -32+wave*3, 10, frost);
      oval(0, 7, 24, 18, color);
      face(1, 6, 9, "happy");
    } else if (kind === "clover") {
      for (let i = 0; i < 4; i++) {
        const a = i*Math.PI/2+0.2*wave;
        for (const s of [-1, 1]) {
          oval(26*Math.sin(a+s*0.24), -6-26*Math.cos(a+s*0.24), 11, 15, [113, 209, 65], a+s*0.24);
        }
        line(0, -6, 25*Math.sin(a), -6-25*Math.cos(a), [215, 251, 120], 2);
      }
      oval(0, -6, 17, 16, gold);
      face(0, -7, 7, "happy");
      shard(25, -31+3*wave, 6, 11, gold);
    } else if (kind === "twin") {
      for (const s of [-1, 1]) {
        frond(14*s, -6, 26*s, -44, 19, orchid, -s*0.51);
        oval(15*s, -3+s*3*wave, 17, 19, color);
        bud(16*s, -7+s*3*wave, 4, ink);
        oval(32*s, 1+s*3*wave, 8, 11, [95, 83, 171]);
        oval(36*s, 1+s*3*wave, 4, 7, ink);
      }
      shard(0, -27, 7, 13, gold);
    } else if (kind === "medic") {
      for (let i = 0; i < 8; i++) {
        const a = i*Math.PI/4;
        oval(26*Math.cos(a), -3+24*Math.sin(a), 12, 13, white);
      }
      oval(0, 0, 21, 20, color);
      face(0, 0, 9, "happy");
      oval(0, -25, 16, 14, white);
      line(-10, -25, 10, -25, [220, 39, 79], 7);
      line(0, -35, 0, -15, [220, 39, 79], 7);
    } else if (["gust", "blade", "whirl"].includes(kind)) {
      const blades = kind === "blade" ? 3 : 4;
      const spin = blades === 3 ? 2*t : 1.5*t;
      for (let i = 0; i < blades; i++) {
        const a = i*(2*Math.PI)/blades + spin;
        if (kind === "whirl") {
          oval(24*Math.cos(a), -5+24*Math.sin(a), 11, 20, frost, a-0.6);
          bud(30*Math.cos(a), -5+30*Math.sin(a), 6, [73, 102, 209]);
        } else {
          frond(0, -4, 43*Math.cos(a), -4+43*Math.sin(a), 24, jade, 0.45);
          if (kind === "blade") {
            frond(20*Math.cos(a), -4+20*Math.sin(a), 43*Math.cos(a), -4+43*Math.sin(a), 12, [188, 251, 95], 0.48);
          } else {
            oval(28*Math.cos(a), -4+28*Math.sin(a), 10, 14, color, a-0.7);
          }
        }
      }
      oval(0, -4, 16, 16, ink);
      for (let i = 0; i < 3; i++) {
        const a = t*4 + i*(2*Math.PI)/3;
        oval(8*Math.cos(a), -4+8*Math.sin(a), 5, 9, color, a+0.85);
      }
      bud(0, -4, 5, gold);
    } else if (kind === "flurry") {
      for (let i = -1; i < 2; i++) {
        const h = -25+10*i*i+2*Math.sin(3*t+i);
        oval(20*i, h, 14, 14, [193, 40, 98]);
        shard(20*i, h-11, 6, 9, gold);
        dot(i*20, h, 4, ink);
      }
      oval(0, 6, 23, 18, color);
      face(1, 5, 10, "sharp");
    } else if (kind === "drum") {
      oval(0, -3, 31, 26, [203, 58, 36]);
      oval(0, -23, 31, 12, gold);
      oval(0, -24, 25, 8, [255, 232, 186]);
      oval(0, 4, 24, 16, color);
      face(0, 1, 11, "sharp");
      for (const s of [-1, 1]) {
        line(21*s, 18, 37*s, -19+s*wave*6, ink, 7);
        line(21*s, 18, 37*s, -19+s*wave*6, gold, 4);
        bud(37*s, -19+s*wave*6, 7, [246, 91, 48]);
        oval(17*s, 19, 10, 7, gold);
      }
    } else if (kind === "scout") {
      for (let i = 0; i < 8; i++) {
        const a = i*Math.PI/4;
        frond(0, -5, 37*Math.cos(a), -5+37*Math.sin(a), 25, [243, 129, 37]);
      }
      oval(0, 0, 25, 21, color);
      oval(0, -20, 24, 14, [118, 84, 49]);
      oval(3, -14, 30, 6, [145, 94, 41]);
      bud(0, -24, 5, gold);
      for (const s of [-1, 1]) {
        oval(s*13, 1, 14, 13, ink);
        oval(s*13+2, 1, 10, 10, [101, 216, 254]);
      }
      shard(1, 14, 5, 7, gold);
    } else if (kind === "ivy") {
      for (const s of [-1, 1]) {
        frond(14*s, 23, 30*s, -23, 19, jade, s*0.6);
        oval(s*27, -22+wave*s*3, 13, 12, leaf);
        bud(s*26, -20+wave*s*3, 6, [186, 234, 70]);
      }
      frond(0, -4, 8, -43, 20, leaf, -0.41);
      oval(0, 2, 20, 21, color);
      face(0, -1, 9, "sharp");
      for (const s of [-1, 1]) {
        frond(0, 22, s*23, 7, 12, jade, s*0.32);
      }
    } else if (kind === "velvet") {
      for (let i = 0; i < 11; i++) {
        const a = i*(2*Math.PI)/11;
        oval(26*Math.cos(a), -4+26*Math.sin(a), 12, 11, white);
      }
      oval(0, 0, 24, 22, color);
      face(0, 0, 10, "happy");
      for (const s of [-1, 1]) {
        shard(s*16, -23, 6, 11, frost);
      }
      shard(0, -31, 8, 15, [90, 183, 252]);
    } else if (kind === "acid") {
      oval(0, 1, 28, 24, [72, 140, 69]);
      for (const s of [-1, 1]) {
        frond(0, 15, 26*s, -39, 18, leaf, s*0.37);
        bud(33*s, 6+s*wave*5, 5, [211, 251, 66]);
      }
      oval(0, 3, 22, 20, color);
      oval(0, -16, 14, 8, jade);
      bud(3, -27+wave*4, 8, color);
      bud(-8, -39-wave*3, 4, color);
      face(1, 0, 9, "sharp");
      line(6, 10, 10, 10, ink, 3);
      bud(11, 16+wave*2, 4, [217, 250, 104]);
    } else if (kind === "quake") {
      oval(0, -10, 27, 22, [107, 64, 43]);
      for (const s of [-1, 1]) {
        frond(0, -12, s*20, -40, 14, leaf, s*0.4);
        oval(29*s, 8, 14, 18, [117, 80, 56]);
        oval(29*s, 3, 12, 9, color);
      }
      oval(0, 1, 21, 22, color);
      face(0, 1, 9, "sharp");
      shard(0, -16, 6, 9, gold);
    } else if (kind === "lance") {
      for (const s of [-1, 1]) {
        frond(0, 15, 28*s, -36, 27, orchid, -s*0.35);
      }
      shard(0, -31, 9, 20, gold);
      oval(-3, 1, 22, 20, color);
      face(-3, -3, 9, "sharp");
      line(-21, 24, 35, 6, ink, 7);
      line(-21, 24, 35, 6, gold, 3);
      frond(21, 10, 44, 3, 16, white);
      shard(20, 10, 5, 11, orchid);
    } else if (kind === "hive") {
      for (const s of [-1, 1]) {
        oval(25*s, -14, 13, 21, [218, 241, 255], s*(0.61+wave*0.25));
      }
      oval(0, -20, 22, 13, [92, 57, 42]);
      oval(0, -27, 16, 9, gold);
      oval(0, -34, 10, 6, [92, 57, 42]);
      oval(0, 5, 22, 21, color);
      face(0, 2, 9, "sharp");
      oval(0, 15, 17, 4, ink);
      for (const s of [-1, 1]) {
        bud(32*s, 10+s*wave*5, 5, gold);
      }
    } else if (kind === "moss") {
      oval(0, -2, 34, 31, [56, 72, 102]);
      for (const s of [-1, 1]) {
        oval(28*s, 8, 11, 19, color, s*0.32);
        oval(16*s, -24, 16, 10, [110, 181, 62]);
      }
      oval(0, -32, 14, 9, leaf);
      frond(0, -32, 16, -45, 12, jade);
      oval(0, 1, 27, 23, color);
      oval(0, -2, 23, 10, ink);
      for (const s of [-1, 1]) {
        line(s*6, 0, s*15, -4, gold, 4);
        line(8*s, 10, 8*s, 18, ink, 3);
      }
    } else if (kind === "bubble") {
      for (let i = -2; i < 3; i++) {
        oval(15*i, -27+i*i*6+wave*i, 10, 10, [134, 224, 247]);
      }
      bud(20, -39+wave*4, 5, white);
      oval(-4, 4, 23, 20, color);
      face(-6, 4, 9, "happy");
      oval(20, 6, 10, 10, sea);
      oval(25, 5, 8, 13, frost);
      oval(26, 5, 4, 8, ink);
    } else if (kind === "coral") {
      for (const s of [-1, 1]) {
        oval(25*s, -8, 7, 24, [209, 81, 91], s*0.1);
        oval(31*s, -16, 6, 13, color, s*0.62);
        oval(17*s, -23, 6, 14, color, -s*0.46);
        bud(25*s, -30, 6, gold);
      }
      oval(0, -29, 7, 13, color);
      oval(-4, 3, 21, 20, color);
      face(-6, 1, 9, "sharp");
      line(16, 8, 43, 8, ink, 6);
      frond(22, 8, 44, 8, 13, gold);
      for (const s of [-1, 1]) {
        frond(31, 8, 17, 8+s*18, 10, white, -s*0.34);
      }
    } else if (kind === "anchor") {
      oval(0, -28, 13, 14, [71, 83, 144]);
      bud(0, -29, 7, gold);
      for (const s of [-1, 1]) {
        frond(0, 25, 38*s, -5, 21, [104, 133, 206], s*0.5);
        shard(35*s, -3, 8, 14, [137, 182, 244]);
      }
      oval(0, 4, 25, 23, color);
      face(0, 4, 11, "sharp");
      oval(0, -13, 28, 6, [71, 83, 144]);
      shard(0, -12, 5, 8, gold);
    } else if (kind === "pearl") {
      for (let i = -2; i < 3; i++) {
        oval(13*i, -12+4*i*i, 11, 23, [216, 114, 201], i*0.55);
      }
      oval(0, 8, 27, 18, color);
      face(1, 6, 10, "happy");
      oval(0, 22, 30, 6, [157, 103, 187]);
      oval(0, -27+wave*5, 13, 13, [253, 231, 255]);
      for (const s of [-1, 1]) {
        shard(23*s, -28+s*wave*4, 4, 7, white);
      }
    }
  }

  // Pack idle poses into at most three 12×10 pages (~17 MiB). Reuse the
  // oldest slot when a conveyor game cycles through a large variety of plants.
  const poses = new Map();
  const side = 112, columns = 12, perPage = 120;
  const loopTime = 2*Math.PI/3;
  let page;
  function acquirePose() {
    if (poses.size === 3 * perPage) {
      const oldest = poses.keys().next().value;
      const slot = poses.get(oldest);
      poses.delete(oldest);
      slot.page.getContext("2d").clearRect(slot.x, slot.y, side, side);
      return slot;
    }
    const i = poses.size % perPage;
    if (i === 0) {
      page = document.createElement("canvas");
      page.width = side*columns;
      page.height = side*perPage/columns;
    }
    return {page, x: side*(i%columns), y: side*Math.floor(i/columns)};
  }

  function drawPlant(ctx, kind, cx, cy, t = 0, hpRatio = 1, flash = 0, shadow = true, aux = 0, kick = 0) {
    if (!gardenColors[kind] || !shadow || kick || flash) {
      return drawPose(ctx, kind, cx, cy, t, hpRatio, flash, shadow, aux, kick);
    }
    const frame = Math.round(t * 36 / loopTime) % 36;
    const key = kind + "/" + frame;
    let pose = poses.get(key);
    if (!pose) {
      pose = acquirePose();
      drawPose(pose.page.getContext("2d"), kind, pose.x+side/2, pose.y+side/2, loopTime*frame/36, 1, 0, true, 0, 0);
    } else {
      poses.delete(key);
    }
    poses.set(key, pose);
    ctx.drawImage(pose.page, pose.x, pose.y, side, side, cx-side/2, cy-side/2, side, side);
  }

  function drawBloomLight(ctx, p) {
    const tint = gardenColors[p.kind];
    const g = ctx.createRadialGradient(p.cx, p.cy-8, 0, p.cx, p.cy-8, 56);
    g.addColorStop(0, rgb(tint, 0.57));
    g.addColorStop(0.5, rgb(tint, 0.32));
    g.addColorStop(1, rgb(tint, 0));
    ctx.fillStyle = g;
    ctx.fillRect(p.cx-56, p.cy-64, 112, 112);
  }

  function drawPose(ctx, kind, cx, cy, t, hpRatio, flash, shadow, aux, kick) {
    if (shadow && !["lilypad", "sparkreed", "bubble", "shellroot", "anchor", "tide", "coral", "pearl", "whirl"].includes(kind)) {
      const rx = (kind === "wallnut" || kind === "cherrybomb" || kind === "threepeater") ? 31 : 27;
      groundShadow(ctx, cx, cy + 39, rx, 8.5);
    }
    if (["briar", "quake", "moss", "watchvine", "anchor", "shellroot", "chomper"].includes(kind)) {
      cx += 6 * kick;
    } else if (!["peashooter", "repeater", "threepeater", "snowpea"].includes(kind)) {
      cy -= 5 * kick;
    }
    if (gardenColors[kind]) return drawGarden(ctx,kind,cx,cy,t,flash);
    switch (kind) {
      case "sunflower": drawSunflower(ctx, cx, cy, t, flash); break;
      case "peashooter": drawPeashooter(ctx, cx, cy, t, flash, "pea", kick); break;
      case "snowpea": drawPeashooter(ctx, cx, cy, t, flash, "snow", kick); break;
      case "repeater": drawPeashooter(ctx, cx, cy, t, flash, "repeater", kick); break;
      case "threepeater": drawThreepeater(ctx, cx, cy, t, flash, kick); break;
      case "wallnut": drawWallnut(ctx, cx, cy, t, hpRatio, flash); break;
      case "cherrybomb": drawCherryBomb(ctx, cx, cy, t, flash); break;
      case "mine": drawPotatoMine(ctx, cx, cy, t, flash, aux); break;
      case "chomper": drawChomper(ctx, cx, cy, t, flash, aux); break;
      case "jalapeno": drawJalapeno(ctx, cx, cy, t, flash); break;
      case "sparkreed":
      case "shellroot": drawAquatic(ctx, kind, cx, cy, t, flash); break;
      case "lilypad": drawLilyPad(ctx, cx, cy, t, flash); break;
    }
    plantDetails(ctx, cx, cy, kind, t, hpRatio, aux);
  }

  function pin(ctx, x, y, radius, tint) {
    ctx.beginPath();
    ctx.arc(x, y, radius, 0, Math.PI*2);
    ctx.fillStyle = rgb(tint);
    ctx.fill();
  }

  function stroke(ctx, x1, y1, x2, y2, tint, width) {
    drawLine(ctx, x1, y1, x2, y2, rgb(tint), width);
  }

  function plantDetails(ctx, x, y, kind, t, hp, aux) {
    const ice = [172, 242, 255];
    const gold = [255, 207, 63];
    const ink = [41, 30, 55];
    if (kind === "wallnut") {
      const cy = y+7+Math.sin(t*1.7);
      for (const s of [-1, 1]) {
        stroke(ctx, x+14*s, cy-25, x+18*s, cy-19, [249, 188, 93], 2);
        stroke(ctx, x+18*s, cy+20, x+13*s, cy+24, [105, 58, 26], 1.5);
      }
      if (hp > 1) {
        stroke(ctx, x-25, cy-17, x+24, cy-17, ink, 12);
        stroke(ctx, x-24, cy-17, x+23, cy-17, [134, 194, 219], 9);
        stroke(ctx, x-24, cy-20, x+23, cy-20, ice, 2);
        for (let i = -2; i < 3; i++) {
          pin(ctx, x+10*i, cy-17, 2.6, ink);
          pin(ctx, x+10*i, cy-17, 1.5, gold);
        }
      } else if (hp < 0.33) {
        stroke(ctx, x+10, cy-29, x+14, cy-18, [255, 216, 150], 5);
        stroke(ctx, x+14, cy-18, x+21, cy-14, [255, 216, 150], 5);
        pin(ctx, x-20, cy-6, 3, ice);
      }
    } else if (["cherrybomb", "jalapeno"].includes(kind)) {
      const fx = kind === "cherrybomb" ? x+2 : x+11;
      const fy = kind === "cherrybomb" ? y-32 : y-42;
      for (let i = 0; i < 7; i++) {
        const a = i*(2*Math.PI)/7 + t*3;
        const r = 11+4*Math.sin(13*t+i);
        stroke(ctx, fx, fy, fx+r*Math.sin(a), fy+r*Math.cos(a), [255, 135, 23], 3);
        stroke(ctx, fx, fy, fx+r*0.7*Math.sin(a), fy+r*0.7*Math.cos(a), gold, 2);
      }
      pin(ctx, fx, fy, 3.6, [255, 253, 213]);
    } else if (kind === "lilypad") {
      for (let i = 0; i < 3; i++) {
        const px = x-22+14*i;
        const py = y+24+8*Math.sin(1.9*t+i);
        pin(ctx, px, py, 3.6, [25, 109, 89]);
        pin(ctx, px, py-1, 2.7, [120, 238, 197]);
        pin(ctx, px-1, py-2, 1.3, [236, 255, 232]);
      }
    } else if (kind === "sparkreed") {
      for (const s of [-1, 1]) {
        const k = s*Math.sin(6*t);
        stroke(ctx, x+12*s, y+11, x+30*s, y-11, ink, 6);
        stroke(ctx, x+12*s, y+11, x+30*s, y-11, [34, 186, 162], 3);
        pin(ctx, x+30*s, y-11, 6, ink);
        pin(ctx, x+30*s, y-11, 4.3, gold);
        stroke(ctx, x+30*s, y-16, x+24*s, y-25+k, ice, 2);
        stroke(ctx, x+24*s, y-25+k, x+31*s, y-32, ice, 2);
      }
    } else if (kind === "shellroot") {
      for (let i = -2; i < 3; i++) {
        const px = x+i*13;
        const py = y-19+5*i*i;
        pin(ctx, px, py, 4, [93, 52, 125]);
        const metal = hp > 1 ? gold : ice;
        pin(ctx, px-0.5, py-0.5, 3, metal);
      }
      stroke(ctx, x-5, y+16, x+5, y+16, ink, 2);
    } else if (kind === "mine" && aux >= 1) {
      for (const s of [-1, 1]) {
        stroke(ctx, x+s*12, y-21, x+s*18, y-16, gold, 3);
        stroke(ctx, x+s*12, y-30, x+s*17, y-34, gold, 3);
      }
    } else if (kind === "chomper") {
      const dy = aux > 0 ? 0 : -5;
      for (let i = 0; i < 3; i++) {
        pin(ctx, x-4+i*7, y-21+dy-2*i, 3-i*0.4, [254, 179, 214]);
      }
    }
  }

  // ---------------- 七种原版 2.5D 西装僵尸 ----------------
  function zombiePalette(kind, slow, raged, flash) {
    let skin = [144, 172, 114], skinD = [96, 122, 72], skinL = [186, 212, 154], skinO = [40, 54, 30];
    let coat, coatD, coatL, pants, pantsD, pantsL;
    if (kind === "pole") {
      coat = [196, 48, 44]; coatD = [134, 26, 26]; coatL = [238, 96, 86];
      pants = [182, 44, 42]; pantsD = [124, 24, 24]; pantsL = [222, 86, 80];
    } else if (kind === "snorkel") {
      skin = [124, 178, 162]; skinD = [76, 126, 116]; skinL = [176, 226, 208]; skinO = [28, 56, 52];
      coat = [52, 124, 158]; coatD = [30, 82, 112]; coatL = [96, 172, 206];
      pants = [42, 92, 126]; pantsD = [24, 58, 86]; pantsL = [82, 138, 174];
    } else if (kind === "paper") {
      coat = [122, 68, 82]; coatD = [78, 38, 50]; coatL = [164, 106, 120];
      pants = [88, 96, 108]; pantsD = [54, 60, 72]; pantsL = [126, 134, 148];
    } else if (kind === "giant") {
      skin = [138, 160, 108]; skinD = [90, 110, 68]; skinL = [178, 198, 144];
      coat = [96, 82, 58]; coatD = [60, 50, 34]; coatL = [134, 116, 86];
      pants = [66, 74, 64]; pantsD = [40, 46, 38]; pantsL = [98, 108, 96];
    } else {
      coat = [116, 82, 54]; coatD = [74, 50, 32]; coatL = [154, 114, 78];
      pants = [68, 82, 106]; pantsD = [42, 52, 70]; pantsL = [104, 122, 150];
    }
    if (raged) {
      skin = mix(skin, [216, 102, 82], 0.42);
      skinD = mix(skinD, [160, 54, 44], 0.42);
      skinL = mix(skinL, [246, 154, 132], 0.42);
    }
    if (slow) {
      const ice = [132, 206, 248];
      skin = mix(skin, ice, 0.48); skinD = mix(skinD, [64, 132, 186], 0.5); skinL = mix(skinL, [216, 246, 255], 0.5);
      coat = mix(coat, ice, 0.36); coatD = mix(coatD, [54, 106, 156], 0.4); coatL = mix(coatL, [196, 236, 255], 0.36);
      pants = mix(pants, ice, 0.36); pantsD = mix(pantsD, [46, 92, 140], 0.4); pantsL = mix(pantsL, [186, 228, 250], 0.36);
    }
    const wf = (c) => withFlash(c, flash);
    return {
      skin: wf(skin), skinD: wf(skinD), skinL: wf(skinL), skinO: wf(skinO),
      coat: wf(coat), coatD: wf(coatD), coatL: wf(coatL), coatO: wf([38, 26, 18]),
      pants: wf(pants), pantsD: wf(pantsD), pantsL: wf(pantsL), pantsO: wf([28, 32, 42]),
    };
  }

  function drawShoe(ctx, fx, fy, kind, flash) {
    const [b, d, l] = kind === "pole" ? [[206, 52, 46], [136, 26, 24], [246, 128, 116]] : [[82, 52, 34], [46, 28, 18], [128, 88, 60]];
    shadedOval(ctx, fx - 3, fy - 1, 11.5, 5.2, b, d, l, [26, 18, 12], 0, flash, false, 1.6);
    drawLine(ctx, fx - 13, fy + 3.2, fx + 7, fy + 3.2, kind === "pole" ? "rgb(220,216,204)" : "rgb(34,22,14)", 2.2);
  }

  function drawZombieHand(ctx, hx, hy, pal, scale = 1) {
    for (const [fyOff, flen] of [[-3.2, 6.5], [-0.8, 7.5], [1.8, 7.0], [4.0, 5.2]]) {
      drawLine(ctx, hx, hy + fyOff * scale * 0.5, hx - flen * scale, hy + (fyOff + 1.2) * scale, rgb(pal.skinO), 3.4 * scale);
      drawLine(ctx, hx, hy + fyOff * scale * 0.5, hx - flen * scale, hy + (fyOff + 1.2) * scale, rgb(pal.skin), 1.8 * scale);
    }
    shadedOval(ctx, hx, hy, 4.8 * scale, 4.2 * scale, pal.skin, pal.skinD, pal.skinL, pal.skinO, 0, 0, false, 1.4);
  }

  function gear(ctx, x, y, kind, swing, raged) {
    const ink = [39, 29, 42];
    const brass = [255, 194, 77];
    const bone = [255, 247, 200];
    pin(ctx, x+14, y+2, 2, [97, 95, 67]);
    pin(ctx, x+8, y+6, 1.6, [74, 92, 65]);
    pin(ctx, x+11, y+4, 1, [74, 92, 65]);
    if (kind === "snorkel") {
      for (const s of [-1, 1]) {
        pin(ctx, x-1+6*s, y-2, 4.3, bone);
        pin(ctx, x-2+6*s, y-2, 2.5, ink);
        stroke(ctx, x+6*s, y-5, x-3+6*s, y-2, [224, 253, 255], 1.6);
      }
      stroke(ctx, x+20, y-14, x+20, y-20, [245, 74, 47], 3);
    } else if (kind === "pole") {
      for (let i = 0; i < 3; i++) {
        stroke(ctx, x+9, y-11, x+27-i*3, y-16+i*8+3*swing, ink, 5);
        stroke(ctx, x+9, y-11, x+27-i*3, y-16+i*8+3*swing, [195, 72, 31], 3);
      }
      stroke(ctx, x-10, y-8, x-2, y-6, ink, 2.5);
      stroke(ctx, x+2, y-6, x+9, y-10, ink, 2.5);
    } else if (kind === "bucket") {
      for (const s of [-1, 1]) {
        pin(ctx, x+12*s-1, y-22, 3, [51, 58, 77]);
        pin(ctx, x+12*s-1, y-23, 1.9, [223, 231, 255]);
      }
      stroke(ctx, x-16, y-14, x+13, y-15, [188, 209, 222], 2);
      stroke(ctx, x-8, y-31, x-10, y-19, bone, 2);
    } else if (kind === "cone") {
      stroke(ctx, x-16, y-12, x+13, y-13, [255, 200, 98], 2.6);
      stroke(ctx, x-16, y-10, x+13, y-11, [187, 61, 17], 2);
      stroke(ctx, x-4, y-39, x-7, y-30, [255, 222, 135], 2);
    } else if (kind === "paper") {
      for (let i = 0; i < 3; i++) {
        pin(ctx, x+10+3*i, y-10+4*i, 4, [86, 80, 87]);
        pin(ctx, x+10+3*i, y-11+4*i, 3.6, [245, 240, 216]);
      }
      if (!raged) {
        stroke(ctx, x-11, y-3, x-8, y-5, [232, 255, 255], 2.4);
      }
    } else if (kind === "giant") {
      stroke(ctx, x-5, y-14, x+11, y-12, ink, 3.2);
      for (let i = 0; i < 3; i++) {
        stroke(ctx, x-2+i*5, y-16, x-4+i*5, y-12, brass, 2);
      }
      pin(ctx, x+15, y+5, 3, ink);
      pin(ctx, x+15, y+5, 2, brass);
    } else if (kind === "flag") {
      stroke(ctx, x-14, y-10, x+14, y-14, ink, 7);
      stroke(ctx, x-14, y-10, x+14, y-14, [200, 48, 61], 4.2);
      stroke(ctx, x+10, y-13, x+26, y-19+3*swing, [200, 48, 61], 4);
      pin(ctx, x+8, y-14, 3.5, brass);
    } else {
      stroke(ctx, x+1, y-14, x+11, y-10, [94, 100, 75], 2);
      for (let i = 0; i < 2; i++) {
        stroke(ctx, x+6+3*i, y-14, x+4+3*i, y-10, [71, 71, 63], 1.4);
      }
    }
  }
  function fins(ctx, x, y, t) {
    const deep = [24, 111, 155];
    const pool = [42, 140, 180];
    for (const s of [-1, 1]) {
      const h = 7*s + 3*Math.sin(6*t+s);
      stroke(ctx, x+10, y, x+33, y+h, deep, 8);
      stroke(ctx, x+31, y+h, x+45, y+1.5*h, deep, 10);
      stroke(ctx, x+31, y+h, x+45, y+1.5*h, pool, 5);
      stroke(ctx, x+3, y, x-24, y+h, deep, 6);
    }
    pin(ctx, x+12, y, 13, deep);
    pin(ctx, x-7, y, 16, deep);
    pin(ctx, x-8, y-2, 13, pool);
    stroke(ctx, x-19, y-4, x+1, y-4, deep, 10);
    stroke(ctx, x-17, y-4, x, y-4, [101, 203, 224], 6);
    for (let i = 0; i < 3; i++) {
      stroke(ctx, x-18+i*9, y+7, x-12+i*9, y+5, [92, 174, 202], 2);
    }
  }

  function drawSubmergedSnorkel(ctx, x, y, t) {
    fins(ctx, x, y + 13, t);
    const wy = y + 24;
    for (let i = 0; i < 2; i++) {
      const k = (t * 0.55 + i * 0.5) % 1;
      ctx.beginPath(); ctx.ellipse(x, wy + 2, 22 + k * 22, 5 + k * 4, 0, 0, Math.PI * 2);
      ctx.strokeStyle = "rgb(214,242,255)"; ctx.lineWidth = 1; ctx.stroke();
    }
    ctx.beginPath(); ctx.ellipse(x, wy - 3, 16, 4, 0, 0, Math.PI * 2); ctx.fillStyle = "rgb(32,104,138)"; ctx.fill();
    ctx.beginPath(); ctx.ellipse(x, wy - 2, 13, 3.5, 0, 0, Math.PI * 2); ctx.fillStyle = "rgb(108,188,222)"; ctx.fill();
    const sway = Math.sin(t * 3.0) * 2.4;
    const top = [x + 6 + sway, wy - 27], mid = [x + 2 + sway * 0.5, wy - 12];
    drawPolyline(ctx, [[x - 2, wy + 2], mid, top], "rgb(32,42,48)", 5);
    drawPolyline(ctx, [[x - 2, wy + 2], mid, top], "rgb(250,202,66)", 2.6);
    ctx.beginPath(); ctx.arc(top[0], top[1], 4.2, 0, Math.PI * 2); ctx.fillStyle = "rgb(32,42,48)"; ctx.fill();
    ctx.beginPath(); ctx.arc(top[0], top[1], 2.8, 0, Math.PI * 2); ctx.fillStyle = "rgb(250,202,66)"; ctx.fill();
    for (let i = 0; i < 3; i++) {
      const k = (t * 0.8 + i * 0.34) % 1;
      const bx = x - 10 + i * 9 + Math.sin(t * 4.0 + i * 1.7) * 3, by = wy - 6 - k * 20;
      ctx.beginPath(); ctx.arc(bx, by, 1.4 + k * 2.2, 0, Math.PI * 2);
      ctx.strokeStyle = "rgb(220,246,255)"; ctx.lineWidth = 1; ctx.stroke();
    }
  }

  function drawZombie(ctx, x, y, kind, t = 0, eating = false, slow = false, flash = 0, hpRatio = 1,
                      raged = false, pole = true, jump = 0, smash = 0, showHp = true,
                      ducky = false, submerged = false, poleBase = null) {
    if (submerged) { drawSubmergedSnorkel(ctx, x, y, t); return; }
    const size = kind === "giant" ? 1.52 : 1.0;
    const feet = y + 40;
    ctx.save();
    ctx.translate(x, feet);
    ctx.scale(size, size);
    ctx.translate(-x, -feet);

    const pal = zombiePalette(kind, slow, raged, flash);
    const air = jump < 0 ? Math.min(1, -jump / 46) : 0;
    const afloat = ducky || kind === "snorkel";
    if (afloat) {
      y += 2 + 2.4 * Math.sin(t * 3);
      drawWaterWake(ctx, x + 2, y + 24, 37 + 3 * Math.sin(t * 4), 7);
      if (!eating) for (let i = 0; i < 3; i++) {
        const phase = (t * 1.5 + i / 3) % 1;
        ctx.beginPath(); ctx.arc(x + 21 + phase * 28, y + 23 + i * 3, 3 - phase * 2, 0, Math.PI * 2);
        ctx.fillStyle = "#d3f8ff"; ctx.fill();
      }
    }
    else groundShadow(ctx, x - 2, feet + 1, Math.max(12, 26 - air * 9), Math.max(4, 7.5 - air * 2.5));

    const zy = y + jump;
    const running = kind === "pole" && pole && !eating;
    const speed = eating ? 9.2 : (running ? 8.4 : (raged ? 9.8 : 4.8));
    const stride = t * speed;
    const swing = Math.sin(stride);
    const step = eating || air ? 0 : Math.cos(stride);
    const lift = running ? 8 : 5;
    const bob = afloat ? 0 : Math.abs(swing) * -2.2;
    const hunch = running ? -6.0 : -3.5;
    const feetY = zy + 40;
    const hipX = x + 2, hipY = zy + 15 + bob;

    if (!afloat) {
      // 后腿
      const pBack = air ? -0.6 : -swing * 0.85;
      const bkKnee = [hipX - 4 + pBack * 5, zy + 27 - air * 4];
      const bkFoot = [hipX - 7 + pBack * 9, feetY - 2 - air * 6 - Math.max(0, step)*lift];
      shadedCapsule(ctx, [hipX - 3, hipY], bkKnee, 5.0, 4.4, pal.pantsD, pal.pantsO, pal.pants, pal.pantsO);
      shadedCapsule(ctx, bkKnee, bkFoot, 4.2, 3.6, pal.pantsD, pal.pantsO, pal.pants, pal.pantsO);
      drawShoe(ctx, bkFoot[0], bkFoot[1], kind, flash);
    }

    // 后手臂
    const reach = eating ? Math.sin(t * speed * 1.9) * 4.0 : Math.sin(t * speed) * 1.8;
    const shBack = [x - 8 + hunch * 0.4, zy - 9 + bob];
    const elBack = [x - 22, zy - 4 + bob + reach * 0.4];
    const hdBack = [x - 35, zy - 2 + bob + reach * 0.9];
    shadedCapsule(ctx, shBack, elBack, 4.6, 4.0, pal.coatD, pal.coatO, pal.coat, pal.coatO);
    shadedCapsule(ctx, elBack, hdBack, 3.6, 3.0, pal.skinD, pal.skinO, pal.skin, pal.skinO);
    drawZombieHand(ctx, hdBack[0], hdBack[1], pal, 0.88);

    if (!afloat) {
      // 前腿
      const pFront = air ? 0.65 : swing;
      const frKnee = [hipX + 4 + pFront * 5, zy + 27 - air * 4];
      const frFoot = [hipX + 6 + pFront * 9, feetY - 1 - air * 6 + Math.min(0, step)*lift];
      shadedCapsule(ctx, [hipX + 3, hipY], frKnee, 5.4, 4.7, pal.pants, pal.pantsD, pal.pantsL, pal.pantsO);
      shadedCapsule(ctx, frKnee, frFoot, 4.5, 3.9, pal.pants, pal.pantsD, pal.pantsL, pal.pantsO);
      drawShoe(ctx, frFoot[0], frFoot[1], kind, flash);
    }

    // 躯干
    const tx = x + hunch * 0.35, ty = zy + 2 + bob;
    if (kind === "giant") {
      shadedOval(ctx, tx + 3, ty - 2, 25, 22, pal.coat, pal.coatD, pal.coatL, pal.coatO, -0.12, 0, false);
      drawLine(ctx, tx - 15, ty - 16, tx + 15, ty + 14, "rgb(58,36,20)", 5);
      drawLine(ctx, tx + 14, ty - 16, tx - 12, ty + 14, "rgb(58,36,20)", 5);
      fillRR(ctx, tx - 4, ty - 4, 8, 8, 2, "rgb(192,168,86)");
    } else {
      shadedOval(ctx, tx, ty + 1, 16.5, 20.5, pal.coat, pal.coatD, pal.coatL, pal.coatO, -0.10, 0, false);
      const hem = [[tx - 14, ty + 14], [tx - 10, ty + 22], [tx - 4, ty + 16], [tx + 2, ty + 23], [tx + 9, ty + 16], [tx + 14, ty + 21], [tx + 15, ty + 12]];
      drawPoly(ctx, hem, rgb(pal.coatD), rgb(pal.coatO), 1.6);
      if (kind === "pole") {
        drawLine(ctx, tx - 13, ty + 2, tx + 13, ty + 2, rgb(withFlash([252, 214, 68], flash)), 4.5);
        drawLine(ctx, tx - 13, ty + 6, tx + 13, ty + 6, "#fff", 2.2);
      } else {
        drawPoly(ctx, [[tx - 9, ty - 15], [tx + 2, ty - 15], [tx - 4, ty - 1]], rgb(withFlash([232, 228, 212], flash)));
        const ts = swing * 2.5;
        drawPoly(ctx, [[tx - 5, ty - 10], [tx - 2, ty - 10], [tx - 2 + ts, ty + 10], [tx - 5 + ts, ty + 13], [tx - 8 + ts, ty + 9]],
          rgb(withFlash([204, 42, 38], flash)), "rgb(88,16,16)", 1.3);
      }
    }

    if (kind === "snorkel") {
      drawWaterWake(ctx, x, y + 19, 24, 5);
    } else if (ducky) {
      // 原版泳池鸭子救生圈：明黄充气圆环 + 小黄鸭头
      shadedOval(ctx, tx, ty + 16, 29, 10, [250, 204, 62], [190, 132, 20], [255, 238, 140], [92, 58, 12], 0, flash, false, 1.8);
      shadedOval(ctx, tx - 28, ty + 13, 8.7, 7.2, [255, 220, 84], [204, 144, 22], [255, 246, 168], [92, 58, 12], 0, flash, false, 1.4);
      drawPoly(ctx, [[tx - 34, ty + 13], [tx - 43, ty + 15], [tx - 35, ty + 18]], "rgb(242,132,34)");
      ctx.beginPath(); ctx.arc(tx - 31, ty + 12, 1.1, 0, Math.PI * 2); ctx.fillStyle = "rgb(36,30,20)"; ctx.fill();
    }

    if (kind === "pole" && pole) {
      const foot = [(poleBase ?? x) - 62, feet - 2];
      const dx = x - 28 - foot[0], dy = zy + 3 + bob - reach * 0.7 - foot[1];
      const scale = 112 / Math.hypot(dx, dy);
      const end = [foot[0] + dx*scale, foot[1] + dy*scale];
      shadedCapsule(ctx, foot, end, 3.0, 2.6, [212,168,96], [132,92,42], [248,220,154], [62,40,16], flash);
      drawLine(ctx, foot[0] + 0.36*dx*scale, foot[1] + 0.36*dy*scale,
        foot[0] + 0.53*dx*scale, foot[1] + 0.53*dy*scale, "#fff", 4.5);
    }

    // 头部
    const hx = x - 6 + hunch * 0.5 + swing*1.8, hy = zy - 29 + bob;
    const jawOpen = eating ? (2.5 + 2.5 * Math.abs(Math.sin(t * 12))) : (raged ? 2.0 : 0.8);
    shadedOval(ctx, hx - 5, hy + 10 + jawOpen * 0.6, 11.8, 8.5, pal.skin, pal.skinD, pal.skinL, pal.skinO, 0, 0, false, 1.8);
    shadedOval(ctx, hx, hy - 1, 18.0, 16.6, pal.skin, pal.skinD, pal.skinL, pal.skinO, -0.08, 0, true, 2.0);
    shadedOval(ctx, hx + 16.0, hy + 1, 3.6, 5.2, pal.skin, pal.skinD, pal.skinL, pal.skinO, 0, 0, false, 1.4);

    fillRR(ctx, hx - 13.5, hy + 6.2, 14.5, 4.8 + jawOpen, 2, "rgb(46,22,24)");
    ctx.fillStyle = "rgb(238,232,186)";
    ctx.fillRect(hx - 11.5, hy + 6.4, 2.8, 3.2);
    ctx.fillRect(hx - 7.2, hy + 6.4, 2.8, 3.8);
    ctx.fillRect(hx - 3.0, hy + 6.4, 2.8, 2.8);

    const scleraC = raged ? [255, 214, 196] : [252, 248, 210];
    const pupilC = raged ? [186, 20, 20] : [22, 24, 18];
    for (const [ex, ey, er, pxOff] of [[hx - 8.5, hy - 2.2, 5.9, -1.0], [hx + 3.6, hy - 2.3, 4.8, -0.7]]) {
      ctx.beginPath();
      ctx.arc(ex, ey + 0.8, er + 1.8, 0, Math.PI * 2);
      ctx.fillStyle = rgb(mix(pal.skinD, [82, 62, 86], 0.55));
      ctx.fill();
      cartoonEye(ctx, ex, ey, er, er * 1.05, pxOff, 0.2, scleraC, pupilC, pal.skinO, flash);
    }
    if (raged || kind === "giant") {
      drawLine(ctx, hx - 13, hy - 9, hx - 3, hy - 5, "rgb(36,28,22)", 2.8);
      drawLine(ctx, hx + 9, hy - 10, hx + 1, hy - 6, "rgb(36,28,22)", 2.8);
    }
    if (kind === "paper") {
      ctx.fillStyle = "rgb(206,208,212)";
      ctx.beginPath(); ctx.arc(hx + 12, hy - 5, 5, 0, Math.PI * 2); ctx.fill();
      ctx.strokeStyle = "rgb(58,48,40)"; ctx.lineWidth = 1.6;
      ctx.beginPath(); ctx.arc(hx - 8, hy - 1 + (raged ? 2.5 : 0), 5.6, 0, Math.PI * 2); ctx.stroke();
      ctx.beginPath(); ctx.arc(hx + 3, hy - 2, 4.6, 0, Math.PI * 2); ctx.stroke();
    } else if (kind !== "cone" && kind !== "bucket" && kind !== "pole" && kind !== "snorkel") {
      for (let i = 0; i < 4; i++) {
        const dx = -3 + i * 4.5;
        drawPolyline(ctx, [[hx + dx, hy - 14], [hx + dx - 1 + i, hy - 20], [hx + dx + 2, hy - 23]], "rgb(46,42,34)", 1.7);
      }
    }

    // 头饰
    if (kind === "cone") {
      const cxC = hx - 1, byC = hy - 13;
      drawPoly(ctx, [[cxC - 20, byC + 1], [cxC + 18, byC - 1], [cxC + 14, byC + 6], [cxC - 17, byC + 6]], rgb(withFlash([218, 98, 24], flash)), "rgb(92,38,10)", 1.8);
      const cone = [[cxC - 15, byC + 2], [cxC + 13, byC + 1], [cxC + 2, byC - 29], [cxC - 3, byC - 29]];
      const cg = ctx.createLinearGradient(cxC - 14, byC, cxC + 13, byC);
      cg.addColorStop(0, rgb(withFlash([255, 178, 76], flash)));
      cg.addColorStop(0.5, rgb(withFlash([246, 122, 28], flash)));
      cg.addColorStop(1, rgb(withFlash([186, 76, 16], flash)));
      drawPoly(ctx, cone, cg, "rgb(92,38,10)", 2.0);
      drawPoly(ctx, [[cxC - 9.5, byC - 10], [cxC + 7.8, byC - 11], [cxC + 5.4, byC - 17], [cxC - 7.4, byC - 16]], "rgb(246,244,236)");
    } else if (kind === "bucket") {
      const cxB = hx - 1, byB = hy - 13;
      const body = [[cxB - 16, byB + 2], [cxB + 16, byB], [cxB + 14, byB - 23], [cxB - 14, byB - 22]];
      const bg = ctx.createLinearGradient(cxB - 16, byB, cxB + 16, byB);
      bg.addColorStop(0, rgb(withFlash([116, 122, 132], flash)));
      bg.addColorStop(0.32, rgb(withFlash([218, 224, 234], flash)));
      bg.addColorStop(0.7, rgb(withFlash([136, 142, 152], flash)));
      bg.addColorStop(1, rgb(withFlash([88, 94, 104], flash)));
      drawPoly(ctx, body, bg, "rgb(54,58,66)", 2.0);
      drawPoly(ctx, [[cxB + 1, byB - 15], [cxB + 8, byB - 13], [cxB + 6, byB - 5], [cxB + 2, byB - 7]], rgb(withFlash([196, 52, 44], flash)));
      ctx.beginPath(); ctx.ellipse(cxB, byB - 22.5, 14.5, 3.5, 0, 0, Math.PI * 2);
      ctx.fillStyle = "rgb(176,182,192)"; ctx.fill(); ctx.strokeStyle = "rgb(54,58,66)"; ctx.lineWidth = 1.8; ctx.stroke();
      drawPolyline(ctx, [[cxB - 14, byB - 12], [cxB - 17, byB + 5], [cxB - 3, byB + 8], [cxB + 10, byB - 4]], "rgb(72,76,84)", 2.0);
    } else if (kind === "pole") {
      drawPoly(ctx, [[hx + 6, hy - 14], [hx + 24, hy - 10], [hx + 20, hy - 2], [hx + 10, hy - 4]], "rgb(108,66,36)");
      fillRR(ctx, hx - 15.5, hy - 13, 31, 5.5, 2, "#fff", "rgb(46,36,32)", 1.4);
      ctx.fillStyle = "rgb(214,48,42)";
      ctx.fillRect(hx - 14.5, hy - 11.2, 29, 2.2);
    } else if (kind === "snorkel") {
      // 潜水镜与黄色呼吸管
      fillRR(ctx, hx - 15, hy - 9, 29, 14, 5, "rgb(28,44,54)", "rgb(28,44,54)", 2.2);
      fillRR(ctx, hx - 13, hy - 7, 25, 10, 4, "rgb(132,206,236)");
      fillRR(ctx, hx - 15, hy - 9, 29, 14, 5, null, "rgb(28,44,54)", 2.2);
      drawPolyline(ctx, [[hx + 14, hy + 11], [hx + 20, hy + 6], [hx + 20, hy - 22]], "rgb(40,50,58)", 4.4);
      drawPolyline(ctx, [[hx + 14, hy + 11], [hx + 20, hy + 6], [hx + 20, hy - 22]], "rgb(250,202,66)", 2.2);
      ctx.beginPath(); ctx.arc(hx + 20, hy - 23, 3.4, 0, Math.PI * 2); ctx.fillStyle = "rgb(40,50,58)"; ctx.fill();
      ctx.beginPath(); ctx.arc(hx + 20, hy - 23, 2.2, 0, Math.PI * 2); ctx.fillStyle = "rgb(250,202,66)"; ctx.fill();
    }

    gear(ctx, hx, hy, kind, swing, raged);

    // 前手臂与道具
    const shF = kind === "giant" ? [x + 9, zy - 8 + bob] : [x + 5 + hunch * 0.3, zy - 6 + bob];
    const elF = kind === "giant" ? [x - 8, zy - 2 + bob] : [x - 12, zy + 1 + bob - reach * 0.3];
    const hdF = kind === "giant" ? [x - 24, zy + 2 + bob] : [x - 28, zy + 3 + bob - reach * 0.7];
    shadedCapsule(ctx, shF, elF, kind === "giant" ? 7.2 : 5.2, kind === "giant" ? 6.2 : 4.4, pal.coat, pal.coatD, pal.coatL, pal.coatO);
    shadedCapsule(ctx, elF, hdF, kind === "giant" ? 6.0 : 4.0, kind === "giant" ? 5.2 : 3.4, pal.skin, pal.skinD, pal.skinL, pal.skinO);
    drawZombieHand(ctx, hdF[0], hdF[1], pal, kind === "giant" ? 1.15 : 0.95);

    if (kind === "flag") {
      const fx = hdF[0] - 4, fy = hdF[1] + 6;
      shadedCapsule(ctx, [fx, fy + 8], [fx, fy - 76], 2.5, 2.2, [172, 124, 72], [104, 68, 34], [224, 182, 122], [52, 32, 14], flash);
      const w1 = Math.sin(t * 6) * 2.5, w2 = Math.cos(t * 6) * 3.2;
      drawPoly(ctx, [[fx + 2, fy - 75], [fx + 19, fy - 73 + w1], [fx + 36, fy - 70 + w2], [fx + 30, fy - 62 + w2], [fx + 35, fy - 54 + w2], [fx + 18, fy - 56 + w1], [fx + 2, fy - 55]],
        rgb(withFlash([208, 48, 44], flash)), "rgb(92,18,18)", 1.8);
      shadedOval(ctx, fx + 17, fy - 65 + w1 * 0.7, 6.2, 4.6, [244, 152, 172], [186, 88, 112], [255, 210, 222], [108, 40, 56], 0, flash, false, 1.2);
    } else if (kind === "paper") {
      if (!raged) {
        const nx = hdF[0] - 24, ny = hdF[1] - 20;
        fillRR(ctx, nx, ny, 28, 36, 2, rgb(withFlash([240, 234, 214], flash)), "rgb(58,50,40)", 2);
        ctx.fillStyle = "rgb(72,68,60)"; ctx.fillRect(nx + 4, ny + 4, 20, 4.5);
        ctx.fillStyle = "rgb(132,152,116)"; ctx.fillRect(nx + 4, ny + 11, 9, 10);
        for (let i = 0; i < 4; i++) drawLine(ctx, nx + 15, ny + 12 + i * 4, nx + 24, ny + 12 + i * 4, "rgb(138,132,118)", 1.5);
        drawZombieHand(ctx, hdF[0] - 6, hdF[1] + 1, pal, 0.9);
      } else {
        for (let i = 0; i < 4; i++) {
          const k = (t * 1.5 + i * 0.25) % 1;
          const px = x - 26 - i * 8 + k * 7, py = zy - 24 + k * 54;
          drawPoly(ctx, [[px, py], [px + 6, py - 2], [px + 3, py + 5]], "rgb(242,236,216)");
        }
      }
    } else if (kind === "giant") {
      const ang = eating
        ? (smash < 0.78 ? 2.15 + (3.95 - 2.15) * smash / 0.78 : 3.95 - (3.95 - 1.85) * (smash - 0.78) / 0.22)
        : 2.25 + 0.08 * Math.sin(t * 2.2);
      const ca = Math.cos(ang), sa = Math.sin(ang);
      const ex = hdF[0] + ca * 56, ey = hdF[1] + sa * 56;
      shadedCapsule(ctx, [hdF[0] - ca * 10, hdF[1] - sa * 10], [ex, ey], 4.6, 6.4, [138, 92, 48], [78, 48, 22], [192, 144, 88], [42, 24, 10], flash);
      const ax = hdF[0] + ca * 46, ay = hdF[1] + sa * 46;
      const a0 = [ax + sa * 13, ay - ca * 13], a1 = [ax - sa * 13, ay + ca * 13];
      shadedCapsule(ctx, a0, a1, 3.0, 3.0, [124, 80, 40], [68, 42, 18], [178, 128, 76], [38, 22, 10], flash);
      for (const pt of [a0, a1]) {
        shadedOval(ctx, pt[0] + ca * 3.5, pt[1] + sa * 3.5, 3.4, 3.4, [138, 206, 214], [68, 128, 142], [222, 250, 255], [34, 68, 78], 0, flash, false, 1.2);
      }
    }
    ctx.restore();

    if (showHp && hpRatio < 0.999) {
      const w = Math.round(40 * (1 + (size - 1) * 0.8));
      const top = Math.max(BOARD_Y + 2, feet - (size === 1 ? 120 : 124 * size) + (kind === "giant" ? 12 : 0));
      fillRR(ctx, x - w * 0.5 - 1, top - 1, w + 2, 7, 3, "rgb(46,26,22)");
      fillRR(ctx, x - w * 0.5, top, w, 5, 2, "rgb(78,40,34)");
      const fw = Math.max(1, w * Math.max(0, hpRatio));
      const hc = hpRatio > 0.5 ? "rgb(96,196,72)" : (hpRatio > 0.25 ? "rgb(255,214,92)" : "rgb(206,66,54)");
      fillRR(ctx, x - w * 0.5, top, fw, 5, 2, hc);
    }
  }

  // ---------------- 缓存前院背景、主菜单背景与卡包植物缩略图 ----------------
  function seededRandom(seed) {
    let s = seed >>> 0;
    return function () {
      s = (s * 1664525 + 1013904223) >>> 0;
      return s / 4294967296;
    };
  }

  function makeBackground(pool = false) {
    const c = document.createElement("canvas");
    c.width = SCREEN_W;
    c.height = SCREEN_H;
    const ctx = c.getContext("2d");
    const rnd = seededRandom(42);

    // 1. 蓝天白云与后院木栅栏
    vgrad(ctx, 0, 0, SCREEN_W, BOARD_Y + 8, "rgb(118,196,246)", "rgb(182,228,252)");
    for (const [cx, cy, r] of [[980, 32, 26], [1012, 28, 32], [1044, 34, 24], [620, 24, 22], [648, 22, 28]]) {
      ctx.beginPath(); ctx.arc(cx, cy, r, 0, Math.PI * 2); ctx.fillStyle = "rgb(245,252,255)"; ctx.fill();
    }
    for (let bx = 180; bx < 1140; bx += 56) {
      const bh = 36 + rnd() * 22;
      ctx.beginPath(); ctx.arc(bx, 74, bh, 0, Math.PI * 2); ctx.fillStyle = "rgb(58,122,44)"; ctx.fill();
      ctx.beginPath(); ctx.arc(bx - 8, 66, bh * 0.78, 0, Math.PI * 2); ctx.fillStyle = "rgb(78,148,54)"; ctx.fill();
    }
    const fTop = 56, fBot = BOARD_Y - 10;
    ctx.fillStyle = "rgb(112,74,42)";
    ctx.fillRect(168, fTop + 14, 956, 8);
    ctx.fillRect(168, fBot - 18, 956, 8);
    for (let px = 174; px < 1120; px += 26) {
      const w = 22, ty = fTop + (px % 3) * 2;
      const sh = Math.round((rnd() - 0.5) * 16);
      const pts = [[px, fBot], [px, ty + 8], [px + w * 0.5, ty], [px + w, ty + 8], [px + w, fBot]];
      drawPoly(ctx, pts, `rgb(${168 + sh},${122 + sh},${76 + (sh >> 1)})`, "rgb(96,62,34)", 1.8);
      drawLine(ctx, px + 3, ty + 8, px + 3, fBot, `rgb(${196 + sh},${150 + sh},98)`, 2);
    }
    for (let bx = 196; bx < 1128; bx += 22 + rnd() * 10) {
      const r = 20 + rnd() * 8, by = BOARD_Y - 4 - rnd() * 6;
      ctx.beginPath(); ctx.arc(bx, by, r + 3, 0, Math.PI * 2); ctx.fillStyle = "rgb(36,88,26)"; ctx.fill();
      ctx.beginPath(); ctx.arc(bx, by - 1, r, 0, Math.PI * 2); ctx.fillStyle = "rgb(62,136,40)"; ctx.fill();
      ctx.beginPath(); ctx.arc(bx - 5, by - 7, r * 0.58, 0, Math.PI * 2); ctx.fillStyle = "rgb(96,176,58)"; ctx.fill();
      if (rnd() < 0.36) {
        const fx = bx + (rnd() - 0.5) * 20, fy = by - 2 - rnd() * 8;
        ctx.beginPath(); ctx.arc(fx, fy, 4, 0, Math.PI * 2); ctx.fillStyle = "rgb(255,248,224)"; ctx.fill();
        ctx.beginPath(); ctx.arc(fx, fy, 2, 0, Math.PI * 2); ctx.fillStyle = "rgb(255,196,46)"; ctx.fill();
      }
    }

    // 2. 右侧水泥人行道与马路
    const sx = BOARD_RIGHT + 8, sTop = BOARD_Y - 12, sH = BOARD_H + 24;
    hgrad(ctx, sx, sTop, 40, sH, "rgb(186,184,176)", "rgb(164,162,154)");
    for (let y = sTop; y < sTop + sH; y += 58) {
      drawLine(ctx, sx, y, sx + 40, y, "rgb(132,130,122)", 2);
      drawLine(ctx, sx, y + 2, sx + 40, y + 2, "rgb(206,204,196)", 1);
    }
    ctx.fillStyle = "rgb(138,136,130)"; ctx.fillRect(sx + 40, sTop, 8, sH);
    drawLine(ctx, sx + 40, sTop, sx + 40, sTop + sH, "rgb(212,210,202)", 2);
    const rx = sx + 48;
    hgrad(ctx, rx, 0, SCREEN_W - rx, SCREEN_H, "rgb(72,76,84)", "rgb(58,62,70)");
    for (let y = 40; y < SCREEN_H - 40; y += 86) {
      fillRR(ctx, SCREEN_W - 12, y, 5, 42, 2, "rgb(218,184,72)");
    }

    // 3. 中央 9x5 交错修剪草坪（泳池关卡改为石砖池岸与两行泳池水面）
    if (!pool) {
    fillRR(ctx, BOARD_X - 10, BOARD_Y - 4, BOARD_W + 20, BOARD_H + 18, 10, "rgb(42,74,26)");
    fillRR(ctx, BOARD_X - 10, BOARD_Y - 8, BOARD_W + 20, BOARD_H + 18, 9, "rgb(106,74,42)");
    fillRR(ctx, BOARD_X - 7, BOARD_Y - 5, BOARD_W + 14, BOARD_H + 12, 7, "rgb(64,118,38)");
    const rowTones = [
      [[122, 198, 66], [108, 184, 56]],
      [[110, 186, 56], [96, 172, 48]],
      [[124, 200, 68], [110, 186, 58]],
      [[108, 184, 54], [94, 170, 46]],
      [[120, 196, 64], [106, 182, 54]],
    ];
    for (let r = 0; r < ROWS; r++) {
      const y0 = BOARD_Y + r * CELL_H;
      for (let col = 0; col < COLS; col++) {
        const x0 = BOARD_X + col * CELL_W;
        const base = rowTones[r][(r + col) % 2];
        vgrad(ctx, x0, y0, CELL_W, CELL_H, rgb(mix(base, [176, 236, 102], 0.14)), rgb(mix(base, [58, 122, 30], 0.14)));
        for (let i = 0; i < 10; i++) {
          const gx = x0 + 6 + rnd() * (CELL_W - 12);
          const gy = y0 + 12 + rnd() * (CELL_H - 18);
          const bc = rgb(mix(base, rnd() < 0.55 ? [186, 242, 112] : [56, 124, 28], 0.28));
          for (const k of [-2, 0, 2]) drawLine(ctx, gx + k, gy, gx + k * 1.6, gy - 4 - rnd() * 4, bc, 1);
        }
      }
      if (r > 0) {
        drawLine(ctx, BOARD_X, y0, BOARD_RIGHT, y0, "rgb(76,142,38)", 1);
        drawLine(ctx, BOARD_X, y0 + 1, BOARD_RIGHT, y0 + 1, "rgb(144,214,84)", 1);
      }
    }
    ctx.fillStyle = "rgba(20,52,14,0.16)";
    ctx.fillRect(BOARD_X, BOARD_Y, BOARD_W, 14);
    } else {
      drawPoolBoard(ctx, rnd);
    }

    // 4. 左侧红瓦房屋、百叶花箱窗户、木门与青石板小径
    const top = BOARD_Y - 16, bot = BOARD_BOTTOM + 10;
    const pX = 148, pW = BOARD_X - 156;
    hgrad(ctx, pX, top + 6, pW, bot - top - 8, "rgb(152,146,134)", "rgb(176,170,156)");
    let py = top + 10, ri = 0;
    while (py < bot - 10) {
      const sh = 38 + (ri % 3) * 8;
      const split = pX + (ri % 2 === 0 ? 34 : 48);
      for (const [bx, bw] of [[pX + 4, split - pX - 6], [split + 2, pX + pW - split - 6]]) {
        const bh = Math.min(sh - 4, bot - py - 6);
        if (bh < 10 || bw < 10) continue;
        const tone = Math.round((rnd() - 0.5) * 20);
        fillRR(ctx, bx + 1, py + 2, bw, bh, 7, "rgb(112,108,98)");
        fillRR(ctx, bx, py, bw, bh, 7, `rgb(${178 + tone},${172 + tone},${158 + tone})`);
      }
      py += sh; ri++;
    }
    hgrad(ctx, 0, 74, 148, bot - 74, "rgb(232,214,182)", "rgb(206,186,152)");
    for (let y = 88; y < bot; y += 18) {
      drawLine(ctx, 0, y, 148, y, "rgb(176,156,124)", 2);
      drawLine(ctx, 0, y + 2, 148, y + 2, "rgb(244,230,202)", 1);
    }
    ctx.fillStyle = "rgba(28,24,18,0.2)"; ctx.fillRect(148, top + 6, 16, bot - top);
    ctx.fillStyle = "rgb(242,236,222)"; ctx.fillRect(138, 84, 10, bot - 84);
    drawLine(ctx, 138, 84, 138, bot, "rgb(164,152,132)", 2);

    // 红瓦屋檐
    drawPoly(ctx, [[0, 7], [168, 7], [162, 109], [0, 121]], "rgb(88,34,24)");
    drawPoly(ctx, [[0, 0], [168, 0], [162, 102], [0, 114]], "rgb(166,68,46)");
    for (let ry = 14; ry < 104; ry += 20) {
      for (let rx2 = -8 + (ry % 16); rx2 < 156; rx2 += 22) {
        fillRR(ctx, rx2, ry + 2, 20, 18, 6, "rgb(132,48,32)");
        fillRR(ctx, rx2, ry, 20, 18, 6, "rgb(184,78,54)");
      }
    }
    drawLine(ctx, 0, 112, 162, 100, "rgb(238,228,208)", 6);

    // 窗户 + 花箱
    for (const row of [0, 2]) {
      const wy = laneCenter(row) + 18, wx = 78, ww = 52, wh = 62;
      for (const sx2 of [wx - 13, wx + ww + 2]) {
        fillRR(ctx, sx2, wy + 2, 11, wh - 4, 2, "rgb(58,104,54)");
        for (let ly = wy + 7; ly < wy + wh - 4; ly += 6) drawLine(ctx, sx2 + 2, ly, sx2 + 9, ly, "rgb(38,72,34)", 1);
      }
      fillRR(ctx, wx - 4, wy - 4, ww + 8, wh + 8, 4, "rgb(124,84,48)");
      vgrad(ctx, wx, wy, ww, wh, "rgb(164,214,242)", "rgb(218,240,250)");
      drawLine(ctx, wx + ww * 0.5, wy, wx + ww * 0.5, wy + wh, "rgb(242,236,220)", 4);
      drawLine(ctx, wx, wy + wh * 0.5, wx + ww, wy + wh * 0.5, "rgb(242,236,220)", 4);
      fillRR(ctx, wx, wy, ww, wh, 3, null, "rgb(244,238,224)", 3);
      fillRR(ctx, wx - 6, wy + wh + 2, ww + 12, 13, 3, "rgb(138,88,48)", "rgb(92,56,28)", 2);
      for (const [fxOff, fc] of [[6, "rgb(238,72,68)"], [18, "rgb(255,206,56)"], [31, "rgb(242,96,128)"], [44, "rgb(255,212,62)"], [54, "rgb(236,74,66)"]]) {
        ctx.beginPath(); ctx.arc(wx - 6 + fxOff, wy + wh, 5, 0, Math.PI * 2); ctx.fillStyle = "rgb(62,138,42)"; ctx.fill();
        ctx.beginPath(); ctx.arc(wx - 6 + fxOff, wy + wh - 2, 3.5, 0, Math.PI * 2); ctx.fillStyle = fc; ctx.fill();
      }
    }

    // 门与迎宾地垫
    const dx = 14, dy = BOARD_BOTTOM - 148, dw = 76, dh = 136;
    fillRR(ctx, dx - 6, dy - 6, dw + 12, dh + 12, 10, "rgb(242,236,222)", "rgb(148,136,116)", 2);
    vgrad(ctx, dx, dy, dw, dh, "rgb(146,88,48)", "rgb(112,64,34)");
    fillRR(ctx, dx, dy, dw, dh, 4, null, "rgb(78,44,22)", 3);
    vgrad(ctx, dx + 14, dy + 14, dw - 28, 38, "rgb(255,232,162)", "rgb(232,186,98)");
    fillRR(ctx, dx + 14, dy + 14, dw - 28, 38, 4, null, "rgb(86,48,24)", 3);
    ctx.beginPath(); ctx.arc(dx + dw - 11, dy + dh * 0.5 + 10, 4.5, 0, Math.PI * 2); ctx.fillStyle = "rgb(242,202,78)"; ctx.fill();
    fillRR(ctx, 98, dy + dh * 0.5 + 14, 44, 72, 5, "rgb(168,118,68)", "rgb(108,70,36)", 3);

    // 5. 底部树篱暗边
    vgrad(ctx, 0, BOARD_BOTTOM + 6, SCREEN_W, SCREEN_H - BOARD_BOTTOM - 6, "rgb(32,62,24)", "rgb(18,36,14)");
    for (let bx = 8; bx < SCREEN_W + 24; bx += 20 + rnd() * 10) {
      const r = 18 + rnd() * 10, by = BOARD_BOTTOM + 10 + rnd() * 8;
      ctx.beginPath(); ctx.arc(bx, by, r, 0, Math.PI * 2); ctx.fillStyle = "rgb(38,78,28)"; ctx.fill();
      ctx.beginPath(); ctx.arc(bx - 4, by - 4, r * 0.62, 0, Math.PI * 2); ctx.fillStyle = "rgb(56,108,38)"; ctx.fill();
    }
    ctx.fillStyle = "rgb(20,40,15)";
    ctx.fillRect(0, BOARD_BOTTOM + 18, SCREEN_W, SCREEN_H - BOARD_BOTTOM - 18);
    drawLine(ctx, 0, BOARD_BOTTOM + 6, SCREEN_W, BOARD_BOTTOM + 6, "rgb(26,52,18)", 3);
    landscape(ctx, pool);
    return c;
  }

  function landscape(ctx, pool) {
    const rnd = seededRandom(79);
    function blossom(x, y, color, radius) {
      for (let i = 0; i < 5; i++) {
        const a = i*Math.PI*2/5;
        pin(ctx, x+radius*Math.cos(a), y+radius*Math.sin(a), radius, color);
      }
      pin(ctx, x, y, radius*0.9, [228,136,37]);
    }
    for (let row = 0; row < ROWS; row++) {
      if (pool && WATER_ROWS.includes(row)) continue;
      for (let col = 0; col < COLS; col++) {
        for (let i = 0; i < 4; i++) {
          const x = BOARD_X + col*CELL_W + 10 + rnd()*(CELL_W-20);
          const y = BOARD_Y + row*CELL_H + [16,23,CELL_H-11][Math.floor(rnd()*3)] + rnd()*10-5;
          for (const side of [-1,1]) {
            const dy = 5 + rnd()*5;
            drawLine(ctx, x, y, x+5*side, y-dy, "#4b9639", 3);
            drawLine(ctx, x, y-2, x+5*side, y-dy, "#8fc94d", 2);
          }
        }
      }
    }
    for (const edge of [129,702]) {
      for (let x = 241; x < 1100; x += 17) {
        const y = edge + rnd()*10 - 5;
        for (const s of [-1,1]) {
          plumpLeaf(ctx, x, y, -1.6+s*0.95, 14, 10, [90,162,49], [46,115,45], [163,212,74], [39,99,38]);
        }
        if (rnd()<0.28) blossom(x, y-1, [255,244,187], 2);
      }
    }
    for (const y of [275,499]) {
      for (let i=0; i<5; i++) blossom(79+12*i, y-6*(i%2), i%2 ? [255,111,91] : [255,228,116], 3);
    }
  }

  function drawPoolBoard(ctx, rnd) {
    const outerX = BOARD_X - 10, outerY = BOARD_Y - 8, outerW = BOARD_W + 20, outerH = BOARD_H + 18;
    fillRR(ctx, outerX, outerY + 5, outerW, outerH, 10, "rgb(44,38,30)");
    fillRR(ctx, outerX, outerY, outerW, outerH, 9, "rgb(126,112,90)");
    const deck = { x: outerX + 3, y: outerY + 3, w: outerW - 6, h: outerH - 6 };
    vgrad(ctx, deck.x, deck.y, deck.w, deck.h, "rgb(208,198,176)", "rgb(176,164,140)");
    let rowI = 0;
    for (let y = deck.y; y < deck.y + deck.h; y += 24) {
      const off = rowI % 2 === 0 ? 0 : 30;
      for (let x = deck.x + off - 60; x < deck.x + deck.w; x += 66) {
        const tx = Math.max(x, deck.x), ty = y;
        const tw = Math.min(x + 62, deck.x + deck.w) - tx;
        const th = Math.min(21, deck.y + deck.h - ty);
        if (tw > 8 && th > 6) fillRR(ctx, tx, ty, tw, th, 3, "rgb(222,212,190)", "rgb(160,148,126)", 1);
      }
      rowI++;
    }
    const grassTones = [
      [[116, 192, 66], [102, 178, 56]],
      [[106, 182, 58], [92, 168, 50]],
      [[112, 188, 62], [98, 174, 54]],
    ];
    [0, 1, 4].forEach((r, gi) => {
      const y0 = BOARD_Y + r * CELL_H;
      for (let c = 0; c < COLS; c++) {
        const x0 = BOARD_X + c * CELL_W;
        const base = grassTones[gi % grassTones.length][(r + c) % 2];
        vgrad(ctx, x0, y0, CELL_W, CELL_H, rgb(mix(base, [176, 236, 102], 0.14)), rgb(mix(base, [58, 122, 30], 0.14)));
        for (let i = 0; i < 10; i++) {
          const gx = x0 + 6 + rnd() * (CELL_W - 12);
          const gy = y0 + 12 + rnd() * (CELL_H - 18);
          const bc = rgb(mix(base, rnd() < 0.55 ? [186, 242, 112] : [56, 124, 28], 0.28));
          for (const k of [-2, 0, 2]) drawLine(ctx, gx + k, gy, gx + k * 1.6, gy - 4 - rnd() * 4, bc, 1);
        }
      }
      if (r === 1 || r === 4) {
        drawLine(ctx, BOARD_X, y0, BOARD_RIGHT, y0, "rgb(78,144,40)", 1);
        drawLine(ctx, BOARD_X, y0 + 1, BOARD_RIGHT, y0 + 1, "rgb(146,216,88)", 1);
      }
    });

    const yWater = BOARD_Y + WATER_ROWS[0] * CELL_H;
    const bandH = WATER_ROWS.length * CELL_H;
    fillRR(ctx, BOARD_X - 1, yWater - 1, BOARD_W + 2, bandH + 2, 0, "rgb(108,98,82)");
    vgrad(ctx, BOARD_X, yWater, BOARD_W, bandH, "rgb(232,224,204)", "rgb(198,188,166)");
    for (let x = BOARD_X; x < BOARD_RIGHT; x += CELL_W) drawLine(ctx, x, yWater, x, yWater + bandH, "rgb(162,150,128)", 2);
    for (const yy of [yWater + 5, yWater + bandH - 5]) drawLine(ctx, BOARD_X + 2, yy, BOARD_RIGHT - 2, yy, "rgb(246,240,222)", 2);

    const poolX = BOARD_X + 4, poolY = yWater + 10, poolW = BOARD_W - 8, poolH = bandH - 20;
    vgrad(ctx, poolX, poolY, poolW, poolH, "rgb(92,190,224)", "rgb(28,110,162)");
    const halfH = Math.floor(poolH / WATER_ROWS.length), tileW = Math.floor(poolW / COLS);
    for (let ri = 0; ri < WATER_ROWS.length; ri++) {
      const y0 = poolY + ri * halfH;
      for (let c = 0; c < COLS; c++) {
        const x0 = poolX + c * tileW;
        const even = (ri + c) % 2 === 0;
        vgrad(ctx, x0, y0, tileW, halfH,
          even ? "rgb(112,204,234)" : "rgb(98,190,224)", even ? "rgb(44,144,192)" : "rgb(36,132,180)");
        drawLine(ctx, x0, y0 + 2, x0, y0 + halfH - 2, "rgb(64,156,200)", 1);
      }
    }
    ctx.save();
    ctx.beginPath(); ctx.rect(poolX, poolY, poolW, poolH); ctx.clip();
    ctx.fillStyle = "rgba(0,172,174,.18)";
    ctx.fillRect(poolX, poolY, poolW, poolH);
    for (let band = 0; band < 11; band++) {
      const path = [];
      for (let u = -8; u < poolW+16; u += 4) {
        const v = band*21 + 8*Math.sin(u/31 + band*2.5) + 5*Math.sin(u/15 - band*1.8);
        path.push([poolX+u,poolY+v]);
      }
      drawPolyline(ctx, path, "rgba(106,244,248,.2)", 4);
      drawPolyline(ctx, path, "rgba(189,252,255,.32)", 1);
    }
    vgrad(ctx, poolX, poolY, poolW, 12, "rgba(12,80,124,.46)", "rgba(12,80,124,0)");
    ctx.restore();
    const midY = poolY + halfH;
    for (let i = 0, x = poolX + 12; x < poolX + poolW - 8; x += 24, i++) {
      ctx.beginPath(); ctx.arc(x, midY + 2, 5, 0, Math.PI * 2); ctx.fillStyle = "rgb(20,78,118)"; ctx.fill();
      ctx.beginPath(); ctx.arc(x, midY, 4, 0, Math.PI * 2); ctx.fillStyle = i % 2 === 0 ? "rgb(240,86,70)" : "rgb(246,242,226)"; ctx.fill();
      ctx.beginPath(); ctx.arc(x - 1, midY - 1, 1, 0, Math.PI * 2); ctx.fillStyle = i % 2 === 0 ? "#fff" : "rgb(216,96,82)"; ctx.fill();
    }
    fillRR(ctx, poolX - 2, poolY - 2, poolW + 4, poolH + 4, 6, null, "rgb(24,92,138)", 3);
    fillRR(ctx, poolX, poolY, poolW, poolH, 4, null, "rgb(232,248,255)", 2);
    ctx.fillStyle = "rgba(20,52,14,0.16)";
    ctx.fillRect(BOARD_X, BOARD_Y, BOARD_W, 14);
  }

  function makeNightBackground(day) {
    const c = document.createElement("canvas");
    c.width = SCREEN_W;
    c.height = SCREEN_H;
    const ctx = c.getContext("2d");
    ctx.drawImage(day, 0, 0);
    ctx.globalCompositeOperation = "multiply";
    ctx.fillStyle = "rgb(88,119,191)";
    ctx.fillRect(0,0,SCREEN_W,SCREEN_H);
    ctx.globalCompositeOperation = "lighter";
    ctx.fillStyle = "rgb(6,10,42)";
    ctx.fillRect(0,0,SCREEN_W,SCREEN_H);
    ctx.globalCompositeOperation = "source-over";
    function disc(x, y, r, color) {
      ctx.beginPath(); ctx.arc(x,y,r,0,Math.PI*2);
      ctx.fillStyle = color; ctx.fill();
    }
    function glow(x, y, r, color) {
      const g = ctx.createRadialGradient(x,y,0,x,y,r);
      g.addColorStop(0,color); g.addColorStop(1,"transparent");
      disc(x,y,r,g);
    }
    glow(68,160,72,"#80afff");
    disc(68,160,34,"#a6c0f8");
    disc(68,160,32,"#202654");
    disc(66,161,22,"#fff3b6");
    disc(75,154,20,"#202654");
    for (const [x,y] of [[78,151],[86,164],[68,159]]) disc(x,y,2,"#caecff");
    for (const row of [0,2]) {
      const y = laneCenter(row) + 18;
      glow(104,y+31,94,"rgba(255,153,56,0.48)");
      for (const col of [81,106]) for (const top of [y+3,y+33]) {
        vgrad(ctx,col,top,21,26,"#ffae4e","#ffef9b");
      }
    }
    for (let i=0; i<11; i++) {
      const x = 231 + i*85;
      glow(x,125,22,"rgba(255,180,80,0.5)");
      disc(x,125,4,"#ffe091");
    }
    const rnd = seededRandom(31);
    for (let i=0; i<55; i++) {
      disc(252+rnd()*838,(i%2 ? 132 : 706)+rnd()*12-6,2,i%3 ? "#80b2fc" : "#a38cfc");
    }
    for (let i=0; i<ROWS; i++) {
      const y = BOARD_Y + i*CELL_H;
      drawLine(ctx,BOARD_X,y,BOARD_RIGHT,y,"#467183",1);
    }
    return c;
  }

  function drawMoonlight(ctx, row, t) {
    const y = BOARD_Y + row*CELL_H;
    ctx.save();
    ctx.globalCompositeOperation = "lighter";
    fillRR(ctx,BOARD_X,y+2,BOARD_W,CELL_H-4,9,"rgb(24,39,68)");
    ctx.globalCompositeOperation = "source-over";
    fillRR(ctx,BOARD_X,y+2,BOARD_W,CELL_H-4,9,null,"#86defe",2);
    ctx.fillStyle = "#d7fbff";
    for (let i=0; i<22; i++) {
      const x = BOARD_X+14+(i*157+12*t)%(BOARD_W-28);
      const fy = y+55+40*Math.sin(i*4.3+t*0.9);
      ctx.beginPath(); ctx.arc(x,fy,2+Math.sin(i+t*3),0,Math.PI*2); ctx.fill();
    }
    ctx.fillStyle = "#f7ef7f";
    for (let i=0; i<20; i++) {
      const x = BOARD_X+8+(i*91+14*Math.cos(i+t)+BOARD_W-16)%(BOARD_W-16);
      const fy = BOARD_Y+20+(i*139%(BOARD_H-40))+12*Math.sin(i+t);
      ctx.beginPath(); ctx.arc(x,fy,1.5+Math.cos(i+t*2),0,Math.PI*2); ctx.fill();
    }
    ctx.restore();
  }

  function makePoolBackground() {
    return makeBackground(true);
  }

  function drawPoolWater(ctx, t) {
    const top = BOARD_Y + WATER_ROWS[0] * CELL_H + 10;
    const h = WATER_ROWS.length * CELL_H - 20;
    const x0 = BOARD_X + 4, w = BOARD_W - 8;
    ctx.save();
    ctx.beginPath(); ctx.rect(x0, top, w, h); ctx.clip();
    for (let i = 0; i < 6; i++) {
      const y = 16 + (i * (h - 32)) / 5 + Math.sin(t * 1.3 + i * 1.7) * 3;
      const speed = 26 + i * 6;
      const start = ((t * speed + i * 97) % (w + 160)) - 80;
      for (let seg = 0; seg < 3; seg++) {
        const sx = start + seg * 34;
        if (sx < -30 || sx > w) continue;
        const xa = Math.max(0, sx), xb = Math.min(w, sx + 26);
        if (xb - xa < 4) continue;
        const yy = Math.max(2, Math.min(h - 2, y + Math.sin(t * 2.4 + seg + i) * 2));
        drawLine(ctx, x0 + xa, top + yy, x0 + xb, top + yy, "rgba(196,240,255,0.29)", 2);
      }
    }
    for (let i = 0; i < 14; i++) {
      const px = (i * 113 + 37) % w, py = (i * 57 + 18) % h;
      const pulse = 0.5 + 0.5 * Math.sin(t * 2.6 + i * 1.9);
      if (pulse > 0.55) {
        const alpha = (0.43 * (pulse - 0.55)) / 0.45;
        ctx.beginPath(); ctx.arc(x0 + px, top + py, i % 3 ? 2 : 3, 0, Math.PI * 2);
        ctx.fillStyle = `rgba(236,250,255,${alpha.toFixed(3)})`; ctx.fill();
      }
    }
    ctx.restore();
  }

  function makeMenuBackdrop(drawWoodFrame, drawWell) {
    const c = document.createElement("canvas");
    c.width = SCREEN_W;
    c.height = SCREEN_H;
    const ctx = c.getContext("2d");
    const rnd = seededRandom(77);

    vgrad(ctx, 0, 0, SCREEN_W, 470, "rgb(44,96,168)", "rgb(168,216,208)");
    for (let i = 0; i < 10; i++) {
      const a0 = -Math.PI + (i * Math.PI) / 9.5, a1 = a0 + 0.13;
      drawPoly(ctx, [[600, 180], [600 + Math.cos(a0) * 900, 180 + Math.sin(a0) * 700], [600 + Math.cos(a1) * 900, 180 + Math.sin(a1) * 700]],
        "rgba(255,244,186,0.08)");
    }
    for (const [cx, cy, sc] of [[190, 110, 1], [1010, 125, 1.15], [920, 260, 0.75], [260, 250, 0.8]]) {
      for (const [dx, dy, r] of [[-26, 6, 22], [0, -4, 30], [28, 5, 24], [50, 10, 17]]) {
        ctx.beginPath(); ctx.arc(cx + dx * sc, cy + dy * sc, r * sc, 0, Math.PI * 2); ctx.fillStyle = "rgb(238,248,252)"; ctx.fill();
      }
    }
    drawPoly(ctx, [[24, 390], [24, 275], [156, 275], [156, 390]], "rgb(46,72,62)");
    drawPoly(ctx, [[8, 280], [90, 212], [174, 280]], "rgb(62,42,44)");
    for (const [wx, wy] of [[54, 298], [104, 298]]) {
      fillRR(ctx, wx, wy, 26, 30, 2, "rgb(255,222,116)");
      drawLine(ctx, wx + 13, wy, wx + 13, wy + 30, "rgb(46,72,62)", 2);
      drawLine(ctx, wx, wy + 15, wx + 26, wy + 15, "rgb(46,72,62)", 2);
    }
    for (let tx = 180; tx < 1180; tx += 74) {
      ctx.beginPath(); ctx.arc(tx, 395, 34 + rnd() * 20, 0, Math.PI * 2); ctx.fillStyle = "rgb(52,108,56)"; ctx.fill();
    }
    drawLine(ctx, 830, 368, 1185, 392, "rgb(78,54,34)", 6);
    drawLine(ctx, 830, 394, 1185, 416, "rgb(78,54,34)", 6);
    for (let px = 845; px < 1180; px += 34) {
      const tilt = (rnd() - 0.5) * 10;
      drawLine(ctx, px + tilt, 344, px - tilt, 426, "rgb(108,76,46)", 11);
      drawLine(ctx, px + tilt - 2, 344, px - tilt - 2, 426, "rgb(138,98,60)", 3);
    }
    const hill = (x, y, rx, ry, col) => {
      ctx.beginPath(); ctx.ellipse(x, y, rx, ry, 0, 0, Math.PI * 2); ctx.fillStyle = col; ctx.fill();
    };
    hill(340, 530, 480, 170, "rgb(68,138,42)");
    hill(890, 538, 470, 170, "rgb(62,128,38)");
    hill(600, 635, 720, 220, "rgb(92,172,48)");
    hill(600, 690, 700, 170, "rgb(74,148,38)");

    for (const cxChain of [370, 830]) {
      for (let cyLink = 0; cyLink < 46; cyLink += 11) {
        ctx.strokeStyle = "rgb(42,46,54)"; ctx.lineWidth = 3;
        ctx.beginPath(); ctx.ellipse(cxChain, cyLink + 7, 6, 7.5, 0, 0, Math.PI * 2); ctx.stroke();
      }
    }
    drawWoodFrame(ctx, 284, 34, 632, 184, 18, true);
    drawWell(ctx, 296, 46, 608, 160, 12, "rgb(54,32,16)");
    for (const [lx, ly, la] of [[302, 54, 0.5], [898, 54, 2.6], [306, 202, -0.5], [894, 202, -2.6]]) {
      plumpLeaf(ctx, lx, ly, la, 28, 14);
    }
    return c;
  }

  const iconCache = {};
  function getPlantIcon(kind) {
    if (!iconCache[kind]) {
      const c = document.createElement("canvas");
      c.width = 110;
      c.height = 110;
      const ctx = c.getContext("2d");
      ctx.save();
      // Reserve room for tall crowns and center low-profile water plants.
      const low = kind === "lilypad" || kind === "mine";
      const size = low || kind === "jalapeno" ? 0.95 : 1.01;
      ctx.translate(55, kind === "lilypad" ? 36 : kind === "mine" ? 48 : 57);
      ctx.scale(size, size);
      drawPlant(ctx, kind, 0, 0, 0.35, 1, 0, false, kind === "mine" ? 1 : 0);
      ctx.restore();
      iconCache[kind] = c;
    }
    return iconCache[kind];
  }

  window.PVZArt = {
    SCREEN_W, SCREEN_H, COLS, ROWS, CELL_W, CELL_H, BOARD_X, BOARD_Y, BOARD_W, BOARD_H, BOARD_RIGHT, BOARD_BOTTOM,
    WATER_ROWS,
    laneCenter, fillRR, vgrad, hgrad, drawPoly, drawLine, drawPolyline, plumpLeaf,
    drawFlight, drawCast, drawSun, drawPea, drawFoodIcon, drawShovelIcon, drawMower, drawZombieHead, drawWaterIcon,
    drawPlant, drawBloomLight, drawZombie, makeBackground, makePoolBackground, drawPoolWater, makeNightBackground, drawMoonlight, makeMenuBackdrop, getPlantIcon,
  };
})();
