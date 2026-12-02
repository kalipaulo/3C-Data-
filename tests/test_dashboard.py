"""
Test de fumée du dashboard : l'application démarre et se réaffiche après un changement de filtre,
sans exception. Ignoré si les données n'ont pas encore été générées.
"""

from pathlib import Path

import pytest

streamlit_testing = pytest.importorskip("streamlit.testing.v1")

RACINE = Path(__file__).resolve().parents[1]
APP = RACINE / "dashboards" / "app.py"
DONNEES = RACINE / "data" / "processed" / "crops_analysis.csv"

pytestmark = pytest.mark.skipif(not DONNEES.exists(), reason="crops_analysis.csv absent : lance le notebook 02")


def test_demarrage():
    app = streamlit_testing.AppTest.from_file(str(APP), default_timeout=120).run()
    assert not app.exception


def test_changement_de_famille():
    app = streamlit_testing.AppTest.from_file(str(APP), default_timeout=120).run()
    app.sidebar.selectbox[0].select("Légumineuses & oléagineux").run()
    assert not app.exception
