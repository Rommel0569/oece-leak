# Imagen del servicio web. NO incluye datos, resultados, referencias ni claves (ver .dockerignore).
# El modelo se monta al ejecutar:  docker run -p 8000:8000 -v <ruta>/results/producto/modelo:/modelo:ro oece-leak
FROM python:3.13-slim
WORKDIR /srv
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 OECE_MODELO=/modelo OECE_RESULTS=/tmp/oece
COPY pyproject.toml README.md LICENSE ./
COPY src ./src
RUN pip install --no-cache-dir ".[web]" && rm -rf build src/*.egg-info
COPY app ./app
RUN useradd --create-home oece
USER oece
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
