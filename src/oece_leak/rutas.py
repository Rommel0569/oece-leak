"""Rutas configurables por variables de entorno (la reproducción completa escribe en otra carpeta sin tocar results/)."""
import os

RAW = os.environ.get("OECE_RAW", "data/raw")
INTERIM = os.environ.get("OECE_INTERIM", "data/interim")
RES = os.environ.get("OECE_RESULTS", "results")
try:  # en el contenedor (usuario sin permisos de escritura) el servicio no necesita results/
    os.makedirs(RES, exist_ok=True)
except OSError:
    pass
