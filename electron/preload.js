'use strict';
const { contextBridge, ipcRenderer } = require('electron');

contextBridge.exposeInMainWorld('petAPI', {
  onWorkers: (cb) => ipcRenderer.on('workers:update', (_e, workers) => cb(workers)),
  onMeta: (cb) => ipcRenderer.on('meta', (_e, meta) => cb(meta)),
  close: () => ipcRenderer.send('window:close'),
  minimize: () => ipcRenderer.send('window:minimize'),
  setPin: (pinned) => ipcRenderer.send('window:pin', pinned),
});
