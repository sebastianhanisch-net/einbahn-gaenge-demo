"""End-to-end mit Streamlits AppTest: Standard, jeder Knopf, jeder Regler an beiden Grenzen und in jeder Auswahl, Permalink, Zahlen der Ergebniszeile."""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

import ein_constants as C
from conftest import TIMEOUT

APP_PATH = str(Path(__file__).resolve().parent.parent / "app.py")


def _fresh_app(query=None) -> AppTest:
    at = AppTest.from_file(APP_PATH)
    for key, value in (query or {}).items():
        at.query_params[key] = value
    at.run(timeout=TIMEOUT)
    assert not at.exception, [str(e) for e in at.exception]
    return at


def _ok(at):
    assert not at.exception, [str(e) for e in at.exception]
    return at


def test_standardeinstellung_zeigt_die_erwarteten_zahlen():
    at = _fresh_app()
    werte = {m.label: m.value for m in at.metric}
    assert werte["Ziele je Takt, freie Gänge"] == "1,955" and werte["Ziele je Takt, Einbahn"] == "2,792"
    assert werte["Stillstand ab, Einbahn"] == "keiner" and werte["Mittlerer Weg, Einbahn (Felder)"] == "22,9"
    assert len(at.get("plotly_chart")) == 4
    assert "Ja, hier lohnt sich die Einbahn" in " ".join(e.value for e in at.success)


@pytest.mark.parametrize("index", range(len(C.PRESETS) + 1))
def test_jeder_knopf_der_seitenleiste_laeuft_durch(index):
    at = _fresh_app()
    assert len(at.sidebar.button) == len(C.PRESETS) + 1
    _ok(at.sidebar.button[index].click().run(timeout=TIMEOUT))


@pytest.mark.parametrize("breite", C.BREITEN)
@pytest.mark.parametrize("rand", ["min", "max"])
def test_die_belegung_an_beiden_grenzen(breite, rand):
    at = _fresh_app()
    _ok(at.sidebar.radio(key="breite_radio").set_value(breite).run(timeout=TIMEOUT))
    regler = at.slider[0]
    _ok(regler.set_value(int(regler.min if rand == "min" else regler.max)).run(timeout=TIMEOUT))


@pytest.mark.parametrize("flaeche", C.FLAECHEN_EINSPURIG)
@pytest.mark.parametrize("folge", C.FOLGEN)
def test_jede_einspurige_auswahl(flaeche, folge):
    at = _fresh_app()
    _ok(at.sidebar.radio(key="flaeche_radio").set_value(flaeche).run(timeout=TIMEOUT))
    _ok(at.sidebar.radio(key="folge_radio").set_value(folge).run(timeout=TIMEOUT))
    _ok(at.main.radio(key="ansicht_radio").set_value("folge").run(timeout=TIMEOUT))


@pytest.mark.parametrize("ordnung,folge", [("einbahn", None), ("rechts", "umlauf"), ("rechts", "zone")])
def test_jede_zweispurige_auswahl(ordnung, folge):
    at = _fresh_app()
    _ok(at.sidebar.radio(key="breite_radio").set_value(2).run(timeout=TIMEOUT))
    _ok(at.sidebar.radio(key="ordnung_radio").set_value(ordnung).run(timeout=TIMEOUT))
    if folge is None:
        assert not [r for r in at.main.radio if r.key == "ansicht_radio"]
        assert [m.label for m in at.metric][2] == "Stillstand ab, Einbahn"
        assert not [r for r in at.sidebar.radio if r.key == "folge_radio"]
        assert any("Blockregelung ist dafür nicht gerechnet" in c.value for c in at.caption)
    else:
        _ok(at.sidebar.radio(key="folge_radio").set_value(folge).run(timeout=TIMEOUT))
        _ok(at.main.radio(key="ansicht_radio").set_value("folge").run(timeout=TIMEOUT))


def test_permalink_setzt_die_regler():
    at = _fresh_app({"breite": "2", "ordnung": "rechts", "folge": "zone", "anteil": "12", "seed": "7"})
    assert at.sidebar.radio(key="breite_radio").value == 2 and at.sidebar.radio(key="ordnung_radio").value == "rechts"
    assert at.sidebar.radio(key="folge_radio").value == "zone" and at.slider[0].value == 12 and at.number_input[0].value == 7
    assert any("60 Fahrzeuge" in c.value for c in at.caption)


def test_permalink_begrenzt_unsinn():
    at = _fresh_app({"breite": "7", "flaeche": "nix", "anteil": "999", "seed": "-3"})
    assert at.sidebar.radio(key="breite_radio").value == 1 and at.sidebar.radio(key="flaeche_radio").value == "standard"
    assert at.slider[0].value == C.ANTEIL_MAX and at.number_input[0].value == 0
