#!/usr/bin/env python3
"""Harden JSON backup import against UTF-8 BOM and incomplete/empty files."""
from pathlib import Path

path = Path("tabacuba_interfaz_estable.html")
if not path.is_file():
    raise SystemExit("No se encontró tabacuba_interfaz_estable.html.")
html = path.read_text(encoding="utf-8")

start_token = "    function Lf(e, t) {"
end_token = "\n    var bh = "
start = html.find(start_token)
if start < 0:
    raise SystemExit("No se encontró la función que lee respaldos JSON.")
end = html.find(end_token, start)
if end < 0:
    raise SystemExit("No se pudo delimitar la función de lectura JSON.")

new_function = r'''    function Lf(e, t) {
        if (typeof e !== "string")
            throw new Error("No se pudo leer el contenido del archivo seleccionado.");
        if ((t ?? new TextEncoder().encode(e).byteLength) > 52428800)
            throw new Error("El respaldo supera el límite permitido de 50 MB.");
        let n = e.replace(/^\uFEFF/, "").trim();
        if (!n)
            throw new Error("El archivo está vacío. Comprueba que el respaldo terminó de guardarse antes de importarlo.");
        let i;
        try {
            i = JSON.parse(n);
        }
        catch (o) {
            if (o instanceof SyntaxError)
                throw new Error("El archivo está incompleto o dañado: el contenido JSON no termina correctamente. Vuelve a descargar el respaldo.");
            throw o;
        }
        if (!i || typeof i !== "object" || Array.isArray(i))
            throw new Error("El JSON no tiene el formato de un respaldo TABACUBA.");
        let o = hh(i);
        So(o);
        return o;
    }'''
html = html[:start] + new_function + html[end:]
path.write_text(html, encoding="utf-8")
print("Importación JSON endurecida: BOM UTF-8, archivo vacío, truncado y esquema validado.")
