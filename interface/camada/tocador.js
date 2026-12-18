// Toca o que o motor manda dizer, uma fala atrás da outra, e conta a cada quadro a altura do som que está saindo de verdade: é ela que mexe a onda e as asas.
class Tocador {
  constructor(acabou = () => {}, mudou = () => {}) { Object.assign(this, { acabou, mudou, corta: 0, prox: 0, vivos: new Set(), ultima: 0, falando: false }); }
  _ligar() { if (this.ctx) return; this.ctx = new AudioContext(); this.olho = this.ctx.createAnalyser(); this.olho.fftSize = 512; this.olho.smoothingTimeConstant = .5; this.olho.connect(this.ctx.destination); this.onda = new Float32Array(512); this.faixas = new Uint8Array(256); }
  tocar(m) {
    if (m.id <= this.corta) return; this.ultima = Math.max(this.ultima, m.id); if (!m.som) { if (m.fim) this._fim(m.id); return; }
    this._ligar(); this.ctx.resume(); const b = Uint8Array.from(atob(m.som), (c) => c.charCodeAt(0)), s = new Int16Array(b.buffer, 0, b.length >> 1), som = this.ctx.createBuffer(1, Math.max(1, s.length), m.taxa), x = som.getChannelData(0); for (let i = 0; i < s.length; i++) x[i] = s[i] / 32768;
    const f = this.ctx.createBufferSource(); f.buffer = som; f.connect(this.olho); const quando = Math.max(this.ctx.currentTime + .02, this.prox); this.prox = quando + som.duration; this.vivos.add(f); f.start(quando); this._mudar(true);
    f.onended = () => { this.vivos.delete(f); if (m.fim && m.id > this.corta) this._fim(m.id); };
  }
  _fim(id) { if (!this.vivos.size) this._mudar(false); this.acabou(id); }
  _mudar(sim) { if (sim !== this.falando) { this.falando = sim; this.mudou(sim); } }
  calar() { this.corta = this.ultima; this.prox = 0; for (const f of this.vivos) { f.onended = null; try { f.stop(); } catch { /* nem começou */ } } this.vivos.clear(); this._mudar(false); }
  nivel() {
    if (!this.falando || !this.olho) return { volume: 0, graves: 0, agudos: 0 }; this.olho.getFloatTimeDomainData(this.onda); this.olho.getByteFrequencyData(this.faixas); let e = 0; for (const v of this.onda) e += v * v;
    const db = 10 * Math.log10(e / 512 + 1e-9), volume = Math.max(0, Math.min(1, (db + 46) / 32)), hz = this.ctx.sampleRate / 512, soma = (a, b) => { let s = 0, n = 0; for (let i = Math.round(a / hz); i < b / hz; i++, n++) s += this.faixas[i]; return n ? s / n / 255 : 0; };
    return { volume, graves: soma(80, 350) * volume, agudos: soma(2000, 6000) * volume * 1.6 };
  }
}
window.Tocador = Tocador;
