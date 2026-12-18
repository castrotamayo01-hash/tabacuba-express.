#!/usr/bin/env python3
"""Expose the existing complete JSON export/import tools as the Datos y copias workspace."""
from pathlib import Path

path = Path("tabacuba_interfaz_estable.html")
if not path.is_file():
    raise SystemExit("No se encontró tabacuba_interfaz_estable.html.")
html = path.read_text(encoding="utf-8")

def replace_once(old, new, label):
    global html
    if new in html:
        return
    count = html.count(old)
    if count != 1:
        raise SystemExit(f"No se pudo actualizar {label}: coincidencias={count}.")
    html = html.replace(old, new, 1)

replace_once(
    r'{ id: "printBackup", label: "Impresi\xF3n y copias", icon: "clipboard" }',
    '{ id: "printBackup", label: "Datos y copias", icon: "database" }',
    "la navegación"
)
replace_once(
    r'(0, Q.jsx)("h1", { children: "Impresi\xF3n y copias de seguridad" }), (0, Q.jsx)("p", { children: "Configura por separado los vales individuales y el registro mensual; exporta o restaura tus datos locales." })',
    '(0, Q.jsx)("h1", { children: "Datos y copias de seguridad" }), (0, Q.jsx)("p", { children: "Descarga una copia completa de tus datos o importa un respaldo anterior. Debajo puedes configurar e imprimir vales y registros mensuales." })',
    "el título de la página"
)
replace_once(
    r'Incluye recetas, grupos, biblioteca, vales, personas, productos, configuraci\xF3n de impresi\xF3n, gastos, movimientos y preferencias.',
    r'Incluye recetas y sus ingredientes, grupos, biblioteca, vales guardados y borrador, personas, productos, existencias y movimientos de inventario, gastos, preferencias y configuraci\xF3n de impresi\xF3n.',
    "la descripción del respaldo"
)

backup_token = '(0, Q.jsxs)("section", { className: "surface backup-panel no-print"'
if backup_token not in html:
    raise SystemExit("No se encontró el panel de respaldo JSON.")
backup_start = html.index(backup_token)
fn_end = html.index("\n    function Ph(", backup_start)
if backup_start < html.index('(0, Q.jsxs)("section", { className: "surface print-controls no-print"', html.index("function Su({ phase67Repository"))):
    # Panel already placed above print tools.
    path.write_text(html, encoding="utf-8")
    print("Datos y copias ya estaba actualizado.")
    raise SystemExit(0)

root_close = html.rfind("] });", backup_start, fn_end)
if root_close < 0:
    raise SystemExit("No se pudo delimitar el panel de respaldo.")
backup_block = html[backup_start:root_close]
html = html[:backup_start] + html[root_close:]
print_anchor = '(0, Q.jsxs)("section", { className: "surface print-controls no-print"'
anchor = html.find(print_anchor, html.index("function Su({ phase67Repository"))
if anchor < 0:
    raise SystemExit("No se encontró la sección de impresión.")
html = html[:anchor] + backup_block + ", " + html[anchor:]

path.write_text(html, encoding="utf-8")
print("Se habilitó Datos y copias y se priorizó la exportación/importación JSON.")
