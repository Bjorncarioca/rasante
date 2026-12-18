// O microfone sem eco: o Chromium tira do som o que está saindo da caixa deste computador, e o que sobra vai para o motor. No Windows sai tudo (a voz da ave, o vídeo, a música); no Mac e no Linux, a voz da ave.
const M = { vez: 0, st: null, ctx: null, qual: '', quer: false };
const parar = () => { M.st?.getTracks().forEach((t) => { t.onended = null; t.stop(); }); M.ctx?.close().catch(() => {}); M.st = M.ctx = null; };
async function ligar(qual, tudo) {
  if (M.st && M.qual === qual) return; const vez = ++M.vez; parar(); Object.assign(M, { qual, tudo, quer: true });
  const la = (a) => a.kind === 'audioinput' && qual && (a.label.startsWith(qual.slice(0, 31)) || qual.startsWith(a.label)) && a.label; let st = null, modo = '', erro = null;
  const id = (await navigator.mediaDevices.enumerateDevices()).find(la)?.deviceId;
  for (const ec of tudo ? ['all', true] : [true]) try { st = await navigator.mediaDevices.getUserMedia({ audio: { ...(id ? { deviceId: { exact: id } } : {}), echoCancellation: { exact: ec }, noiseSuppression: false, autoGainControl: false, channelCount: 1 } }); modo = ec === true ? 'ave' : 'tudo'; break; } catch (e) { erro = e; }
  if (vez !== M.vez) { st?.getTracks().forEach((t) => t.stop()); return; } if (!st) { ponteMic.conta('nao: ' + (erro?.name || '')); return; }
  const ctx = new AudioContext({ sampleRate: 16000, latencyHint: 'interactive' }); await ctx.audioWorklet.addModule('mic-som.js'); if (vez !== M.vez) { st.getTracks().forEach((t) => t.stop()); ctx.close(); return; }
  const no = new AudioWorkletNode(ctx, 'pedacos', { numberOfOutputs: 0 }); no.port.onmessage = (e) => ponteMic.som(e.data); ctx.createMediaStreamSource(st).connect(no); Object.assign(M, { st, ctx }); ctx.resume(); ponteMic.conta(modo);
  st.getAudioTracks()[0].onended = () => { if (vez === M.vez) { parar(); setTimeout(() => M.quer && ligar(M.qual, M.tudo), 400); } };      // tiraram o fone da tomada: abre de novo, no que houver
}
navigator.mediaDevices.ondevicechange = () => { if (!M.quer || !M.st) return; clearTimeout(M.troca); M.troca = setTimeout(() => { if (M.quer) { parar(); ligar(M.qual, M.tudo); } }, 700); };
ponteMic.receber((m) => { if (m.ligar) ligar(String(m.qual || ''), m.tudo).catch((e) => ponteMic.conta('nao: ' + e.name)); else { M.vez++; M.quer = false; parar(); } });
ponteMic.pronto();
