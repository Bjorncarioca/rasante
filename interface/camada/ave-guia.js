// A ave que conversa: voa pela tela e mostra, com formas diferentes, se está falando (fitas que ondulam), ouvindo (raios que crescem com a voz da pessoa), pensando (dá voltas) ou esperando (plana). O desenho é o mesmo da camada.
class AveGuia {
  constructor(tela, { tam = 190 } = {}) {
    this.tela = tela; this.d = Object.create(Rasante.prototype); this.d.ctx = tela.getContext('2d'); this.d.reduzir = this.calmo = matchMedia('(prefers-reduced-motion: reduce)'); Object.assign(this, { estado: 'aguardando', desde: 0, tam, sinal: [0, 0, 0], voz: [0, 0, 0], sinalEm: -9999, rastros: Array(36).fill(0), n: 0, pos: null, voo: null, escala: 1, ultimo: 0, vivo: true });
    this.medir(); addEventListener('resize', this.aoMedir = () => this.medir()); const q = (t) => { if (!this.vivo) return; this.quadro(t); this.raf = requestAnimationFrame(q); }; this.raf = requestAnimationFrame(q);
  }
  medir() { const k = Math.min(2, devicePixelRatio || 1); this.w = this.tela.clientWidth; this.h = this.tela.clientHeight; this.tela.width = Math.round(this.w * k); this.tela.height = Math.round(this.h * k); this.k = k; }
  ser(estado) { if (estado !== this.estado) { this.estado = estado; this.desde = performance.now(); if (estado === 'ouvindo') this.rastros.fill(0); } }
  nivel(m) { this.sinal = [m.volume || 0, m.graves || 0, m.agudos || 0]; this.sinalEm = performance.now(); }
  ir(x, y, tam = this.tam, ms = 900) { const t = performance.now(), de = this.onde(t) || { x: -90, y: this.h * .42 }; this.tamDe = this.tam; this.tam = tam; if (this.calmo.matches || !ms) { this.pos = { x, y }; this.voo = null; this.tamDe = tam; return; } this.voo = this.d.curva({ x: de.x, y: de.y }, { x, y }, t, ms); this.pos = { x, y }; }
  sair(ms = 1000) { this.ir(this.w + 120, this.h * .1, this.tam * .7, ms); }
  onde(t) { return this.voo && t < this.voo.t + this.voo.d ? this.d.ponto(this.voo, (t - this.voo.t) / this.voo.d) : this.pos; }
  parar() { this.vivo = false; cancelAnimationFrame(this.raf); removeEventListener('resize', this.aoMedir); }
  quadro(t) {
    const c = this.d.ctx, dt = Math.min(80, t - this.ultimo), p = this.onde(t), e = this.estado, leve = this.calmo.matches, u = t - this.desde; this.ultimo = t; c.setTransform(this.k, 0, 0, this.k, 0, 0); c.clearRect(0, 0, this.w, this.h); if (!p) return;
    this.voz = this.voz.map((v, i) => { const a = t - this.sinalEm < 140 ? this.sinal[i] : 0; return v + (a - v) * (1 - Math.exp(-dt / (a > v ? 22 : 150))); }); const [v, b, f] = this.voz, voando = this.voo && t < this.voo.t + this.voo.d, ba = leve ? 0 : t * .003, ent = Math.min(1, u / 320);
    if ((this.n += dt) > 34) { this.n = 0; this.rastros.unshift(v); this.rastros.length = 36; }
    let { x, y } = p, ang = 0, asa = 8 * Math.sin(ba + .6), cauda = 6 * Math.cos(ba), tam = voando ? this.tamDe + (this.tam - this.tamDe) * Math.min(1, (t - this.voo.t) / this.voo.d) : this.tam;
    if (voando) { this.d.rastro(this.voo, t, tam * .6); ang = p.ang * (1 - Math.max(0, ((t - this.voo.t) / this.voo.d - .72) / .28)); ang = Math.max(-.7, Math.min(.7, ang)); asa = Math.sin(t * .022) * 34; cauda = Math.sin(t * .022 + .6) * 18; } else {
      y += leve ? 0 : Math.sin(ba) * tam * .022; c.save(); c.globalAlpha = ent;
      if (e === 'falando') { const q = tam / 78; c.save(); c.translate(x, y + tam * .12); c.scale(q, q); this.d.ondas(0, 0, leve ? 0 : t, v, b, f); this.d.ondas(0, 0, leve ? 0 : t, v, b, f); c.restore(); asa += v * 34 + b * 20; cauda += f * 24; ang = -.05 + v * .05; tam *= 1 + v * .05; }
      else if (e === 'ouvindo') { this.raios(x, y, tam); ang = .1; tam *= 1 + v * .03; asa -= 6; }
      else if (e === 'processando') { if (!leve) { const g = u * .0021; x += Math.sin(g) * tam * .3; y += Math.sin(2 * g) * tam * .1; ang = .42 * Math.cos(2 * g) * Math.sign(Math.cos(g) || 1) * .6; asa = Math.sin(t * .013) * 22; } this.bolinhas(p.x, p.y + tam * .82, t); }
      else this.halo(x, y, tam, t); c.restore();
    }
    this.d.luz(x, y, tam * 1.05, '#ffffffb0'); this.d.luz(x, y, tam * .95, e === 'ouvindo' ? '#86dcae4d' : '#ff946440'); c.save(); this.d.ave(x, y, tam, ang, asa, cauda, v, !voando); c.restore();
  }
  // os raios em volta: cada um é um instante da voz dela, do mais novo (no alto) para os lados
  raios(x, y, tam) {
    const c = this.d.ctx, r = tam * .72, n = this.rastros.length; c.save(); c.translate(x, y); c.lineCap = 'round'; const grosso = Math.max(2.6, tam * .022);
    for (let i = 0; i < n; i++) for (const lado of i ? [-1, 1] : [1]) { const a = -Math.PI / 2 + lado * i * Math.PI / (n - .5), h = this.rastros[i], l = tam * (.035 + h * .34); const fio = new Path2D(); fio.moveTo(Math.cos(a) * r, Math.sin(a) * r); fio.lineTo(Math.cos(a) * (r + l), Math.sin(a) * (r + l)); c.globalAlpha = .75; c.strokeStyle = '#ffffff'; c.lineWidth = grosso + 3; c.stroke(fio); c.globalAlpha = 1; c.strokeStyle = h > .06 ? '#1fa566' : '#8fb9a5'; c.lineWidth = grosso; c.stroke(fio); } c.restore();
  }
  halo(x, y, tam, t) { const c = this.d.ctx, q = this.calmo.matches ? .5 : (t * .00045) % 1; c.save(); c.setLineDash([2, 12]); c.lineCap = 'round'; c.lineWidth = 3; c.strokeStyle = '#8f6fc0'; c.globalAlpha *= .8 * Math.sin(Math.PI * q); c.beginPath(); c.arc(x, y, tam * (.7 + q * .16), 0, 7); c.stroke(); c.restore(); }
  bolinhas(x, y, t) { const c = this.d.ctx; for (let i = 0; i < 3; i++) { const q = this.calmo.matches ? .6 : .5 + .5 * Math.sin(t * .006 - i * .9); c.save(); c.globalAlpha *= .35 + .65 * q; c.fillStyle = ['#ffc36b', '#ff7a5c', '#e0479e'][i]; c.beginPath(); c.arc(x + (i - 1) * 24, y - q * 7, 6, 0, 7); c.fill(); c.restore(); } }
}
window.AveGuia = AveGuia;
