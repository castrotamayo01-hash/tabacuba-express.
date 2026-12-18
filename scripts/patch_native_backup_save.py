#!/usr/bin/env python3
"""Make JSON backup saving confirm actual persistence on Android, Electron and browsers."""
from pathlib import Path

TARGET = Path("tabacuba_interfaz_estable.html")
if not TARGET.is_file():
    raise SystemExit("No se encontró tabacuba_interfaz_estable.html.")
html = TARGET.read_text(encoding="utf-8")

def replace_once(old: str, new: str, label: str) -> None:
    global html
    if new in html:
        return
    count = html.count(old)
    if count != 1:
        raise SystemExit(f"No se pudo corregir {label}: se esperó 1 coincidencia y se encontraron {count}.")
    html = html.replace(old, new, 1)

old_download = '''function lm(e, t) { let a = new Blob([JSON.stringify(e, null, 2)], { type: "application/json;charset=utf-8" }), n = URL.createObjectURL(a), i = document.createElement("a"); i.href = n, i.download = t, i.click(), window.setTimeout(() => URL.revokeObjectURL(n), 1500); }'''
new_download = '''async function lm(e, t) {
        let a = JSON.stringify(e, null, 2);
        if (typeof window.showSaveFilePicker === "function") {
            let n = await window.showSaveFilePicker({
                suggestedName: t,
                types: [{ description: "Respaldo TABACUBA JSON", accept: { "application/json": [".json"] } }]
            });
            let i = await n.createWritable();
            try {
                await i.write(new Blob([a], { type: "application/json;charset=utf-8" }));
                await i.close();
            }
            catch (o) {
                try { await i.abort(); } catch {}
                throw o;
            }
            return { saved: !0, fileName: t, method: "file-picker" };
        }
        let r = new Blob([a], { type: "application/json;charset=utf-8" });
        let l = URL.createObjectURL(r), p = document.createElement("a");
        p.href = l, p.download = t, p.style.display = "none";
        document.body.appendChild(p);
        p.click();
        p.remove();
        window.setTimeout(() => URL.revokeObjectURL(l), 10000);
        return { saved: !1, pendingDownload: !0, fileName: t };
    }'''
replace_once(old_download, new_download, "la descarga JSON")

start = html.find("        async function F() {", html.find("function Su({ phase67Repository"))
if start < 0:
    raise SystemExit("No se encontró la función de exportación del respaldo.")
end = html.find("\n        async function P()", start)
if end < 0:
    raise SystemExit("No se encontró el final de la función de exportación.")
new_f = '''        async function F() {
            f(!0), q(""), x("");
            try {
                let v = await e.exportBackup();
                let k = "TABACUBA-respaldo-" + new Date().toISOString().slice(0, 10) + ".json";
                if (typeof window.TabacubaNativeBackup?.save === "function") {
                    let ee = await window.TabacubaNativeBackup.save({ fileName: k, contents: JSON.stringify(v, null, 2) });
                    if (!ee || ee.saved !== !0)
                        throw new Error(ee?.cancelled ? "Se canceló el guardado del respaldo." : "El dispositivo no confirmó que el respaldo se guardó.");
                    x("Respaldo guardado correctamente: " + (ee.fileName || k) + ".");
                }
                else if (Co()) {
                    if (!await su(v))
                        throw new Error("El diálogo nativo no confirmó el guardado del respaldo.");
                    x("Respaldo guardado mediante el diálogo nativo.");
                }
                else {
                    let ee = await lm(v, k);
                    if (ee.saved)
                        x("Respaldo guardado correctamente: " + (ee.fileName || k) + ".");
                    else
                        x("Se solicitó la descarga del respaldo. Comprueba la notificación de descargas o la carpeta Descargas; el navegador no confirmó todavía que el archivo se guardara.");
                }
            }
            catch (v) {
                q(v instanceof Error ? v.message : "No se pudo guardar el respaldo.");
            }
            finally {
                f(!1);
            }
        }'''
html = html[:start] + new_f + html[end:]

TARGET.write_text(html, encoding="utf-8")
print("Respaldo JSON: el éxito ahora depende de una confirmación real de guardado.")
