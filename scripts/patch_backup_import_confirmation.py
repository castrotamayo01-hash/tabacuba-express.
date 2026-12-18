#!/usr/bin/env python3
"""Require confirmed pre-import backup persistence before mutating local data."""
from pathlib import Path

path = Path("tabacuba_interfaz_estable.html")
if not path.is_file():
    raise SystemExit("No se encontró tabacuba_interfaz_estable.html.")
html = path.read_text(encoding="utf-8")

helper = '''    async function saveBackupFile(e, t) {
        if (typeof window.TabacubaNativeBackup?.save === "function") {
            let a = await window.TabacubaNativeBackup.save({ fileName: t, contents: JSON.stringify(e, null, 2) });
            if (!a || a.saved !== !0)
                throw new Error(a?.cancelled ? "Se canceló el guardado de la copia previa." : "No se confirmó el guardado de la copia previa.");
            return { saved: !0, fileName: a.fileName || t };
        }
        if (Co()) {
            if (!await su(e))
                throw new Error("El diálogo nativo no confirmó el guardado de la copia previa.");
            return { saved: !0, fileName: t };
        }
        let a = await lm(e, t);
        if (!a.saved)
            throw new Error("No se pudo confirmar la descarga de la copia previa. La importación se canceló para proteger tus datos.");
        return a;
    }
'''
if "async function saveBackupFile(e, t)" not in html:
    marker = "    function cm(e, t) {"
    if html.count(marker) != 1:
        raise SystemExit("No se pudo localizar el punto de inserción del guardado confirmado.")
    html = html.replace(marker, helper + marker, 1)

old_call = 'lm(We, `TABACUBA-respaldo-previo-${new Date().toISOString().replace(/[:.]/g, "-")}.json`);'
new_call = 'let backupName = `TABACUBA-respaldo-previo-${new Date().toISOString().replace(/[:.]/g, "-")}.json`; let backupResult = await saveBackupFile(We, backupName);'
if new_call not in html:
    count = html.count(old_call)
    if count != 1:
        raise SystemExit(f"No se pudo proteger la importación: referencia a copia previa encontrada {count} veces.")
    html = html.replace(old_call, new_call, 1)

old_messages = ['Se descargó una copia previa.', r'Se descarg\\xF3 una copia previa.']
new_message = 'Copia previa guardada: ${backupResult.fileName || backupName}.'
if new_message not in html:
    matches = [candidate for candidate in old_messages if html.count(candidate)]
    if len(matches) != 1 or html.count(matches[0]) != 1:
        raise SystemExit("No se pudo actualizar el mensaje de confirmación de la copia previa.")
    html = html.replace(matches[0], new_message, 1)

path.write_text(html, encoding="utf-8")
print("La importación exige una copia previa guardada y confirmada.")
