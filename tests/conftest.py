"""Configuración de pytest para la suite de monitoreo de deforestación.

Agrega al ``sys.path`` las carpetas ``src`` y ``dashboard`` del repositorio, de
modo que ``import calcular_umbrales`` e ``import datos`` funcionen sin instalar
el proyecto. Las rutas se calculan relativas a la raíz del repo a partir de
``__file__`` (este archivo vive en ``<repo>/tests/conftest.py``).
"""
import sys
from pathlib import Path

import pytest

RAIZ_REPO = Path(__file__).resolve().parents[1]
DIR_SRC = RAIZ_REPO / "src"
DIR_DASHBOARD = RAIZ_REPO / "dashboard"

for carpeta in (DIR_SRC, DIR_DASHBOARD):
    ruta = str(carpeta)
    if ruta not in sys.path:
        sys.path.insert(0, ruta)

# Rutas a los CSV reales usados por los tests de reproducción e integración.
RUTA_MAESTRO = RAIZ_REPO / "data" / "raw" / "Master_Dataset_ANP_Final_ML.csv"
RUTA_DASHBOARD = RAIZ_REPO / "dashboard" / "datos_dashboard.csv"


@pytest.fixture
def raiz_repo():
    return RAIZ_REPO


@pytest.fixture
def ruta_maestro():
    return RUTA_MAESTRO


@pytest.fixture
def ruta_dashboard():
    return RUTA_DASHBOARD
