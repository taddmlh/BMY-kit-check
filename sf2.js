// SoundFont 2 reader, loudness maths and a Web Audio drum player. No dependencies.
// The player and the velocity chart use the same functions, so the chart shows what you hear.
(function (root) {
  const db = x => 20 * Math.log10(Math.max(x, 1e-9));
  const amp = d => Math.pow(10, d / 20);
  const tcSec = tc => Math.pow(2, tc / 1200);

  // ---------- file ----------
  function parse(buf) {
    const dv = new DataView(buf), u8 = new Uint8Array(buf);
    const id = o => String.fromCharCode(u8[o], u8[o + 1], u8[o + 2], u8[o + 3]);
    const str = (o, n) => { let s = ''; for (let i = 0; i < n && u8[o + i]; i++) s += String.fromCharCode(u8[o + i]); return s.trim(); };
    if (buf.byteLength < 12 || id(0) !== 'RIFF' || id(8) !== 'sfbk') throw new Error('This is not a SoundFont (.sf2) file.');
    const ck = {}; let info = '';
    for (let o = 12; o + 8 <= buf.byteLength;) {
      const n = dv.getUint32(o + 4, true), t = id(o);
      if (t === 'LIST') {
        for (let p = o + 12; p + 8 <= Math.min(o + 8 + n, buf.byteLength);) {
          const m = dv.getUint32(p + 4, true); ck[id(p)] = { o: p + 8, n: m }; p += 8 + m + (m & 1);
        }
      }
      o += 8 + n + (n & 1);
    }
    for (const k of ['smpl', 'phdr', 'pbag', 'pgen', 'inst', 'ibag', 'igen', 'shdr']) if (!ck[k]) throw new Error('The file is missing its "' + k + '" section, so it can\'t be played.');
    if (ck.ICMT) info = str(ck.ICMT.o, ck.ICMT.n);
    const rows = (c, size, f) => { const a = [], k = ck[c]; if (!k) return a; for (let i = 0; i + size <= k.n; i += size) a.push(f(k.o + i)); return a; };
    const u16 = o => dv.getUint16(o, true), i16 = o => dv.getInt16(o, true), u32 = o => dv.getUint32(o, true);
    const bag = o => ({ g: u16(o), m: u16(o + 2) });
    const gen = o => ({ op: u16(o), v: i16(o + 2), lo: u8[o + 2], hi: u8[o + 3], u: u16(o + 2) });
    const mod = o => ({ src: u16(o), dst: u16(o + 2), amt: i16(o + 4), asrc: u16(o + 6), tr: u16(o + 8) });
    const phdr = rows('phdr', 38, o => ({ name: str(o, 20), prog: u16(o + 20), bank: u16(o + 22), bag: u16(o + 24) }));
    const pbag = rows('pbag', 4, bag), pgen = rows('pgen', 4, gen), pmod = rows('pmod', 10, mod);
    const inst = rows('inst', 22, o => ({ name: str(o, 20), bag: u16(o + 20) }));
    const ibag = rows('ibag', 4, bag), igen = rows('igen', 4, gen), imod = rows('imod', 10, mod);
    const shdr = rows('shdr', 46, o => ({ name: str(o, 20), start: u32(o + 20), end: u32(o + 24), ls: u32(o + 28), le: u32(o + 32), sr: u32(o + 36), root: u8[o + 40], corr: dv.getInt8(o + 41), type: u16(o + 44) }));
    if (shdr.some(s => s.type & 0x10)) throw new Error('This file uses compressed samples (SF3). Open the .sf2 version.');
    const pcm = new Int16Array(buf, ck.smpl.o, ck.smpl.n >> 1);

    function zones(hdr, bags, gens, mods, i, endOp) {
      const out = []; let glob = { g: {}, m: [] };
      for (let b = hdr[i].bag; b < hdr[i + 1].bag; b++) {
        const g = {}, m = mods.slice(bags[b].m, bags[b + 1] ? bags[b + 1].m : undefined);
        for (let k = bags[b].g; k < bags[b + 1].g; k++) g[gens[k].op] = gens[k];
        if (!g[endOp]) { if (b === hdr[i].bag) glob = { g, m }; continue; }
        const same = (x, y) => x.src === y.src && x.dst === y.dst && x.asrc === y.asrc && x.tr === y.tr;
        out.push({ g: { ...glob.g, ...g }, m: [...glob.m.filter(x => !m.some(y => same(x, y))), ...m] });
      }
      return out;
    }
    const DEF = { src: 0x0502, dst: 48, amt: 960, asrc: 0, tr: 0 };
    const isVelAtt = m => m.dst === 48 && (m.src & 0xff) === 2 && m.asrc === 0;
    function preset(pi) {
      const out = [];
      for (const pz of zones(phdr, pbag, pgen, pmod, pi, 41)) for (const iz of zones(inst, ibag, igen, imod, pz.g[41].u, 53)) {
        const r = (op, z) => z.g[op] ? [z.g[op].lo, z.g[op].hi] : [0, 127];
        const x = (a, b) => [Math.max(a[0], b[0]), Math.min(a[1], b[1])];
        const key = x(r(43, pz), r(43, iz)), vel = x(r(44, pz), r(44, iz));
        if (key[0] > key[1] || vel[0] > vel[1]) continue;
        const val = (op, d) => (iz.g[op] ? iz.g[op].v : d) + (pz.g[op] ? pz.g[op].v : 0);
        const own = (op, d) => iz.g[op] ? iz.g[op].v : d;
        const s = shdr[iz.g[53].u]; if (!s || s.end <= s.start) continue;
        const ms = iz.m.filter(isVelAtt).map(m => ({ ...m }));
        if (!ms.some(m => m.src === DEF.src)) ms.push({ ...DEF });
        for (const m of pz.m.filter(isVelAtt)) { const q = ms.find(k => k.src === m.src); if (q) q.amt += m.amt; else ms.push({ ...m }); }
        out.push({
          key, vel, mods: ms, sample: iz.g[53].u, sr: s.sr,
          a: s.start + own(0, 0) + 32768 * own(4, 0), b: s.end + own(1, 0) + 32768 * own(12, 0),
          pan: Math.max(-500, Math.min(500, val(17, 0))) / 500, att: Math.max(0, val(48, 0)) / 10 * 0.4,
          tune: val(51, 0) * 100 + val(52, 0) + s.corr, scale: val(56, 100), root: own(58, -1) >= 0 ? own(58, -1) : (s.root > 127 ? 60 : s.root),
          cls: own(57, 0), loop: own(54, 0) & 1, fc: val(8, 13500),
          env: { delay: tcSec(val(33, -12000)), attack: tcSec(val(34, -12000)), hold: tcSec(val(35, -12000)), decay: tcSec(val(36, -12000)), sustain: Math.max(0, Math.min(1000, val(37, 0))) / 10, release: tcSec(val(38, -12000)) }
        });
      }
      return out;
    }
    const presets = phdr.slice(0, -1).map((p, i) => ({ i, name: p.name, prog: p.prog, bank: p.bank })).sort((a, b) => b.bank - a.bank || a.prog - b.prog);
    return { pcm, presets, preset, info, bytes: buf.byteLength, samples: shdr.length - 1 };
  }

  // ---------- loudness ----------
  function modDb(m, v) {
    const neg = m.src >> 8 & 1, bi = m.src >> 9 & 1, type = m.src >> 10, i = neg ? 127 - v : v;
    const cc = k => k >= 127 ? 1 : Math.min(1, -(40 / 96) * Math.log10((127 - k) / 127));
    let x = type === 1 ? cc(i) : type === 2 ? 1 - cc(127 - i) : type === 3 ? (i >= 64 ? 1 : 0) : i / 127;
    if (bi) x = 2 * x - 1;
    return m.amt * x / 10;
  }
  const zoneDb = (z, v) => -Math.max(0, z.att + z.mods.reduce((s, m) => s + modDb(m, v), 0));
  const pick = (Z, key, vel) => Z.filter(z => key >= z.key[0] && key <= z.key[1] && vel >= z.vel[0] && vel <= z.vel[1]);
  const rate = (z, key) => Math.pow(2, ((key - z.root) * z.scale + z.tune) / 1200);

  // RMS (mono) of the first 150 ms of what a key and velocity play, plus the peak and the start of the hit
  const memo = new WeakMap();
  function shape(font, zs) {
    if (!zs.length) return null;
    let m = memo.get(font); if (!m) memo.set(font, m = new Map());
    const id = zs.map(z => z.a + ':' + z.b + ':' + z.pan + ':' + z.att).join('|');
    if (m.has(id)) return m.get(id);
    const sr = zs[0].sr, n = Math.max(...zs.map(z => z.b - z.a)), w = Math.min(n, Math.round(.15 * sr)), sum = new Float32Array(w);
    let peak = 0;
    for (const z of zs) {
      const g = amp(-z.att), t = (z.pan + 1) * Math.PI / 4, mono = g * (Math.cos(t) + Math.sin(t)) / 2, len = z.b - z.a;
      for (let i = 0; i < len; i++) { const x = font.pcm[z.a + i] / 32768; if (i < w) sum[i] += x * mono; const p = Math.abs(x) * g; if (p > peak) peak = p; }
    }
    let e = 0, top = 0; for (const x of sum) { e += x * x; if (Math.abs(x) > top) top = Math.abs(x); }
    let on = 0; while (on < w && Math.abs(sum[on]) < top * .1) on++;
    const r = { rms: Math.sqrt(e / Math.round(.15 * sr)), peak, onset: on / sr, dur: n / sr }; m.set(id, r); return r;
  }
  function level(font, Z, key, vel) {               // dB
    const zs = pick(Z, key, vel); if (!zs.length) return null;
    const s = shape(font, zs), d = zs.map(z => zoneDb(z, vel) + z.att);
    return db(s.rms) + d.reduce((a, b) => a + b, 0) / d.length;
  }

  // Perceived loudness (K-weighted, as in LUFS) of one bar of a rock beat, in dB from the level all BMY kits share: 8 dB under GeneralUser Standard 1
  const kw = new Map(), BEAT = [[36, 102, 2], [36, 82, 1], [38, 102, 2], [42, 82, 4], [42, 66, 4]], SHARED = -24;
  function kweight(sr) {
    if (kw.has(sr)) return kw.get(sr);
    let K = Math.tan(Math.PI * 1681.974450955533 / sr), Q = .7071752369554196; const V = Math.pow(10, 3.999843853973347 / 20), B = Math.pow(V, .4996667741545416), a = 1 + K / Q + K * K;
    const s = [(V + B * K / Q + K * K) / a, 2 * (K * K - V) / a, (V - B * K / Q + K * K) / a, 2 * (K * K - 1) / a, (1 - K / Q + K * K) / a];
    K = Math.tan(Math.PI * 38.13547087602444 / sr); Q = .5003270373238773; const h = 1 + K / Q + K * K, r = [1, -2, 1, 2 * (K * K - 1) / h, (1 - K / Q + K * K) / h];
    kw.set(sr, [s, r]); return [s, r];
  }
  function loud(font, Z) {
    let E = 0;
    for (const [key, vel, times] of BEAT) {
      const zs = pick(Z, key, vel); if (!zs.length) return null;
      const sr = zs[0].sr, n = Math.min(Math.round(1.1 * sr), Math.max(...zs.map(z => z.b - z.a))), ch = [new Float32Array(n), new Float32Array(n)], [s, r] = kweight(sr);
      for (const z of zs) { const g = amp(zoneDb(z, vel)), t = (z.pan + 1) * Math.PI / 4, k = [g * Math.cos(t), g * Math.sin(t)]; for (let i = 0, m = Math.min(n, z.b - z.a); i < m; i++) { const x = font.pcm[z.a + i] / 32768; ch[0][i] += x * k[0]; ch[1][i] += x * k[1]; } }
      for (const c of ch) { let a = 0, b = 0, d = 0, e = 0; for (let i = 0; i < n; i++) { const x = c[i], y = s[0] * x + a; a = s[1] * x - s[3] * y + b; b = s[2] * x - s[4] * y; const w = r[0] * y + d; d = r[1] * y - r[3] * w + e; e = r[2] * y - r[4] * w; E += w * w * times / sr; } }
    }
    return 10 * Math.log10(E + 1e-20) - SHARED;
  }

  // a room made from noise: a few early reflections, then a tail that gets duller as it fades.
  // size 0..100: a booth (0.25 s) to a hall (2.4 s)
  const fader = v => Math.pow(v / 100, 2);           // 0..100 to gain: 100 = 0 dB, 50 = -12 dB, 0 = off
  const roomTime = size => .25 + 2.15 * Math.pow(size / 100, 1.5);
  function room(c, size) {
    const sr = c.sampleRate, T = roomTime(size), n = Math.round((T * 1.05 + .06) * sr), b = c.createBuffer(2, n, sr), w = .6 + size / 100 * 1.4; let seed = 7;
    const rnd = () => (seed = (seed * 16807) % 2147483647) / 1073741823.5 - 1;
    for (let ch = 0; ch < 2; ch++) {
      const d = b.getChannelData(ch), pre = Math.round((.004 + size / 100 * .016) * sr); let lp = 0, e = 0;
      for (let i = pre; i < n; i++) { const t = (i - pre) / sr, a = .55 * Math.exp(-t * 5 / T) + .05; lp += a * (rnd() - lp); d[i] = lp * Math.exp(-t * 6.9 / T) * Math.min(1, t / .012); }
      for (const [ms, g] of ch ? [[9, .5], [17, -.4], [26, .3], [39, -.2]] : [[11, .5], [15, -.4], [29, .3], [35, -.2]]) d[Math.round(ms * w / 1000 * sr)] += g * .6;
      const f = Math.min(n, Math.round(.03 * sr)); for (let i = 0; i < f; i++) d[n - 1 - i] *= i / f;
      for (const x of d) e += x * x; const k = 1 / Math.sqrt(e); for (let i = 0; i < n; i++) d[i] *= k;
    }
    return b;
  }

  // ---------- player ----------
  class Player {
    constructor() { this.voices = []; this.trim = {}; this.bus = {}; this.vol = 1; this.fx = { on: true, room: 35, dry: 100, wet: 0, tone: 0, punch: 0 }; }
    start() {                                       // call from a tap
      if (!this.ctx) {
        try { if (navigator.audioSession) navigator.audioSession.type = 'playback'; } catch (e) { }
        this.ctx = new (window.AudioContext || window.webkitAudioContext)({ latencyHint: 'interactive' });
        this.build();
      }
      if (this.ctx.state !== 'running') return this.ctx.resume();
    }
    // mix -> dry + room -> tone -> volume -> peak guard -> speakers
    build() {
      const c = this.ctx, G = () => c.createGain();
      this.mix = G(); this.out = G(); this.out.gain.value = this.vol; this.wet = G(); this.dry = G();
      const shelf = (type, f) => { const b = c.createBiquadFilter(); b.type = type; b.frequency.value = f; return b; };
      this.lo = shelf('lowshelf', 180); this.hi = shelf('highshelf', 4500); this.mix.connect(this.dry); this.dry.connect(this.lo); this.lo.connect(this.hi); this.hi.connect(this.out);
      const cut = this.cut = c.createBiquadFilter(); cut.type = 'highpass'; cut.frequency.value = 220; cut.Q.value = -3;
      this.send = G(); this.send.connect(cut); this.wet.connect(this.lo); this.size = null;
      // peak guard: straight line up to 80 %, then bends to stay under full scale. No look-ahead, so no delay.
      const pre = G(), g = c.createWaveShaper(), n = 8193, q = new Float32Array(n);
      for (let i = 0; i < n; i++) { const x = (i / (n - 1) * 2 - 1) * 4, a = Math.abs(x); q[i] = a <= .8 ? x : Math.sign(x) * (.8 + .19 * Math.tanh((a - .8) / .19)); }
      pre.gain.value = .25; g.curve = q; this.out.connect(pre); pre.connect(g); g.connect(c.destination); this.setFx({});
    }
    setFx(f) {
      Object.assign(this.fx, f); if (!this.mix) return; const x = this.fx, on = x.on ? 1 : 0, t = this.ctx.currentTime, to = (p, v) => p.setTargetAtTime(v, t, .015);
      to(this.lo.gain, -on * x.tone / 50 * 5); to(this.hi.gain, on * x.tone / 50 * 6);
      to(this.dry.gain, on ? fader(x.dry) : 1); to(this.wet.gain, on * fader(x.wet));       // two separate faders
      if (x.room !== this.size) { clearTimeout(this.tm); if (this.size === null) this.resize(); else this.tm = setTimeout(() => this.resize(), 120); }
    }
    resize() {                                      // new room fades in while the old one fades out
      const c = this.ctx, t = c.currentTime, conv = c.createConvolver(), g = c.createGain(), old = this.space; this.size = this.fx.room;
      conv.normalize = false; conv.buffer = room(c, this.size); this.cut.connect(conv); conv.connect(g); g.connect(this.wet); this.space = { conv, g };
      if (old) { g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(1, t + .08); old.g.gain.setValueAtTime(1, t); old.g.gain.linearRampToValueAtTime(0, t + .08); setTimeout(() => { this.cut.disconnect(old.conv); old.g.disconnect(); }, 250); }
    }
    load(font, Z) { this.stop(); this.font = font; this.Z = Z; this.cache = new Map(); this.side = null; }
    addSide(font, Z, gain) { this.side = { font, Z, cache: new Map(), gain }; }      // a second kit played at the same time, like BMY's one-shot sampler
    setVol(v) { this.vol = v; if (this.out) this.out.gain.value = v; }
    setTrim(name, d) { this.trim[name] = d; if (this.bus[name]) this.bus[name].gain.value = amp(d); }
    dest(name) {
      if (!name) return this.mix;
      if (!this.bus[name]) { const g = this.ctx.createGain(); g.gain.value = amp(this.trim[name] || 0); g.connect(this.mix); const s = this.ctx.createGain(); s.gain.value = name === 'Kick' ? .35 : 1; g.connect(s); s.connect(this.send); this.bus[name] = g; }
      return this.bus[name];
    }
    buffer(z, K) {
      const id = z.a + ':' + z.b; let b = K.cache.get(id);
      if (!b) {
        const n = z.b - z.a; b = this.ctx.createBuffer(1, n, z.sr); const d = b.getChannelData(0), p = K.font.pcm;
        for (let i = 0; i < n; i++) d[i] = p[z.a + i] / 32768; K.cache.set(id, b);
      }
      return b;
    }
    // BMY sends the note-off 50 ms after the note-on, so this does too
    hit(key, vel, when, bus, side) {
      const K = side ? this.side : this; if (!K) return 0;
      const c = this.ctx, t = Math.max(when || 0, c.currentTime + .003), zs = pick(K.Z, key, vel), group = z => z.cls ? (side ? 's' : 'm') + z.cls : 0;
      const cls = new Set(zs.map(group).filter(Boolean));
      this.voices = this.voices.filter(v => v.end > c.currentTime);
      for (const v of this.voices) if (v.t < t && cls.has(v.cls)) v.cut.gain.setTargetAtTime(0, t, .004);
      for (const z of zs) {
        const s = c.createBufferSource(), g = c.createGain(), cut = c.createGain(), p = c.createStereoPanner();
        s.buffer = this.buffer(z, K); s.playbackRate.value = rate(z, key); p.pan.value = z.pan;
        const e = z.env, top = amp(zoneDb(z, vel) + (side ? K.gain : 0)), at = t + (e.delay > .002 ? e.delay : 0), up = at + e.attack, off = Math.max(t + .05, up);
        g.gain.setValueAtTime(e.attack > .002 ? 0 : top, t); if (e.attack > .002) { g.gain.setValueAtTime(0, at); g.gain.linearRampToValueAtTime(top, up); }
        const fall = Math.max(0, off - up - e.hold), dec = Math.min(e.sustain, fall / Math.max(.001, e.decay) * 100);
        if (dec > .01) { g.gain.setValueAtTime(top, up + e.hold); g.gain.exponentialRampToValueAtTime(Math.max(1e-5, top * amp(-dec)), off); }
        const at0 = Math.max(1e-5, top * amp(-dec)); g.gain.setValueAtTime(at0, off); g.gain.exponentialRampToValueAtTime(Math.max(1e-9, at0 * 1e-5), off + Math.max(.002, e.release));
        let node = s; if (z.fc < 13400) { const f = c.createBiquadFilter(); f.type = 'lowpass'; f.Q.value = -3; f.frequency.value = Math.min(c.sampleRate / 2.1, 8.176 * tcSec(z.fc)); s.connect(f); node = f; }
        // Punch lifts the first few milliseconds of every hit by the same dB at any velocity, so the velocity curve is untouched
        const pu = this.fx.on ? this.fx.punch / 100 * 7 * (bus === 'Hats' || bus === 'Cymbals' ? .35 : 1) : 0;
        node.connect(g);
        if (pu > 0) { const k = c.createGain(); k.gain.setValueAtTime(amp(pu), t); k.gain.setValueAtTime(amp(pu), t + .012); k.gain.exponentialRampToValueAtTime(1, t + .07); g.connect(k); k.connect(cut); } else g.connect(cut);
        cut.connect(p); p.connect(this.dest(bus));
        const end = Math.min(off + e.release, t + s.buffer.duration / s.playbackRate.value) + .05;
        s.start(at); s.stop(end); s.onended = () => p.disconnect();
        this.voices.push({ t, end, cls: group(z), cut, s });
      }
      return zs.length;
    }
    stop() { if (!this.ctx) return; const t = this.ctx.currentTime; for (const v of this.voices) { v.cut.gain.setTargetAtTime(0, t, .008); try { v.s.stop(Math.max(t, v.t) + .06); } catch (e) { } } this.voices = []; }
  }
  const api = { parse, pick, level, loud, shape, zoneDb, db, amp, roomTime, fader, Player };
  if (typeof module !== 'undefined') module.exports = api; else root.SF2 = api;
})(typeof window !== 'undefined' ? window : globalThis);
