"""Layout (DEMO-PLAYBOOK §2): fester Kopf, Schnellstart oben in der Seitenleiste, aktives Preset hervorgehoben.

Die Hervorhebung ist zustandslos (`aktives_preset` vergleicht jeden sichtbaren Regler mit dem Preset). Fläche, Verkehrsordnung und Folgeregel sind je nach
Gangbreite ausgeblendet; die Tests prüfen jeden Regler dort, wo er zu sehen ist."""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

import ein_constants as C
import ein_presets as P
from conftest import TIMEOUT

APP = str(Path(__file__).resolve().parent.parent / "app.py")
REGLER_ARTEN = ("slider", "number_input", "select_slider", "selectbox", "radio", "toggle", "checkbox", "text_input")


def _app() -> AppTest:
    at = AppTest.from_file(APP, default_timeout=TIMEOUT)
    at.run()
    assert not at.exception, [str(e) for e in at.exception]
    return at


def _typen(at) -> dict:
    return {b.label: b.proto.type for b in at.sidebar.button if b.label in C.PRESETS}


def _regler(at, key):
    for art in REGLER_ARTEN:
        try:
            return getattr(at.sidebar, art)(key=key)
        except KeyError:
            continue
    raise AssertionError(f"Regler {key} steht nicht in der Seitenleiste")


def _keys(at) -> set:
    return {w.key for art in REGLER_ARTEN for w in getattr(at.sidebar, art) if w.key}


def _anderer_wert(spec, jetzt):
    if spec.choices is not None:
        return next(c for c in spec.choices if c != jetzt)
    return spec.hi if jetzt != spec.hi else spec.lo


def test_presets_stehen_in_der_seitenleiste_und_nicht_im_hauptbereich():
    at = _app()
    assert [b.label for b in at.sidebar.button][: len(C.PRESETS)] == list(C.PRESETS)
    assert not [b for b in at.main.button if b.label in C.PRESETS]


def test_titel_steht_im_festen_kopf():
    at = _app()
    assert "st-key-kopf" in " ".join(h.proto.body for h in at.get("html"))
    assert at.title[0].value


def test_beim_start_ist_genau_das_standard_preset_hervorgehoben():
    typen = _typen(_app())
    assert [name for name, typ in typen.items() if typ == "primary"] == [next(iter(C.PRESETS))]


@pytest.mark.parametrize("name", list(C.PRESETS))
def test_angeklicktes_preset_setzt_die_regler_ist_hervorgehoben_und_bleibt_es(name):
    at = _app()
    at.sidebar.button(key=f"preset_{name}").click().run()
    assert not at.exception
    assert [n for n, typ in _typen(at).items() if typ == "primary"] == [name]
    breite, ordnung = P.preset_wert(name, "breite_radio"), P.preset_wert(name, "ordnung_radio")
    assert _keys(at) == P.sichtbar(breite, ordnung)
    for key in P.sichtbar(breite, ordnung):
        assert _regler(at, key).value == P.preset_wert(name, key), key
    at.run()
    assert [n for n, typ in _typen(at).items() if typ == "primary"] == [name]


@pytest.mark.parametrize("breite,ordnung", [(1, "einbahn"), (2, "einbahn"), (2, "rechts")])
def test_jeder_regler_der_seitenleiste_steht_in_setting_specs_und_sichtbar_stimmt(breite, ordnung):
    at = _app()
    at.sidebar.radio(key="breite_radio").set_value(breite).run()
    if breite == 2:
        at.sidebar.radio(key="ordnung_radio").set_value(ordnung).run()
    assert not at.exception
    assert _keys(at) - set(P.SETTING_SPECS) == set()
    assert _keys(at) == P.sichtbar(breite, ordnung)


@pytest.mark.parametrize("state_key,breite,ordnung", [
    ("breite_radio", 1, "einbahn"), ("flaeche_radio", 1, "einbahn"), ("folge_radio", 1, "einbahn"), ("anteil_slider", 1, "einbahn"),
    ("seed_input", 1, "einbahn"), ("ordnung_radio", 2, "einbahn"), ("folge_radio", 2, "rechts")])
def test_jede_aenderung_eines_sichtbaren_reglers_hebt_die_hervorhebung_auf(state_key, breite, ordnung):
    name = next(n for n in C.PRESETS if P.preset_wert(n, "breite_radio") == breite and (breite == 1 or P.preset_wert(n, "ordnung_radio") == ordnung))
    at = _app()
    at.sidebar.button(key=f"preset_{name}").click().run()
    assert _typen(at)[name] == "primary"
    regler = _regler(at, state_key)
    regler.set_value(_anderer_wert(P.SETTING_SPECS[state_key], regler.value)).run()
    assert not at.exception
    assert _typen(at)[name] == "secondary"
    at.sidebar.button(key=f"preset_{name}").click().run()
    assert _typen(at)[name] == "primary"


def test_ausgeblendeter_regler_behaelt_seinen_wert():
    at = _app()
    at.sidebar.radio(key="flaeche_radio").set_value("lang").run()
    at.sidebar.radio(key="breite_radio").set_value(2).run()
    at.sidebar.radio(key="breite_radio").set_value(1).run()
    assert at.sidebar.radio(key="flaeche_radio").value == "lang" and not at.exception
