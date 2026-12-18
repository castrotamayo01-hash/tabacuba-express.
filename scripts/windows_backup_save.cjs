'use strict';

const crypto = require('node:crypto');
const MAX_BACKUP_BYTES = 50 * 1024 * 1024;
const CHANNEL = 'tabacuba:save-backup';

function createBackupSaveHandler({ dialog, BrowserWindow, app, fs, path }) {
  if (!dialog || !BrowserWindow || !app || !fs?.promises || !path) {
    throw new TypeError('Faltan dependencias para guardar el respaldo.');
  }

  return async function saveBackup(event, payload) {
    if (!payload || typeof payload.contents !== 'string') {
      throw new Error('El respaldo no contiene texto JSON.');
    }

    const contents = payload.contents;
    const data = Buffer.from(contents, 'utf8');

    if (data.length === 0) throw new Error('El respaldo está vacío.');
    if (data.length > MAX_BACKUP_BYTES) {
      throw new Error('El respaldo supera el límite permitido de 50 MB.');
    }

    let parsed;
    try {
      parsed = JSON.parse(contents);
    } catch {
      throw new Error('El contenido del respaldo no es JSON válido.');
    }
    if (!parsed || typeof parsed !== 'object' || Array.isArray(parsed)) {
      throw new Error('El JSON no tiene la estructura de un respaldo TABACUBA.');
    }

    const requestedName = String(payload.fileName || 'TABACUBA-respaldo.json');
    const safeName = path.basename(requestedName).replace(/[^a-zA-Z0-9._-]/g, '_');
    const owner = BrowserWindow.fromWebContents(event?.sender);
    const options = {
      title: 'Guardar respaldo de TABACUBA',
      defaultPath: path.join(app.getPath('documents'), safeName),
      buttonLabel: 'Guardar respaldo',
      filters: [{ name: 'Respaldo JSON', extensions: ['json'] }]
    };

    const selection = owner
      ? await dialog.showSaveDialog(owner, options)
      : await dialog.showSaveDialog(options);

    if (!selection || selection.canceled || !selection.filePath) {
      return { saved: false, cancelled: true };
    }

    const targetPath = path.resolve(selection.filePath);
    const parent = path.dirname(targetPath);
    const base = path.basename(targetPath);
    const temporaryPath = path.join(
      parent,
      '.' + base + '.' + crypto.randomUUID() + '.tmp'
    );

    let fileHandle;
    try {
      fileHandle = await fs.promises.open(temporaryPath, 'wx', 0o600);
      await fileHandle.writeFile(data);
      await fileHandle.sync();
      await fileHandle.close();
      fileHandle = null;

      await fs.promises.rename(temporaryPath, targetPath);

      const savedBytes = await fs.promises.readFile(targetPath);
      if (!savedBytes.equals(data)) {
        throw new Error('La comprobación del contenido guardado no coincide con el respaldo original.');
      }

      const sha256 = crypto.createHash('sha256').update(savedBytes).digest('hex');
      return {
        saved: true,
        fileName: path.basename(targetPath),
        path: targetPath,
        size: savedBytes.length,
        sha256
      };
    } catch (error) {
      if (fileHandle) {
        try { await fileHandle.close(); } catch {}
      }
      try { await fs.promises.unlink(temporaryPath); } catch {}
      throw new Error('No se pudo guardar y verificar el respaldo: ' + error.message);
    }
  };
}

function registerBackupSave(dependencies) {
  const handler = createBackupSaveHandler(dependencies);
  dependencies.ipcMain.handle(CHANNEL, handler);
  return handler;
}

module.exports = {
  CHANNEL,
  MAX_BACKUP_BYTES,
  createBackupSaveHandler,
  registerBackupSave
};
