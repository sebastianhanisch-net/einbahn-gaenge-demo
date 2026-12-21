"""Presets: vollständig, innerhalb der Regler, Standard-Preset = Standardeinstellungen, und jedes zeigt mit seinem Seed das Verdikt, das sein Name verspricht."""

import pytest

import ein_constants as C
import ein_daten as D
import ein_evaluation as ev
import ein_live as L
import ein_presets as P


def test_every_preset_has_help_and_all_values_are_allowed():
    assert set(C.PRESETS) == set(C.PRESET_HELP)
    for name, preset in C.PRESETS.items():
        assert set(preset) <= set(P.PRESET_KEYS), name
        assert C.PRESET_HELP[name]
        for key, value in preset.items():
            spec = P.SETTING_SPECS[P.PRESET_KEYS[key]]
            if spec.choices is not None:
                assert value in spec.choices, (name, key)
            else:
                assert spec.lo <= value <= spec.hi, (name, key)


def test_setting_specs_cover_every_preset_key():
    assert set(P.PRESET_KEYS.values()) == set(P.SETTING_SPECS)


def test_default_preset_equals_the_default_settings():
    name = "Viel Verkehr (Voreinstellung)"
    for key, spec in P.SETTING_SPECS.items():
        assert P.preset_wert(name, key) == spec.default, key


def test_visible_controls_per_width():
    assert P.sichtbar(1, "einbahn") == {"breite_radio", "flaeche_radio", "folge_radio", "anteil_slider", "seed_input"}
    assert P.sichtbar(2, "einbahn") == {"breite_radio", "ordnung_radio", "anteil_slider", "seed_input"}
    assert "folge_radio" in P.sichtbar(2, "rechts")


@pytest.mark.parametrize("name,art,wort", [
    ("Viel Verkehr (Voreinstellung)", "success", "Ja, hier lohnt sich die Einbahn"),
    ("Wenig Verkehr", "info", "Nein, hier lohnt sich die Einbahn nicht"),
    ("Blockregelung", "warning", "ab Takt 17 fest"),
    ("Längere Gänge", "success", "Ja, hier lohnt sich die Einbahn"),
    ("Zwei Spuren, Einbahn", "info", "Nein, hier lohnt sich die Einbahn nicht"),
    ("Zwei Spuren, Rechtsverkehr", "warning", "ab Takt 28 fest")])
def test_preset_verdict(name, art, wort):
    breite = P.preset_wert(name, "breite_radio")
    flaeche = "zwei" if breite == 2 else P.preset_wert(name, "flaeche_radio")
    ordnung = P.preset_wert(name, "ordnung_radio") if breite == 2 else "einbahn"
    folge = P.preset_wert(name, "folge_radio") if "folge_radio" in P.sichtbar(breite, ordnung) else "umlauf"
    n = D.fahrzeuge(flaeche, P.preset_wert(name, "anteil_slider"))
    seed = P.preset_wert(name, "seed_input")
    frei = L.kennzahlen(L.simuliere(flaeche, "frei", "umlauf", n, seed))
    rechts = L.kennzahlen(L.simuliere(flaeche, ordnung, folge, n, seed))
    zeile = {key: next(z for z in D.kurve(key) if z["n"] == D.naechstes_n(flaeche, n)) for key in (flaeche + "|frei", D.schluessel(flaeche, ordnung, folge))}
    ergebnis, text = ev.verdikt_lauf(ordnung, n, frei, rechts, zeile[flaeche + "|frei"], zeile[D.schluessel(flaeche, ordnung, folge)])
    assert ergebnis == art and wort in text, text
