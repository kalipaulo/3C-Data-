"""
Tests de fumée du dashboard : l'application démarre et se réaffiche après un changement de filtre,
sans exception. Ignorés si les données n'ont pas encore été générées.
"""

from pathlib import Path

import pytest

streamlit_testing = pytest.importorskip("streamlit.testing.v1")

RACINE = Path(__file__).resolve().parents[1]
APP = RACINE / "dashboards" / "app.py"
DONNEES = RACINE / "data" / "processed" / "crops_analysis.csv"

pytestmark = pytest.mark.skipif(not DONNEES.exists(), reason="crops_analysis.csv absent : lance le notebook 02")

INDICATEURS = ["Rendement médian (t/ha)", "Production moyenne par an (t)", "Surface moyenne par an (ha)",
               "Évolution du rendement (% par an)"]


def lancer():
    return streamlit_testing.AppTest.from_file(str(APP), default_timeout=120).run()


def selecteur(app, libelle):
    return next(s for s in app.selectbox if s.label == libelle)


def test_demarrage():
    assert not lancer().exception


def test_changement_de_famille():
    app = lancer()
    app.sidebar.selectbox[0].select("Légumineuses & oléagineux").run()
    assert not app.exception


@pytest.mark.parametrize("niveau", ["Pays", "Zones administratives"])
def test_carte_tous_les_indicateurs(niveau):
    app = lancer()
    app.radio[0].set_value(niveau)
    for indicateur in INDICATEURS:
        selecteur(app, "Indicateur").select(indicateur).run()
        assert not app.exception, f"{niveau} / {indicateur}"


def test_carte_zoom_sur_un_pays():
    app = lancer()
    app.radio[0].set_value("Zones administratives")
    zoom = selecteur(app, "Zoom sur")
    zoom.select(zoom.options[1]).run()
    assert not app.exception


def test_aucun_filtre_ne_retient_de_ligne():
    app = lancer()
    app.sidebar.multiselect[0].set_value([]).run()
    assert not app.exception
