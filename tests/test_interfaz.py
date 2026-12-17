"""Interfaz web: GET / y archivos estáticos, más comprobaciones estáticas de accesibilidad (WCAG 2.1 AA)."""
import re
from html.parser import HTMLParser
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

import app.main as web

ESTATICOS = Path(web.__file__).resolve().parent / "static"


@pytest.fixture(scope="module")
def cliente():
    return TestClient(web.app)


def test_inicio_responde_200_con_el_titulo(cliente):
    r = cliente.get("/")
    assert r.status_code == 200 and "text/html" in r.headers["content-type"]
    assert "Ranking de riesgo" in r.text


@pytest.mark.parametrize("archivo,tipo", [("index.html", "text/html"), ("estilos.css", "text/css"), ("app.js", "javascript")])
def test_archivos_estaticos_responden_200(cliente, archivo, tipo):
    r = cliente.get(f"/static/{archivo}")
    assert r.status_code == 200 and tipo in r.headers["content-type"]


def test_las_rutas_del_api_no_cambian(cliente):
    rutas = {(m, r.path) for r in web.app.routes for m in getattr(r, "methods", ())}
    assert {("GET", "/salud"), ("POST", "/calidad"), ("POST", "/predecir")} <= rutas


class _Html(HTMLParser):
    def __init__(self):
        super().__init__(); self.tags = []

    def handle_starttag(self, tag, attrs):
        self.tags.append((tag, dict(attrs)))


def _parse():
    p = _Html(); p.feed((ESTATICOS / "index.html").read_text(encoding="utf-8")); return p.tags


def test_html_accesible_lang_labels_th_scope_aria_live():
    tags = _parse()
    assert ("html", {"lang": "es"}) in [(t, {k: v for k, v in a.items() if k == "lang"}) for t, a in tags if t == "html"]
    fors = {a.get("for") for t, a in tags if t == "label"}
    controles = [a.get("id") for t, a in tags if t in ("input", "select", "textarea")]
    assert controles and all(c in fors for c in controles), "todo control necesita <label for>"
    assert all(a.get("scope") in ("col", "row") for t, a in tags if t == "th")
    vivos = {a.get("id") for t, a in tags if a.get("aria-live")}
    assert {"progreso", "mensajes", "estado"} <= vivos
    assert any(a.get("role") == "alert" for t, a in tags)


def test_sin_recursos_externos_ni_cdn():
    """Debe funcionar sin conexión: ningún script, hoja de estilos o fuente desde otro dominio."""
    for nombre in ("index.html", "estilos.css", "app.js"):
        texto = (ESTATICOS / nombre).read_text(encoding="utf-8")
        assert not re.search(r"""(src|href)=["']https?://(?!github\.com|www\.gob\.pe)""", texto)
        assert "@import" not in texto and "cdn" not in texto.lower()
