const { contextBridge, ipcRenderer } = require("electron");
contextBridge.exposeInMainWorld("pose", { model: () => ipcRenderer.invoke("pose:model") });
