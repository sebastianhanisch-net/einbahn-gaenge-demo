"""Permalink (Begrenzen), Presets und Zufalls-Seed-Button (Standardmuster aus dem Demo-Portfolio).

Drei Regler sind je nach Gangbreite ausgeblendet (KEPT): Fläche (nur Breite 1), Verkehrsordnung (nur Breite 2) und Folgeregel (nicht bei zweispuriger
Einbahn). Preset und Permalink legen ihren Wert nur in KEPT ab; der Regler nimmt ihn, sobald er gezeichnet wird (`seed_widget`)."""

import random
from dataclasses import dataclass

import streamlit as st

import ein_constants as C


@dataclass(frozen=True)
class SettingSpec:
    url_param: str
    caster: type
    default: object
    lo: float | None = None
    hi: float | None = None
    choices: tuple | None = None


SETTING_SPECS = {
    "breite_radio": SettingSpec("breite", int, C.DEFAULT_BREITE, choices=C.BREITEN),
    "flaeche_radio": SettingSpec("flaeche", str, C.DEFAULT_FLAECHE, choices=C.FLAECHEN_EINSPURIG),
    "ordnung_radio": SettingSpec("ordnung", str, C.DEFAULT_ORDNUNG, choices=C.ORDNUNGEN_BREIT),
    "folge_radio": SettingSpec("folge", str, C.DEFAULT_FOLGE, choices=C.FOLGEN),
    "anteil_slider": SettingSpec("anteil", int, C.DEFAULT_ANTEIL, C.ANTEIL_MIN, C.ANTEIL_MAX),
    "seed_input": SettingSpec("seed", int, C.DEFAULT_SEED, 0, C.SEED_MAX),
}
PRESET_KEYS = {"breite": "breite_radio", "flaeche": "flaeche_radio", "ordnung": "ordnung_radio", "folge": "folge_radio", "anteil": "anteil_slider",
               "seed": "seed_input"}
KEPT = {key: "_kept_" + key for key in ("flaeche_radio", "ordnung_radio", "folge_radio")}


def wert(state_key):
    """Wirksamer Wert eines Reglers, auch wenn er gerade ausgeblendet ist."""
    default = SETTING_SPECS[state_key].default
    if state_key in KEPT:
        return st.session_state.get(state_key, st.session_state.get(KEPT[state_key], default))
    return st.session_state.get(state_key, default)


def sichtbar(breite: int, ordnung: str) -> set:
    """Schlüssel der Regler, die bei dieser Gangbreite und Verkehrsordnung gezeichnet werden."""
    keys = {"breite_radio", "anteil_slider", "seed_input"}
    if breite == 1:
        keys |= {"flaeche_radio", "folge_radio"}
    else:
        keys.add("ordnung_radio")
        if ordnung == "rechts":
            keys.add("folge_radio")
    return keys


def init_session_state_defaults():
    """Standardwerte nur für Regler, die in jedem Lauf gezeichnet werden."""
    for state_key, spec in SETTING_SPECS.items():
        if state_key not in KEPT and state_key not in st.session_state:
            st.session_state[state_key] = spec.default


def seed_widget(state_key):
    """Vor dem Zeichnen eines ausblendbaren Reglers: fehlt sein Zustand, kommt der zuletzt gewählte (oder der Standard-) Wert."""
    if state_key not in st.session_state:
        st.session_state[state_key] = st.session_state.get(KEPT[state_key], SETTING_SPECS[state_key].default)


def stash(state_key):
    """Nach dem Zeichnen: den Wert für spätere Läufe ohne den Regler merken."""
    st.session_state[KEPT[state_key]] = st.session_state[state_key]


def bounds(state_key):
    spec = SETTING_SPECS[state_key]
    return spec.lo, spec.hi


def _begrenzen(spec, value):
    if spec.choices is not None:
        return value if value in spec.choices else None
    if spec.lo is not None:
        value = max(spec.lo, value)
    if spec.hi is not None:
        value = min(spec.hi, value)
    return value


def load_permalink_settings():
    """Einmal je Sitzung: Werte aus der Adresszeile übernehmen; Zahlen auf die Reglergrenzen begrenzt, unbekannte Auswahlen verworfen."""
    if "permalink_loaded" in st.session_state:
        return
    qp = st.query_params
    for state_key, spec in SETTING_SPECS.items():
        if spec.url_param in qp:
            try:
                value = spec.caster(qp[spec.url_param])
            except (ValueError, TypeError):
                continue
            value = _begrenzen(spec, value)
            if value is not None:
                st.session_state[KEPT.get(state_key, state_key)] = value
    st.session_state["permalink_loaded"] = True


def sync_query_params(values):
    """`values`: {state_key: aktueller Wert}; die Adresszeile spiegelt die Konfiguration."""
    try:
        for state_key, value in values.items():
            st.query_params[SETTING_SPECS[state_key].url_param] = str(value)
    except Exception:
        pass


def preset_wert(name, state_key):
    preset_key_of = {v: k for k, v in PRESET_KEYS.items()}
    return C.PRESETS[name].get(preset_key_of[state_key], SETTING_SPECS[state_key].default)


def apply_preset(name):
    """Setzt JEDEN Regler: ein Preset ohne Eintrag für einen Regler meint dessen Standardwert."""
    for state_key in SETTING_SPECS:
        value = preset_wert(name, state_key)
        if state_key in KEPT:
            st.session_state[KEPT[state_key]] = value
            st.session_state.pop(state_key, None)
        else:
            st.session_state[state_key] = value


def aktives_preset():
    """Name des Presets, dessen Werte genau den sichtbaren Reglern entsprechen, sonst None (zustandslos)."""
    keys = sichtbar(wert("breite_radio"), wert("ordnung_radio"))
    for name in C.PRESETS:
        if all(wert(k) == preset_wert(name, k) for k in keys) and preset_wert(name, "breite_radio") == wert("breite_radio"):
            return name
    return None


def sidebar_presets():
    """Schnellstart oben in der Seitenleiste; das aktive Preset ist hervorgehoben (`type="primary"`)."""
    st.header("🎯 Schnellstart")
    st.caption("Ein Beispielszenario laden:")
    aktiv = aktives_preset()
    for name in C.PRESETS:
        st.button(
            name, width="stretch", on_click=apply_preset, args=(name,), help=C.PRESET_HELP.get(name, ""), key=f"preset_{name}",
            type="primary" if aktiv == name else "secondary",
        )


def randomize_seed():
    st.session_state["seed_input"] = random.randint(0, C.SEED_MAX)
