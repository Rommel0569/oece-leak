# Interfaz web de oece-leak

La interfaz es una sola página en `GET /`, hecha con HTML, CSS y JavaScript puros (`app/static/`). No usa frameworks ni CDN, así que funciona sin conexión a internet y dentro de la misma imagen Docker. Solo consume las rutas existentes `/salud`, `/calidad` y `/predecir`; no cambia el API ni el modelo (v1.1-h4).

Todas las mediciones de este documento son del 17-dic-2026, con el contenedor Docker del producto (`docker run … -v results/producto/modelo:/modelo:ro`). El equipo fue un escritorio con Windows 11, Docker Desktop 28.4 y Chrome. El archivo de prueba fue un Excel real de CONVOCATORIAS de octubre y noviembre de 2026: 6,650 filas de ítems, 6,182 procesos y 1.5 MB.

## Capturas

| Escritorio (1440 × 900, página completa) | Móvil (390 × 844): inicio | Móvil: resultado | Móvil: ranking en tarjetas |
|---|---|---|---|
| ![Escritorio](capturas/escritorio.png) | ![Móvil, inicio](capturas/movil_inicio.png) | ![Móvil, resultado](capturas/movil.png) | ![Móvil, ranking](capturas/movil_tabla.png) |

Las capturas las genera `scripts/probar_interfaz.py`. En emulación móvil, la captura de página completa de Chromium repite contenido (la página mide 11,540 px y tiene un solo encabezado), por eso en móvil se guardan vistas del tamaño de la pantalla.

## Usuario objetivo y escenarios de uso (ISO 9241-210)

**Usuario objetivo:** analista de una oficina de contrataciones de una entidad pública, o de un órgano de control (OCI, Contraloría).
- Conoce los tipos de proceso y el SEACE, pero no es especialista en estadística.
- Necesita decidir qué procesos revisar primero con tiempo limitado.
- Trabaja sobre todo en escritorio y a veces consulta desde el teléfono.

**Escenario 1. Priorizar la revisión mensual (escritorio).**
1. La analista del OCI descarga del portal del OECE las convocatorias del mes, las arrastra a la zona de carga y pulsa "Verificar calidad".
2. Ve 4 indicadores en "OK" y pulsa "Generar ranking" con "100 procesos".
3. En unos segundos aparece la tabla. Ordena por percentil, busca su entidad por código y descarga el CSV para adjuntarlo a su plan de revisión.

**Escenario 2. Archivo incompleto (tolerancia a errores).**
1. Un especialista de logística exporta a mano una hoja sin la columna `descripcion_item` y la sube.
2. La interfaz no muestra ningún ranking. Dice "Falta la columna descripcion_item" y, debajo, "Qué hacer: use el archivo completo de CONVOCATORIAS del OECE…".
3. Vuelve a descargar el archivo original y repite el paso sin recargar la página.

**Escenario 3. Consulta rápida desde el teléfono.**
1. Una supervisora fuera de la oficina abre la página en el móvil, elige el archivo ya descargado y pide el top 50.
2. Cada proceso aparece como una tarjeta con sus etiquetas.
3. Usa "Ordenar por" para ver primero los de mayor percentil y lee la descripción completa tocándola.

## Cumplimiento: norma → requisito → cómo se cumple → evidencia

| Norma | Requisito | Cómo se cumple | Evidencia |
|---|---|---|---|
| ISO 9241-110 | Adecuación a la tarea | Una sola página con 3 pasos y solo lo necesario para priorizar: archivo, control de fechas, ranking, búsqueda y descarga. Sin opciones de modelo ni métricas técnicas. | Capturas; `index.html` |
| ISO 9241-110 | Autodescripción | Cada paso tiene título numerado y texto de ayuda. La zona de carga dice qué archivo y qué columna se exigen. Indicador de pasos con estado en texto ("actual", "completado", "pendiente"). La tabla tiene leyenda ("posición 1 = mayor riesgo"). | Capturas; prueba de teclado |
| ISO 9241-110 | Conformidad con lo esperado | Pasos numerados 1→2→3; botones con verbo ("Seleccionar archivo", "Verificar calidad", "Generar ranking", "Descargar CSV"); fechas en dd/mm/aaaa; números con formato es-PE. | Capturas |
| ISO 9241-110 | Control del usuario | Se puede cambiar de archivo o de top y volver a generar sin recargar. Orden por cualquier columna (o "Ordenar por" en móvil), búsqueda y paginación. Calidad y ranking son acciones explícitas. | `prueba_interfaz.json`: `orden_percentil_asc`, `busqueda_obra`, `movil_orden_percentil_asc_primera_fila` |
| ISO 9241-110 | Tolerancia a errores | La extensión se valida antes de enviar. Los códigos 415, 422 y 503 y los fallos de red se traducen a mensajes en español con "Qué hacer", sin trazas técnicas. El botón de ranking se deshabilita si no hay modelo o archivo válido. | `prueba_interfaz.json`: `error_sin_descripcion`, `error_extension`, `boton_ranking_deshabilitado_tras_extension_invalida` |
| ISO 9241-112 | Jerarquía visual | Encabezado azul, aviso ámbar y tres tarjetas de pasos. Después, resultado con resumen a la izquierda y tabla a la derecha. Títulos h1 → h2 → h3 sin saltos. | Capturas |
| ISO 9241-112 | Números alineados a la derecha | Posición, fecha, percentil, valores de calidad y tarjetas KPI con `text-align: right` y cifras tabulares. | `estilos.css` (`.num`, `.kpi__valor`) |
| ISO 9241-112 | Unidades y % explícitos | "0.11 %", "≤ 1 %", "99.2 %", "1.2 s", "6,182 procesos"; umbral escrito en cada fila de calidad. | Capturas |
| ISO 9241-112 | Máximo dos tipografías | `system-ui` para el texto y `ui-monospace` solo para códigos. | `estilos.css` (`--fuente`, `--mono`) |
| ISO 9241-210 | Diseño centrado en el usuario | Usuario objetivo y 3 escenarios definidos arriba. El diseño se corrigió dos veces tras revisar las capturas: la tabla de escritorio no cabía y en móvil obligaba a desplazarse de lado. | Esta sección; historial de git |
| ISO 9241-210 | Evaluación con usuarios | **Pendiente de verificar:** no se ha probado con analistas reales. Las pruebas son automáticas y heurísticas. | — |
| WCAG 2.1 AA 1.4.3 | Contraste ≥ 4.5:1 | Todas las combinaciones de texto miden entre 5.8:1 y 16.6:1 (tabla de contrastes abajo). | Tabla de contrastes; axe sin violaciones |
| WCAG 2.1 AA 2.1.1 / 2.4.7 | Teclado completo y foco visible | Todo es operable con Tab, Enter y Espacio. El encabezado ordenable es un `<button>`, la descripción tiene `tabindex="0"` y la tabla desplazable es foco. Anillo de foco de 3 px, #B45309, 5.0:1. Enlace "Saltar al contenido principal". | `teclado_tab`, `foco_visible: true` |
| WCAG 2.1 AA 1.3.1 / 3.3.2 / 4.1.2 | `<label>` en todos los controles | Archivo, top, búsqueda y los dos selectores de orden móvil tienen `<label for>`. Una prueba automática lo exige. | `tests/test_interfaz.py` |
| WCAG 2.1 AA 4.1.3 | Roles y `aria-live` | Estado del modelo `role="status"`, progreso `role="status"` con `aria-live="polite"`, errores `role="alert"` con `aria-live="assertive"`, conteo y paginación `polite`. Mientras procesa, el botón tiene `aria-busy`. | `tests/test_interfaz.py`; `index.html` |
| WCAG 2.1 AA 1.3.1 | Tabla con `<th scope>` | Encabezados `scope="col"` (y `scope="row"` en calidad), `aria-sort` en la columna ordenada, `<caption>`. En móvil se conservan roles explícitos `table/row/cell`. | `tests/test_interfaz.py`; axe |
| WCAG 2.1 AA 1.4.1 | No solo color | OK/Falla con texto y símbolo, "tipo no visto" con texto y ⚠, percentil con número además de la barra, estado del modelo en texto ("Modelo cargado: no. Motivo…"). | Capturas |
| WCAG 2.1 AA 3.1.1 | Idioma | `<html lang="es">`. | `tests/test_interfaz.py` |
| WCAG 2.1 AA 1.4.4 / 1.4.10 | Zoom al 200 % y reflujo | Con ventana de 1280 px al 200 % (640 px CSS) no hay desplazamiento horizontal de la página. La tabla pasa a tarjetas bajo 720 px. | `zoom200_sin_desplazamiento_horizontal_de_pagina: true` |
| WCAG 2.1 AA 2.3.3 (AAA, extra) | Movimiento reducido | La animación de progreso se desactiva con `prefers-reduced-motion`. | `estilos.css` |
| ISO/IEC 40500 | Equivale a WCAG 2.0 AA | Cubierto por las filas WCAG anteriores. | axe: 0 violaciones; Lighthouse: 100 |
| ISO/IEC 25010 | Reconocibilidad de la adecuación | El título dice qué hace la herramienta. El aviso fijo dice qué no es: ni probabilidad ni prueba de irregularidad, con AUC ≈ 0.69. | Capturas |
| ISO/IEC 25010 | Capacidad de aprendizaje | Flujo de 3 pasos con ayudas en línea; no requiere manual. | Escenarios |
| ISO/IEC 25010 | Operabilidad | Teclado, ratón y táctil; búsqueda, orden, paginación de 25 filas y CSV del resultado mostrado. | `prueba_interfaz.json` |
| ISO/IEC 25010 | Protección contra errores del usuario | Validación de extensión, botones deshabilitados sin requisitos y control de fechas antes del ranking. | `error_extension` |
| ISO/IEC 25010 | Estética de la interfaz | Paleta institucional sobria (#1F3F66, #F5F6F8, blanco), espaciado de 8 px, bordes de 6 px y sombras suaves. Rojo solo para errores y ámbar solo para avisos. | Capturas |
| ISO/IEC 25010 | Accesibilidad | WCAG 2.1 AA según las filas anteriores. | axe y Lighthouse |
| ISO/IEC 25010 | Eficiencia de desempeño | `/predecir` con el Excel real completo responde en 1.19–1.27 s (6,182 procesos). Lighthouse rendimiento 100 (LCP 0.3 s en escritorio y 1.3 s en móvil). | Sección de tiempos |

## Resultados de las pruebas

**Pruebas automáticas (`pytest`):** 36 pasan. `tests/test_interfaz.py` comprueba lo siguiente:
- `GET /` responde 200 y contiene "Ranking de riesgo".
- `/static/index.html`, `estilos.css` y `app.js` responden 200.
- Las rutas `/salud`, `/calidad` y `/predecir` siguen igual.
- Accesibilidad estática:
  - `lang="es"`;
  - `<label for>` en cada control;
  - `scope` en cada `<th>`;
  - regiones `aria-live` y `role="alert"`.
- No hay recursos externos ni CDN.

**Prueba con navegador** (`scripts/probar_interfaz.py`, Chrome real, contenedor Docker; resultado completo en `capturas/prueba_interfaz.json`):

| Comprobación | Resultado |
|---|---|
| Flujo completo en escritorio (top 100) | Calidad "OK"; botón "Procesando…" durante la espera; HTTP 200; 6,182 procesos; 25 filas por página; "Página 1 de 4" |
| Flujo completo en móvil (top 50) | Igual, en tarjetas; "Ordenar por percentil" funciona (primera fila 99.2 % en ascendente) |
| Orden por columna | `aria-sort="ascending"` en "Percentil de riesgo" tras pulsar |
| Búsqueda "obra" | "27 de 100 procesos coinciden con la búsqueda." |
| Archivo sin `descripcion_item` | "No se pudo completar: Falta la columna descripcion_item. Qué hacer: Use el archivo completo de CONVOCATORIAS del OECE…"; sin ranking |
| Archivo `.txt` | Rechazado antes de enviar; botón "Generar ranking" deshabilitado |
| Zoom 200 % (640 px CSS) y móvil (390 px) | Sin desplazamiento horizontal de la página |
| Teclado | Tab recorre: saltar al contenido → seleccionar archivo → mostrar top → enlaces del pie. Los botones deshabilitados no reciben foco hasta que hay archivo. Foco visible |

**Accesibilidad automática:**

| Herramienta | Vista | Resultado |
|---|---|---|
| axe-core 4.14.1 (WCAG 2.0/2.1 A y AA) | Escritorio, inicio | 0 violaciones; 25 reglas aprobadas |
| axe-core 4.14.1 | Escritorio, con resultados | 0 violaciones; 32 aprobadas; 1 regla "a revisar" (ver nota) |
| axe-core 4.14.1 | Móvil, con resultados | 0 violaciones; 32 aprobadas; 1 regla "a revisar" (ver nota) |
| Lighthouse 12.8.2 | Escritorio | Accesibilidad **100**, buenas prácticas 100, rendimiento 100 |
| Lighthouse 12.8.2 | Móvil | Accesibilidad **100**, buenas prácticas 100, rendimiento 100 |

Nota sobre la regla "a revisar" de axe (`color-contrast`, 4 nodos): son los símbolos ✓ decorativos (`aria-hidden="true"`) junto al texto "OK". axe no puede medir el contraste de un carácter no textual. Se revisó a mano: tienen el mismo color que el texto "OK", con 5.8:1.

Lighthouse se ejecutó sobre la página inicial (estado sin resultados), porque no puede hacer el flujo de subida. El estado con resultados se auditó con axe. Resumen en `capturas/lighthouse_resumen.json`.

**Contrastes medidos** (fórmula de luminancia relativa de WCAG):

| Combinación | Colores | Contraste |
|---|---|---|
| Texto principal sobre fondo | #1B1F24 / #F5F6F8 | 15.3:1 |
| Texto principal sobre tarjeta | #1B1F24 / #FFFFFF | 16.6:1 |
| Texto secundario | #4A5361 / #FFFFFF | 7.8:1 |
| Encabezado y botón principal | #FFFFFF / #1F3F66 | 10.7:1 |
| Botón secundario y enlaces | #1F3F66 / #FFFFFF | 10.7:1 |
| Cabecera de tabla | #1B1F24 / #E6EDF6 | 14.0:1 |
| Aviso (ámbar) | #5C4400 / #FFF4D6 | 8.4:1 |
| Error (rojo) | #A4161A / #FDECEC | 6.8:1 |
| Texto del error | #5E0B0E / #FDECEC | 12.0:1 |
| Estado OK (verde, con texto) | #1E6B3A / #E8F4EC | 5.8:1 |
| Botón deshabilitado | #4A5361 / #E3E6EB | 6.2:1 |
| Anillo de foco (no texto, ≥ 3:1) | #B45309 / #FFFFFF | 5.0:1 |
| Barra de percentil (no texto, ≥ 3:1) | #1F3F66 / #E3E6EB | 8.6:1 |

**Lista de verificación WCAG hecha a mano** (complementa a axe y Lighthouse):
- [x] 1.1.1 Contenido no textual: los íconos decorativos llevan `aria-hidden` y la barra de percentil tiene su número al lado.
- [x] 1.3.1 Información y relaciones: encabezados h1–h3, `<label>`, `<th scope>`, `<caption>`, `<dl>` en el resumen y `<nav>` en pasos y paginación.
- [x] 1.3.2 Secuencia significativa: el orden del DOM coincide con el visual en escritorio y móvil.
- [x] 1.4.1 Uso del color: ningún estado depende solo del color.
- [x] 1.4.3 Contraste mínimo y 1.4.11 contraste de no texto: ver la tabla.
- [x] 1.4.4 y 1.4.10 Zoom y reflujo: comprobados a 640 px y 390 px.
- [x] 1.4.12 Espaciado del texto: no hay alturas fijas en contenedores de texto.
- [x] 1.4.13 Contenido al pasar el ratón o al enfocar: la descripción se expande en la misma celda, sin capas emergentes que tapen contenido.
- [x] 2.1.1 Teclado y 2.1.2 sin trampas de foco.
- [x] 2.4.1 Saltar bloques: enlace "Saltar al contenido principal".
- [x] 2.4.2 Título de página descriptivo.
- [x] 2.4.3 Orden del foco lógico.
- [x] 2.4.6 Encabezados y etiquetas descriptivos.
- [x] 2.4.7 Foco visible.
- [x] 2.5.3 Etiqueta en el nombre: el texto visible del botón coincide con su nombre accesible.
- [x] 3.1.1 Idioma de la página.
- [x] 3.2.2 Al introducir datos: elegir archivo o top no envía nada por sí solo.
- [x] 3.3.1 Identificación de errores y 3.3.3 sugerencias: cada error dice qué pasó y qué hacer.
- [x] 4.1.2 Nombre, función y valor: controles nativos y `aria-sort` / `aria-busy`.
- [x] 4.1.3 Mensajes de estado: `role="status"` y `role="alert"`.
- [ ] Prueba con lector de pantalla real (NVDA o JAWS): **pendiente de verificar**.

## Tiempo de respuesta

Excel real de oct–nov 2026 (6,182 procesos, 1.5 MB), contenedor Docker en el mismo equipo:

| Medición | Resultado |
|---|---|
| `POST /predecir?top=100000` (todos), 5 corridas con curl | 1.19, 1.26, 1.19, 1.19 y 1.27 s (mediana 1.19 s) |
| `POST /calidad`, 3 corridas con curl | 0.78, 0.81 y 0.90 s |
| Desde el clic en "Generar ranking" hasta ver la tabla (navegador, escritorio, top 100) | 1.26 s |
| Lo mismo en móvil emulado (top 50) | 1.17 s |
| Carga inicial de la página (Lighthouse, LCP) | 0.3 s en escritorio y 1.3 s en móvil (con la limitación de red y CPU que simula Lighthouse) |

En la primera prueba con el servidor local, antes de Docker, el primer `/predecir` tardó 3.7 s porque incluyó la carga del modelo en memoria. Las siguientes llamadas quedaron en torno a 1.2 s.

## Cómo reproducir

```bash
docker build -t oece-leak .
docker run -p 8000:8000 -v "$(pwd)/results/producto/modelo:/modelo:ro" oece-leak
# abrir http://localhost:8000
pip install playwright        # usa el Chrome instalado si no hay navegador de Playwright
npm install axe-core          # opcional, para la auditoría
python scripts/probar_interfaz.py --url http://localhost:8000 --archivo CONVOCATORIAS.xlsx \
    --sin-texto CONVOCATORIAS_sin_descripcion.xlsx --axe node_modules/axe-core/axe.min.js --salida docs/capturas
```
