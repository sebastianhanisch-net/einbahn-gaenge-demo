"""Ausblendbare Regler (KEPT): Permalink und Preset legen ihren Wert nur in KEPT ab, nie im Zustand des Reglers. Sonst zeigte der Regler später den
Mindestwert, während die App mit dem gesetzten Wert rechnet (nur im echten Browser sichtbar; der Zustand ist hier die prüfbare Invariante)."""

import pytest
from streamlit.testing.v1 import AppTest

import ein_constants as C
import ein_presets as P


def _load():
    import streamlit as st

    import ein_presets as P
    P.load_permalink_settings()
    st.session_state["stale"] = sorted(k for k in P.KEPT if k in st.session_state)
    st.session_state["kept"] = sorted(v for v in P.KEPT.values() if v in st.session_state)


def _preset(name):
    import streamlit as st

    import ein_presets as P
    P.apply_preset(name)
    st.session_state["stale"] = sorted(k for k in P.KEPT if k in st.session_state)
    st.session_state["kept"] = sorted(v for v in P.KEPT.values() if v in st.session_state)
    for key in P.KEPT:
        P.seed_widget(key)
    st.session_state["seeded"] = [st.session_state[k] == st.session_state[v] for k, v in P.KEPT.items()]


def test_permalink_schreibt_fuer_ausblendbare_regler_nur_kept():
    at = AppTest.from_function(_load)
    for state_key in P.KEPT:
        at.query_params[P.SETTING_SPECS[state_key].url_param] = str(P.SETTING_SPECS[state_key].default)
    at.run()
    assert not at.exception
    assert at.session_state["stale"] == [] and at.session_state["kept"] == sorted(P.KEPT.values())


@pytest.mark.parametrize("name", list(C.PRESETS))
def test_preset_schreibt_fuer_ausblendbare_regler_nur_kept_und_seed_widget_stellt_wieder_her(name):
    at = AppTest.from_function(_preset, args=(name,))
    at.run()
    assert not at.exception
    assert at.session_state["stale"] == [] and at.session_state["kept"] == sorted(P.KEPT.values())
    assert all(at.session_state["seeded"])
