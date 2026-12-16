"""Genera un archivo único con todas las tablas de resultados a partir de results/ (nada se escribe a mano).

Uso (desde la raíz del proyecto):
    python scripts/consolidar_tablas.py

Salidas:
    results/TABLAS_FINALES.md    (tablas legibles, con IC combinados "valor [lo, hi]")
    results/TABLAS_FINALES.xlsx  (una hoja por tabla con TODAS las columnas del CSV, más una hoja "indice")

Cada tabla indica: archivo de origen, SHA-256 (12 primeros caracteres), B (remuestreos del bootstrap por entidad),
semillas y estado (final / exploratoria / descartada / descriptiva). B se lee de la columna `B` del CSV cuando existe;
si no existe, se toma del registro de abajo, que documenta la configuración con la que el código generó ese archivo.
No usar este archivo para redactar capítulos sin revisar el estado de cada tabla.
"""
import datetime as dt
import glob
import hashlib
import os
import sys

import pandas as pd

sys.stdout.reconfigure(encoding="utf-8")
RES = os.environ.get("OECE_RESULTS", "results")

# (id, título, patrón en results/, columnas clave, métricas, semillas, B si no está en el CSV, estado, nota)
REGISTRO = [
    ("T01", "Procesos y tasa de desierto por cohorte (2018-2026)", "punto6_tasas_por_cohorte_*.csv",
     ["cohorte"], ["n", "tasa_desierto"], "n/a", "n/a", "descriptiva", "Unidad: proceso; parciales excluidos."),
    ("T02", "Control de calidad de fechas por año y clase (falla si > 1 %)", "calidad_fechas_2018_2026_*.csv",
     ["cohorte", "y"], ["fin_de_semana", "dias_prop_neg", "dias_bases_neg", "n"], "n/a", "n/a", "final", "Proporciones (0.01 = 1 %)."),
    ("T03", "Ablación de fugas (H1): fechas correctas vs lectura dayfirst simulada", "ablacion_fugas_2026-*.csv",
     ["lectura", "split", "experimento"], ["auc", "ap", "captura10", "carga10", "d_auc"], None, None, "final",
     "d_auc = diferencia pareada frente a la base limpia de la misma lectura y split."),
    ("T04", "Rolling-origin 2021-2025 por año (H2/H3)", "rolling_2026-*.csv",
     ["split", "experimento"], ["n_test", "tasa_desierto", "auc", "ap", "captura10", "carga10", "d_auc"], None, None, "final",
     "split = año de prueba; entrenamiento 2019..año-1; d_auc frente a la regla."),
    ("T05", "Rolling-origin: diferencias pareadas agrupadas 2021-2025 (H2)", "rolling_diferencias_pareadas_2026-*.csv",
     ["comparacion"], ["d_auc"], "3", None, "final", "lo/hi = IC 95 % por entidad."),
    ("T06", "H3: AUC 2025 por tipo de proceso visto vs nuevo", "h3_2025_vistos_vs_nuevos_*.csv",
     ["experimento", "split"], ["n_test", "tasa_desierto", "auc", "ap", "captura10", "carga10"], "3", None, "final",
     "Entrenado 2019-2024. Regla con tipo nuevo = constante (AUC 0.5 por construcción)."),
    ("T07", "H3: share mensual de tipos de proceso nuevos (2024-2025)", "h3_share_tipos_nuevos_mensual_*.csv",
     ["mes_conv"], ["n", "share_tipo_nuevo", "tasa_desierto"], "n/a", "n/a", "descriptiva",
     "Primer tipo nuevo: 22-abr-2025. Causa normativa: coincide con Ley 32069 (fecha del reglamento pendiente de verificar)."),
    ("T08", "H3: AUC mensual 2025 (sin IC)", "h3_auc_mensual_2025_*.csv",
     ["mes"], ["n", "share_nuevo", "auc_gbm", "auc_regla"], "3", "sin IC", "final", ""),
    ("T09", "Variante con reentrenamiento (exploratoria)", "h3_variante_reentrenamiento_*.csv",
     ["experimento", "split"], ["n_train", "n_test", "auc", "ap", "d_auc"], "3", None, "exploratoria",
     "Entrena con 2019-2024 + 2025 previo al corte; prueba mayo-dic 2025."),
    ("T10", "Calibración (isotónica ajustada solo en validación 2023)", "calibracion_2026-*.csv",
     ["prueba", "modelo"], ["n", "tasa_desierto", "brier", "pendiente_calibracion", "intercepto", "ece10", "prob_media", "auc"], "3", None, "final",
     "Entrenamiento 2019-2022."),
    ("T11", "Calibración por deciles", "calibracion_deciles_*.csv",
     ["prueba", "modelo", "decil"], ["n", "prob_media", "tasa_obs"], "3", "n/a", "final", ""),
    ("T12", "Carga de revisión (top 5/10/20 %)", "carga_revision_*.csv",
     ["periodo", "top", "modelo"], ["n", "tasa_desierto", "captura", "carga", "carga_azar"], "3", None, "final",
     "carga = procesos a revisar por desierto detectado; entrenamiento 2019-2023."),
    ("T13", "SHAP por grupos de variables (Shapley exacto por grupos, escala probabilidad)", "shap_grupos_*.csv",
     ["anio", "grupo"], ["shap_medio_abs", "share", "share_sd_semillas"], "3", "n/a", "final",
     "Resumen calculado aquí: media y SD entre semillas. N=800 por año, 40 filas de fondo."),
    ("T14", "Subgrupos 2024-2025 (tipo de entidad, objeto, departamento con n >= 2000)", "subgrupos_*.csv",
     ["variable", "grupo"], ["n", "tasa_desierto", "auc_regla", "auc_GBM_B+historia", "cap10_GBM_B+historia"], "3", None, "final", ""),
    ("T15", "Reconvocatoria (claves, rezagos, placebo dentro de clave)", "reconvocatoria_2026-*.csv",
     ["split", "experimento"], ["auc", "ap", "captura10", "carga10", "d_auc"], "1 (semilla 0)", None, "descartada",
     "Exploratoria. El placebo dentro de clave filtra la propia y (diseño defectuoso). Ver T16-T17."),
    ("T16", "Placebo global y descomposición existencia/resultado previo", "placebo_global_*.csv",
     ["split", "experimento"], ["auc", "ap", "captura10", "carga10", "d_auc"], "1 (semilla 0)", None, "descartada", "Exploratoria."),
    ("T17a", "Script de comparación de reconvocatoria (del autor) con fechas correctas", "comparacion_reconvocatoria_fechas_correctas.csv",
     ["tipo", "clave", "ventana"], ["valor"], "1 (random_state=0)", "sin IC", "diagnóstico", "GBM 150 iteraciones fijas."),
    ("T17b", "Script de comparación de reconvocatoria con lectura dayfirst simulada", "comparacion_reconvocatoria_SIMULADO_dayfirst.csv",
     ["tipo", "clave", "ventana"], ["valor"], "1 (random_state=0)", "sin IC", "diagnóstico",
     "Reproduce las cifras del pipeline original (artefacto de fechas)."),
    ("T18", "Razón desiertos/contratados con previo de la misma clave, por mes", "razon_previo_por_mes_*.csv",
     ["clave", "mes_conv"], ["mean_y0", "mean_y1", "razon"], "n/a", "n/a", "descriptiva", ""),
    ("T19", "Punto 6: prueba fuera de tiempo ene-sep 2026", "punto6_prueba_2026_*.csv",
     ["experimento", "ventana_train"], ["n_test", "tasa_desierto", "auc", "ap", "prec10", "captura10", "carga10", "d_auc"], None, None, "final",
     "d_auc = B - A pareado (misma familia de modelo)."),
    ("T20", "Punto 6: hipótesis fijadas antes de ver resultados", "punto6_hipotesis_*.csv",
     ["hipotesis"], ["estimacion", "ic_lo", "ic_hi", "cumple_puntual", "cumple_ic"], "3", None, "final", ""),
    ("T21", "Punto 6: AUC y tasa mensual 2026 (justificación del corte)", "punto6_auc_mensual_2026_*.csv",
     ["mes"], ["n", "tasa_desierto", "pct_tipo_no_visto_2019_2025", "auc GBM+historia A", "auc GBM+historia B", "auc regla B"], "3", "sin IC", "final", ""),
    ("T22", "Punto 6: procesos 2026 con tipo de proceso no visto", "punto6_tipos_no_vistos_*.csv",
     ["referencia"], ["pct", "n"], "n/a", "n/a", "descriptiva", ""),
    ("T23", "Punto 6: sensibilidad del AUC 2025 (modelo A) con y sin abril de 2025", "punto6_sensibilidad_abril2025_*.csv",
     ["experimento", "split"], ["n_test", "tasa_desierto", "auc", "ap", "prec10", "carga10"], None, None, "final", ""),
]

OBSOLETOS = {
    "metricas_tr2019-2020_te2022-2023_seed0_2026-12-15.csv": "configuración GBM anterior al control oficial; no usar",
    "metricas_tr2019-2023_te2024-2025_seed0_2026-12-15.csv": "configuración GBM anterior al control oficial; no usar",
    "ablacion_fugas_B300_exploratoria.csv": "versión B=300 de T03; reemplazada",
    "rolling_B300_exploratoria.csv": "versión B=300 de T04; reemplazada",
    "rolling_diferencias_pareadas_B300_exploratoria.csv": "versión B=300 de T05; reemplazada",
    "comparacion_reconvocatoria.csv": "copia de T17a (la escribe el script del autor)",
}


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        h.update(f.read())
    return h.hexdigest()[:12]


def ultimo(patron):
    xs = sorted(p for p in glob.glob(os.path.join(RES, patron)) if "B300" not in p)
    return xs[-1] if xs else None


def combinar_ic(df, metricas):
    out = pd.DataFrame(index=df.index)
    for m in metricas:
        if m not in df.columns:
            continue
        lo, hi = f"{m}_lo", f"{m}_hi"
        if m == "d_auc" and "lo" in df.columns and lo not in df.columns:
            lo, hi = "lo", "hi"
        if lo in df.columns and hi in df.columns:
            out[m] = [("" if pd.isna(v) else f"{v:.4f} [{a:.4f}, {b:.4f}]") for v, a, b in zip(df[m], df[lo], df[hi])]
        else:
            out[m] = df[m].map(lambda v: f"{v:.4f}" if isinstance(v, float) else v)
    return out


def a_markdown(df):
    cols = [str(c) for c in df.columns]
    filas = ["| " + " | ".join(cols) + " |", "|" + "|".join("---" for _ in cols) + "|"]
    for _, r in df.iterrows():
        filas.append("| " + " | ".join("" if pd.isna(v) else str(v) for v in r.values) + " |")
    return "\n".join(filas)


def main():
    ahora = dt.datetime.now().strftime("%Y-%m-%d %H:%M")
    md = [f"# Tablas de resultados (generado automáticamente)\n",
          f"Generado: {ahora} con `scripts/consolidar_tablas.py` a partir de `results/`. No editar a mano.\n",
          "B = remuestreos del bootstrap agrupado por entidad (IC 95 % percentil). Formato de métricas: `valor [IC lo, IC hi]`.\n",
          "Estados: **final** (cifra para tesis/artículo), **exploratoria**, **descartada**, **diagnóstico**, **descriptiva**.\n"]
    indice, hojas = [], {}
    for tid, titulo, patron, claves, metricas, semillas, b_reg, estado, nota in REGISTRO:
        f = ultimo(patron)
        if f is None:
            indice.append(dict(id=tid, titulo=titulo, archivo="(no encontrado)", sha256="", B="", semillas="", estado="pendiente", nota=nota))
            md.append(f"\n## {tid}. {titulo}\n\n**Pendiente:** no se encontró `{patron}` en results/.\n")
            continue
        df = pd.read_csv(f)
        if tid == "T13":  # resumen de SHAP por año y grupo
            df = df.groupby(["anio", "grupo"]).agg(shap_medio_abs=("shap_medio_abs", "mean"), share=("share", "mean"),
                                                   share_sd_semillas=("share", "std")).reset_index().sort_values(["anio", "share"], ascending=[True, False])
        B = str(int(df["B"].iloc[0])) if "B" in df.columns else b_reg
        sem = str(int(df["semillas"].iloc[0])) if (semillas is None and "semillas" in df.columns) else (semillas or "3")
        vista = pd.concat([df[[c for c in claves if c in df.columns]].reset_index(drop=True),
                           combinar_ic(df.reset_index(drop=True), metricas)], axis=1)
        nombre = os.path.basename(f)
        indice.append(dict(id=tid, titulo=titulo, archivo=nombre, sha256=sha(f), B=B, semillas=sem, estado=estado, nota=nota, filas=len(df)))
        md.append(f"\n## {tid}. {titulo}\n\n- Archivo de origen: `results/{nombre}` (sha256 {sha(f)})\n- B: {B} · Semillas: {sem} · Estado: **{estado}**"
                  + (f"\n- Nota: {nota}" if nota else "") + f"\n\n{a_markdown(vista)}\n")
        hojas[tid] = df
    md.append("\n## Archivos de results/ que NO se usan\n\n" + "\n".join(f"- `{k}`: {v}" for k, v in OBSOLETOS.items() if os.path.exists(os.path.join(RES, k))) + "\n")
    with open(os.path.join(RES, "TABLAS_FINALES.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(md))
    with pd.ExcelWriter(os.path.join(RES, "TABLAS_FINALES.xlsx")) as xw:
        pd.DataFrame(indice).to_excel(xw, sheet_name="indice", index=False)
        for tid, df in hojas.items():
            df.to_excel(xw, sheet_name=tid, index=False)
    print(pd.DataFrame(indice)[["id", "archivo", "B", "semillas", "estado"]].to_string(index=False))
    print("\nEscrito: results/TABLAS_FINALES.md y results/TABLAS_FINALES.xlsx")


if __name__ == "__main__":
    main()
