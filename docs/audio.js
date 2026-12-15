// 程序化 Web Audio 8-bit 音效引擎（自动兼容 iOS / 微信首次触摸解锁）
(function () {
  "use strict";

  class AudioEngine {
    constructor() {
      this.ctx = null;
      this.muted = false;
      this.unlocked = false;
    }

    unlock() {
      if (this.muted) return;
      try {
        const AC = window.AudioContext || window.webkitAudioContext;
        if (!AC) return;
        if (!this.ctx) this.ctx = new AC();
        if (this.ctx.state === "suspended") {
          this.ctx.resume().catch(() => {});
        }
        this.unlocked = true;
      } catch (_) {}
    }

    toggleMute() {
      this.muted = !this.muted;
      return this.muted;
    }

    _tone(startOffset, duration, f0, f1, vol = 0.2, type = "sine") {
      if (!this.ctx || this.muted) return;
      const now = this.ctx.currentTime + startOffset;
      const osc = this.ctx.createOscillator();
      const gain = this.ctx.createGain();
      osc.type = type;
      osc.frequency.setValueAtTime(f0, now);
      if (f1 != null && f1 !== f0) {
        osc.frequency.linearRampToValueAtTime(f1, now + duration);
      }
      gain.gain.setValueAtTime(0.0001, now);
      gain.gain.linearRampToValueAtTime(vol, now + Math.min(0.01, duration * 0.25));
      gain.gain.exponentialRampToValueAtTime(0.0001, now + duration);
      osc.connect(gain);
      gain.connect(this.ctx.destination);
      osc.start(now);
      osc.stop(now + duration + 0.02);
    }

    _noise(startOffset, duration, vol = 0.2, cutoff = 1200) {
      if (!this.ctx || this.muted) return;
      const sr = this.ctx.sampleRate;
      const len = Math.max(1, Math.floor(sr * duration));
      const buf = this.ctx.createBuffer(1, len, sr);
      const data = buf.getChannelData(0);
      for (let i = 0; i < len; i++) {
        data[i] = (Math.random() * 2 - 1) * Math.pow(1 - i / len, 1.8);
      }
      const src = this.ctx.createBufferSource();
      src.buffer = buf;
      const filter = this.ctx.createBiquadFilter();
      filter.type = "lowpass";
      filter.frequency.value = cutoff;
      const gain = this.ctx.createGain();
      gain.gain.value = vol;
      src.connect(filter);
      filter.connect(gain);
      gain.connect(this.ctx.destination);
      src.start(this.ctx.currentTime + startOffset);
    }

    play(name, volume = 1.0) {
      if (this.muted) return;
      if (!this.ctx) this.unlock();
      if (!this.ctx || this.ctx.state === "suspended") return;
      const v = Math.max(0.05, Math.min(1.0, volume));

      switch (name) {
        case "plant":
          this._tone(0, 0.11, 320, 620, 0.22 * v, "sine");
          break;
        case "shoot":
          this._tone(0, 0.07, 880, 480, 0.10 * v, "square");
          break;
        case "hit":
          this._noise(0, 0.06, 0.18 * v, 1400);
          this._tone(0, 0.06, 180, 110, 0.14 * v, "sine");
          break;
        case "sun":
          this._tone(0.00, 0.07, 880, 880, 0.16 * v, "sine");
          this._tone(0.06, 0.07, 1174, 1174, 0.16 * v, "sine");
          this._tone(0.12, 0.11, 1568, 1568, 0.15 * v, "sine");
          break;
        case "explode":
          this._noise(0, 0.52, 0.42 * v, 650);
          this._tone(0, 0.50, 92, 36, 0.28 * v, "sine");
          break;
        case "mower":
          this._noise(0, 0.85, 0.18 * v, 700);
          this._tone(0, 0.85, 72, 112, 0.18 * v, "square");
          break;
        case "wave":
          this._tone(0.00, 0.32, 138, 132, 0.18 * v, "sawtooth");
          this._tone(0.32, 0.42, 110, 102, 0.18 * v, "sawtooth");
          break;
        case "error":
          this._tone(0, 0.13, 180, 140, 0.16 * v, "square");
          break;
        case "eat":
          this._noise(0, 0.07, 0.20 * v, 1100);
          this._tone(0, 0.07, 150, 95, 0.12 * v, "square");
          break;
        case "chomp":
          this._noise(0.00, 0.08, 0.30 * v, 1100);
          this._tone(0.00, 0.08, 145, 85, 0.20 * v, "square");
          this._noise(0.09, 0.10, 0.34 * v, 900);
          this._tone(0.09, 0.10, 115, 62, 0.22 * v, "square");
          break;
        case "jump":
          this._tone(0, 0.20, 300, 760, 0.14 * v, "square");
          break;
        case "fire":
          this._noise(0, 0.65, 0.36 * v, 1000);
          this._tone(0, 0.65, 220, 88, 0.16 * v, "sawtooth");
          break;
        case "food":
          this._tone(0.00, 0.06, 660, 660, 0.15 * v, "sine");
          this._tone(0.06, 0.06, 880, 880, 0.15 * v, "sine");
          this._tone(0.12, 0.06, 1100, 1100, 0.15 * v, "sine");
          this._tone(0.18, 0.13, 1320, 1760, 0.15 * v, "sine");
          break;
        case "lose":
          this._tone(0.00, 0.28, 330, 300, 0.20 * v, "sawtooth");
          this._tone(0.28, 0.28, 262, 245, 0.20 * v, "sawtooth");
          this._tone(0.56, 0.55, 196, 146, 0.22 * v, "sawtooth");
          break;
        case "win":
          this._tone(0.00, 0.13, 523, 523, 0.18 * v, "sine");
          this._tone(0.13, 0.13, 659, 659, 0.18 * v, "sine");
          this._tone(0.26, 0.13, 784, 784, 0.18 * v, "sine");
          this._tone(0.39, 0.42, 1046, 1046, 0.20 * v, "sine");
          break;
      }
    }
  }

  window.PVZAudio = AudioEngine;
})();
