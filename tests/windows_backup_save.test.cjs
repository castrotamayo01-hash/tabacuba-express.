'use strict';

const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const os = require('node:os');
const crypto = require('node:crypto');

const {
  CHANNEL,
  MAX_BACKUP_BYTES,
  registerBackupSave
} = require('../electron/backup-save.cjs');

async function makeHarness(t, selection) {
  const folder = await fs.promises.mkdtemp(path.join(os.tmpdir(), 'tabacuba-save-test-'));
  t.after(async () => fs.promises.rm(folder, { recursive: true, force: true }));

  let handler;
  let dialogCalls = 0;
  const ipcMain = {
    handle(channel, fn) {
      assert.equal(channel, CHANNEL);
      handler = fn;
    }
  };
  const dialog = {
    async showSaveDialog(_owner, options) {
      dialogCalls += 1;
      assert.equal(options.buttonLabel, 'Guardar respaldo');
      assert.deepEqual(options.filters, [{ name: 'Respaldo JSON', extensions: ['json'] }]);
      return typeof selection === 'function' ? selection(folder, options) : selection;
    }
  };
  const BrowserWindow = {
    fromWebContents(sender) {
      return sender ? { sender } : null;
    }
  };
  const app = { getPath: () => folder };

  registerBackupSave({ ipcMain, dialog, BrowserWindow, app, fs, path });
  assert.equal(typeof handler, 'function');

  return { folder, handler, getDialogCalls: () => dialogCalls };
}

test('guarda un JSON pequeño, vuelve a leerlo y verifica SHA-256', async (t) => {
  const targetName = 'TABACUBA-respaldo-pequeno.json';
  const payload = {
    fileName: targetName,
    contents: JSON.stringify({ schemaVersion: 2, recipes: [{ id: 'r1', name: 'Arroz' }] })
  };
  const harness = await makeHarness(t, (folder) => ({
    canceled: false,
    filePath: path.join(folder, targetName)
  }));

  const result = await harness.handler({ sender: {} }, payload);
  const saved = await fs.promises.readFile(result.path);
  assert.equal(result.saved, true);
  assert.equal(result.fileName, targetName);
  assert.equal(result.size, Buffer.byteLength(payload.contents, 'utf8'));
  assert.equal(saved.toString('utf8'), payload.contents);
  assert.deepEqual(JSON.parse(saved.toString('utf8')), JSON.parse(payload.contents));
  assert.equal(result.sha256, crypto.createHash('sha256').update(saved).digest('hex'));
  assert.equal(harness.getDialogCalls(), 1);
  assert.equal((await fs.promises.readdir(harness.folder)).filter(n => n.endsWith('.tmp')).length, 0);
});

test('cancela el diálogo sin crear ni truncar ningún archivo', async (t) => {
  const harness = await makeHarness(t, { canceled: true, filePath: undefined });
  const result = await harness.handler({ sender: {} }, {
    fileName: 'TABACUBA.json',
    contents: JSON.stringify({ schemaVersion: 2, recipes: [] })
  });
  assert.deepEqual(result, { saved: false, cancelled: true });
  assert.deepEqual(await fs.promises.readdir(harness.folder), []);
});

test('guarda un respaldo grande y verifica todos sus bytes', async (t) => {
  const bigText = 'TABACUBA-DATA-'.repeat(1024 * 1024);
  const payload = {
    fileName: 'TABACUBA-respaldo-grande.json',
    contents: JSON.stringify({ schemaVersion: 2, data: bigText })
  };
  assert.ok(Buffer.byteLength(payload.contents, 'utf8') > 10 * 1024 * 1024);
  const harness = await makeHarness(t, (folder) => ({
    canceled: false,
    filePath: path.join(folder, payload.fileName)
  }));

  const result = await harness.handler({ sender: {} }, payload);
  const saved = await fs.promises.readFile(result.path);
  assert.equal(result.saved, true);
  assert.equal(saved.length, Buffer.byteLength(payload.contents, 'utf8'));
  assert.equal(saved.toString('utf8'), payload.contents);
  assert.deepEqual(JSON.parse(saved.toString('utf8')), JSON.parse(payload.contents));
});

test('rechaza JSON inválido antes de abrir el diálogo', async (t) => {
  const harness = await makeHarness(t, { canceled: true });
  await assert.rejects(
    harness.handler({ sender: {} }, { fileName: 'mal.json', contents: '{"incompleto":' }),
    /no es JSON válido/
  );
  assert.equal(harness.getDialogCalls(), 0);
});

test('rechaza archivos vacíos y mayores de 50 MB', async (t) => {
  const harness = await makeHarness(t, { canceled: true });
  await assert.rejects(
    harness.handler({ sender: {} }, { fileName: 'vacio.json', contents: '' }),
    /vacío/
  );

  const tooLarge = JSON.stringify({ schemaVersion: 2, data: 'x'.repeat(MAX_BACKUP_BYTES + 1) });
  await assert.rejects(
    harness.handler({ sender: {} }, { fileName: 'grande.json', contents: tooLarge }),
    /50 MB/
  );
  assert.equal(harness.getDialogCalls(), 0);
});

test('reemplaza un respaldo existente completamente, sin dejar datos antiguos', async (t) => {
  const harness = await makeHarness(t, (folder) => ({
    canceled: false,
    filePath: path.join(folder, 'existente.json')
  }));
  const target = path.join(harness.folder, 'existente.json');
  await fs.promises.writeFile(target, '{"old":"data that must disappear"}');
  const contents = JSON.stringify({ schemaVersion: 2, records: ['nuevo-1', 'nuevo-2'] });

  const result = await harness.handler({ sender: {} }, { fileName: 'existente.json', contents });
  const actual = await fs.promises.readFile(target, 'utf8');
  assert.equal(result.saved, true);
  assert.equal(actual, contents);
  assert.deepEqual(JSON.parse(actual), JSON.parse(contents));
});

test('propaga fallo de escritura y no informa éxito', async (t) => {
  const harness = await makeHarness(t, (folder) => ({
    canceled: false,
    filePath: path.join(folder, 'fallo.json')
  }));
  const brokenFs = {
    promises: {
      ...fs.promises,
      async open() { throw new Error('simulated disk write error'); }
    }
  };
  let registered;
  const ipcMain = { handle(_channel, handler) { registered = handler; } };
  registerBackupSave({
    ipcMain,
    dialog: { async showSaveDialog() { return { canceled: false, filePath: path.join(harness.folder, 'fallo.json') }; } },
    BrowserWindow: { fromWebContents: () => null },
    app: { getPath: () => harness.folder },
    fs: brokenFs,
    path
  });
  await assert.rejects(
    registered({ sender: null }, { fileName: 'fallo.json', contents: JSON.stringify({ schemaVersion: 2 }) }),
    /simulated disk write error/
  );
});

test('la aplicación Electron conecta el botón de respaldo con el handler probado', () => {
  const mainScript = fs.readFileSync(path.resolve(__dirname, '../electron/main.cjs'), 'utf8');
  const preloadScript = fs.readFileSync(path.resolve(__dirname, '../electron/preload.cjs'), 'utf8');
  const htmlScript = fs.readFileSync(path.resolve(__dirname, '../www/index.html'), 'utf8');

  assert.match(mainScript, /registerBackupSave\s*\(\s*\{\s*ipcMain,\s*dialog,\s*BrowserWindow,\s*app,\s*fs,\s*path\s*\}\s*\)/);
  assert.match(preloadScript, /exposeInMainWorld\s*\(\s*['"]TabacubaNativeBackup['"]/);
  assert.match(preloadScript, /invoke\s*\(\s*['"]tabacuba:save-backup['"]/);
  assert.match(htmlScript, /TabacubaNativeBackup/);
  assert.match(htmlScript, /saveBackupFile/);
});
