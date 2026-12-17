"""Prueba de la interfaz web con un navegador real (Playwright + Chromium) y evidencia para docs/interfaz.md.

Uso:
    python scripts/probar_interfaz.py --url http://localhost:8000 --archivo CONVOCATORIAS_oct_nov_2026.xlsx \
        --sin-texto CONVOCATORIAS_sin_descripcion.xlsx --axe node_modules/axe-core/axe.min.js --salida docs/capturas

Hace el flujo completo (subir -> verificar calidad -> generar ranking) en escritorio (1440x900) y móvil (390x844),
guarda capturas, mide el tiempo de respuesta de /predecir, ejecuta axe-core (WCAG 2.0/2.1 A y AA) en el estado con
resultados, recorre la página con el teclado, comprueba el reflujo con zoom al 200 % y el mensaje ante un archivo
sin descripcion_item. Escribe un resumen JSON en <salida>/prueba_interfaz.json."""
import argparse
import json
import time
from pathlib import Path

from playwright.sync_api import sync_playwright


def flujo(pagina, url, archivo, top="100"):
    pagina.goto(url)
    pagina.wait_for_selector(".estado--ok, .estado--error", timeout=30000)
    pagina.set_input_files("#archivo", archivo)
    pagina.click("#btn-calidad")
    pagina.wait_for_selector(".calidad-veredicto", timeout=120000)
    calidad = pagina.inner_text(".calidad-veredicto")
    pagina.select_option("#top", top)
    t0 = time.perf_counter()
    with pagina.expect_response(lambda r: "/predecir" in r.url, timeout=300000) as resp:
        pagina.click("#btn-ranking")
        procesando = pagina.inner_text("#btn-ranking")
    pagina.wait_for_selector("#resultados:not([hidden]) #cuerpo tr", timeout=300000)
    seg = time.perf_counter() - t0
    return dict(calidad=calidad, texto_boton_durante=procesando, status_predecir=resp.value.status, segundos=round(seg, 2),
                kpi_n=pagina.inner_text("#kpi-n"), kpi_nuevos=pagina.inner_text("#kpi-nuevos"),
                kpi_corte=pagina.inner_text("#kpi-corte"), kpi_tiempo=pagina.inner_text("#kpi-tiempo"),
                filas_pagina=pagina.locator("#cuerpo tr").count(), paginacion=pagina.inner_text("#pag-texto"))


def axe(pagina, ruta_axe):
    pagina.add_script_tag(path=ruta_axe)
    r = pagina.evaluate("""async () => { const r = await axe.run(document, {runOnly: {type: 'tag',
        values: ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa']}}); return {violaciones: r.violations.map(v => ({id: v.id,
        impacto: v.impact, nodos: v.nodes.length, ayuda: v.help})), aprobadas: r.passes.length, incompletas: r.incomplete.map(v => ({id: v.id, nodos: v.nodes.length}))}; }""")
    return r


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default="http://localhost:8000")
    ap.add_argument("--archivo", required=True)
    ap.add_argument("--sin-texto", required=True)
    ap.add_argument("--axe", default=None)
    ap.add_argument("--salida", default="docs/capturas")
    a = ap.parse_args()
    sal = Path(a.salida); sal.mkdir(parents=True, exist_ok=True)
    res = {}
    with sync_playwright() as p:
        try:
            nav = p.chromium.launch()
        except Exception:                      # sin el navegador de Playwright: usar Chrome instalado
            nav = p.chromium.launch(channel="chrome")
        # ---------------- escritorio
        pg = nav.new_page(viewport={"width": 1440, "height": 900}, locale="es-PE")
        res["escritorio"] = flujo(pg, a.url, a.archivo)
        pg.fill("#buscar", "")  # tabla completa
        pg.screenshot(path=str(sal / "escritorio.png"), full_page=True)
        # orden y búsqueda
        pg.click("th button[data-col='percentil']")
        res["orden_percentil_asc"] = pg.get_attribute("th:has(button[data-col='percentil'])", "aria-sort")
        pg.click("th button[data-col='posicion']")
        pg.fill("#buscar", "obra")
        res["busqueda_obra"] = pg.inner_text("#conteo")
        pg.fill("#buscar", "")
        if a.axe:
            res["axe_escritorio_resultados"] = axe(pg, a.axe)
        # teclado: recorrido con Tab desde el inicio
        pg.goto(a.url); pg.wait_for_selector(".estado--ok, .estado--error")
        orden = []
        for _ in range(12):
            pg.keyboard.press("Tab")
            orden.append(pg.evaluate("""() => { const e = document.activeElement; const l = e.labels && e.labels[0];
                return (e.tagName + ' ' + (e.id || '') + ' ' + ((l && l.innerText) || e.innerText || e.getAttribute('aria-label') || '')).trim().slice(0, 60); }"""))
        res["teclado_tab"] = orden
        res["foco_visible"] = pg.evaluate("() => getComputedStyle(document.activeElement, ':focus-visible').outlineStyle !== 'none' || getComputedStyle(document.activeElement).outlineStyle")
        if a.axe:
            res["axe_escritorio_inicio"] = axe(pg, a.axe)
        # error: archivo sin descripcion_item
        pg.set_input_files("#archivo", a.sin_texto)
        pg.click("#btn-ranking")
        pg.wait_for_selector("#mensajes .error", timeout=120000)
        res["error_sin_descripcion"] = pg.inner_text("#mensajes")
        # error: extensión no válida (validación antes de enviar)
        ruta_txt = sal / "_no_valido.txt"; ruta_txt.write_text("x")
        pg.set_input_files("#archivo", str(ruta_txt)); ruta_txt.unlink()
        res["error_extension"] = pg.inner_text("#mensajes")
        res["boton_ranking_deshabilitado_tras_extension_invalida"] = pg.is_disabled("#btn-ranking")
        pg.close()
        # ---------------- zoom 200 %: 1280 px de ventana con zoom 2 = 640 px CSS
        pz = nav.new_page(viewport={"width": 640, "height": 450}, locale="es-PE")
        flujo(pz, a.url, a.archivo, top="50")
        res["zoom200_sin_desplazamiento_horizontal_de_pagina"] = pz.evaluate("() => document.documentElement.scrollWidth <= window.innerWidth")
        pz.close()
        # ---------------- móvil
        pm = nav.new_page(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale="es-PE")
        res["movil"] = flujo(pm, a.url, a.archivo, top="50")
        pm.select_option("#orden-col", "percentil"); pm.select_option("#orden-dir", "asc")
        res["movil_orden_percentil_asc_primera_fila"] = pm.inner_text("#cuerpo tr:first-child td:last-child")
        pm.select_option("#orden-col", "posicion")
        res["movil_sin_desplazamiento_horizontal_de_pagina"] = pm.evaluate("() => document.documentElement.scrollWidth <= window.innerWidth")
        # en emulación móvil la captura de página completa repite contenido: se guardan vistas de pantalla
        pm.evaluate("() => window.scrollTo(0, 0)")
        pm.screenshot(path=str(sal / "movil_inicio.png"))
        pm.evaluate("() => document.getElementById('resultados').scrollIntoView()")
        pm.screenshot(path=str(sal / "movil.png"))
        pm.evaluate("() => document.getElementById('cuerpo').scrollIntoView()")
        pm.screenshot(path=str(sal / "movil_tabla.png"))
        if a.axe:
            res["axe_movil_resultados"] = axe(pm, a.axe)
        nav.close()
    (sal / "prueba_interfaz.json").write_text(json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(res, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
