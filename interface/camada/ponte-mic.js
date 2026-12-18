// A janela do microfone só sabe três coisas: receber «liga» e «desliga», mandar som e contar em que modo abriu.
const { contextBridge, ipcRenderer } = require('electron');
contextBridge.exposeInMainWorld('ponteMic', { receber: (f) => ipcRenderer.on('mic', (_, m) => f(m)), som: (b) => ipcRenderer.send('mic-som', b), conta: (t) => ipcRenderer.send('mic-conta', String(t)), pronto: () => ipcRenderer.send('mic-pronto') });
