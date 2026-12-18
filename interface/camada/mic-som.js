// Junta o som em pedaços de 20 ms (320 amostras de 16 kHz), já em 16 bits.
registerProcessor('pedacos', class extends AudioWorkletProcessor {
  constructor() { super(); this.q = new Int16Array(320); this.n = 0; }
  process([[x]]) { if (x) for (let i = 0; i < x.length; i++) { this.q[this.n++] = Math.max(-1, Math.min(1, x[i])) * 32767; if (this.n === 320) { this.port.postMessage(this.q.buffer, [this.q.buffer]); this.q = new Int16Array(320); this.n = 0; } } return true; }
});
