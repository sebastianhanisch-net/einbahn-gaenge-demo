"""Jede Zahl der README (und der festen Texte der App), aus data/kurven.json und aus den Karten nachgerechnet; die Stichproben in
test_daten_und_pdf.py rechnen die Datei neu, test_oracle_einbahn_gaenge.py mit einem zweiten Rechenweg. Bedingungen wie in der README: 800 Takte,
gezählt ab Takt 200, Zufalls-Seeds 31100 bis 31119, Umlauf, falls nichts anderes dasteht."""

import networkx as nx
import pytest

import ein_constants as C
import ein_daten as D
import ein_muster as M

FREI, EIN = "standard|frei", "standard|einbahn|umlauf"


def _z(key, n):
    return next(z for z in D.kurve(key) if z["n"] == n)


def _prozent(a, b, n):
    return 100 * (_z(a, n)["durchsatz"] / _z(b, n)["durchsatz"] - 1)


def _punkt(key, flaeche):
    return D.wechselpunkt(D.kurve(key), D.kurve(flaeche + "|frei"))


def test_flaechen():
    assert [(M.karte(f).b, M.karte(f).h, M.karte(f).m) for f in C.FLAECHEN] == [(26, 16, 216), (25, 13, 136), (32, 22, 504)]
    assert (C.SCHRITTE, C.WARM, C.SEED_AB, C.SEEDS) == (800, 200, 31100, 20)


def test_einspurig_wenig_und_viel_verkehr():
    assert round(_prozent(EIN, FREI, 4)) == -32 and round(_prozent("lang|einbahn|umlauf", "lang|frei", 4)) == -44
    assert round(_prozent(EIN, FREI, 80)) == 56 and round(_prozent("lang|einbahn|umlauf", "lang|frei", 52)) == 63
    assert round(100 * 80 / 216) == 37


@pytest.mark.parametrize("flaeche,erwartet,prozent", [("standard", 35, 16), ("lang", 26, 19)])
def test_genau_ein_wechselpunkt_je_einspuriger_flaeche(flaeche, erwartet, prozent):
    reihe, ref = D.kurve(flaeche + "|einbahn|umlauf"), D.kurve(flaeche + "|frei")
    assert len(D.vorzeichenwechsel(reihe, ref)) == 1
    p = D.wechselpunkt(reihe, ref)
    assert round(p) == erwartet and round(100 * p / C.FELDER[flaeche]) == prozent
    assert 10 <= 100 * p / C.FELDER[flaeche] <= 25                       # vorab festgelegte Grenzen


def test_zweispurig_einbahn():
    reihe, ref = D.kurve("zwei|einbahn"), D.kurve("zwei|frei")
    abstand = dict(D.abstand_prozent(reihe, ref))
    assert all(abstand[n] < 0 for n in (8, 16, 32, 48, 64, 96, 128, 160))
    hinten = [-abstand[n] for n in (8, 16, 32, 48, 64, 96, 128, 160)]
    assert (round(min(hinten)), round(max(hinten))) == (9, 29)
    assert round(abstand[192]) == 1 and D.belastbarer_wechselpunkt(reihe, ref) is None
    ohne_halt = [1 - D.durchsatz([w for w in D.zelle("zwei|einbahn", n) if w[3] < 0]) / D.durchsatz(D.zelle("zwei|frei", n))
                 for n in (8, 16, 32, 48, 64, 96, 128, 160)]
    assert (round(100 * min(ohne_halt)), round(100 * max(ohne_halt))) == (5, 29)
    assert sum(a[0] > b[0] for a, b in zip(D.zelle("zwei|einbahn", 192), D.zelle("zwei|frei", 192))) == 16
    assert round(100 * 192 / 504) == 38


def test_zweispurig_rechtsverkehr():
    abstand = dict(D.abstand_prozent(D.kurve("zwei|rechts|umlauf"), D.kurve("zwei|frei")))
    assert [n for n, p in abstand.items() if p > 0] == [128]
    assert round(abstand[128], 1) == 1.6 and round(abstand[192]) == -34


def test_blockregelung():
    zone = {z["n"]: z["stillstand"] for z in D.kurve("standard|einbahn|zone")}
    assert all(zone[n] == 0 for n in (4, 8, 12, 16, 20, 24, 28, 32, 36, 40, 44))
    assert (zone[48], zone[56], zone[64], zone[72], zone[80]) == (1, 3, 8, 18, 20)
    lang = {z["n"]: z["stillstand"] for z in D.kurve("lang|einbahn|zone")}
    assert (lang[44], lang[48], lang[52]) == (1, 2, 8)
    rechts = {z["n"]: z["stillstand"] for z in D.kurve("zwei|rechts|zone")}
    assert (rechts[16], rechts[32]) == (2, 17) and all(rechts[n] == 20 for n in (48, 64, 96, 128, 160, 192))


def test_mit_umlauf_faehrt_sich_beim_warten_kein_lauf_fest():
    for key, v in D.VARIANTEN.items():
        if v.verfahren == "warten" and v.folge == "umlauf":
            assert sum(z["stillstand"] for z in D.kurve(key)) == 0, key


def test_einbahnmuster():
    standard = {f: _punkt(f + "|einbahn|umlauf", f) for f in C.FLAECHEN_EINSPURIG}
    ringe = {f: _punkt(f + "|ringe", f) for f in C.FLAECHEN_EINSPURIG}
    assert (round(ringe["standard"]), round(standard["standard"]), round(ringe["lang"]), round(standard["lang"])) == (40, 35, 22, 26)
    assert max(abs(ringe[f] - standard[f]) for f in C.FLAECHEN_EINSPURIG) == pytest.approx(5.3, abs=0.1)
    assert all(_punkt(f + "|zeilen", f) is None for f in C.FLAECHEN_EINSPURIG)


@pytest.mark.parametrize("flaeche,muster,ordnung,erwartet", [
    ("standard", "standard", "frei", 14.8), ("standard", "standard", "einbahn", 22.9), ("standard", "ringe", "einbahn", 24.0),
    ("standard", "zeilen", "einbahn", 18.0), ("lang", "standard", "frei", 14.1), ("lang", "standard", "einbahn", 27.0), ("lang", "ringe", "einbahn", 24.8),
    ("lang", "zeilen", "einbahn", 19.7), ("zwei", "standard", "frei", 18.7), ("zwei", "standard", "einbahn", 26.9), ("zwei", "standard", "rechts", 23.0)])
def test_mittlere_wege(flaeche, muster, ordnung, erwartet):
    assert round(D.mittlerer_weg(flaeche, ordnung, muster), 1) == erwartet


def _fahrten_ohne_kreis(karte):
    """Fahrten u -> v, die auf keinem gerichteten Kreis mit mindestens drei Feldern liegen."""
    g = nx.DiGraph([(a, c) for a in range(karte.m) for c in karte.nach[a]])
    ohne = 0
    for u, v in g.edges:
        h = g
        if g.has_edge(v, u):
            h = g.copy()
            h.remove_edge(v, u)
        ohne += not nx.has_path(h, v, u)
    return ohne


def test_voraussetzung_der_pibt_zusage_nur_auf_den_karten_mit_stehenden_laeufen_verletzt():
    assert [_fahrten_ohne_kreis(M.karte(f, o, m)) for f, o, m in (("standard", "einbahn", "zeilen"), ("lang", "einbahn", "zeilen"),
                                                                  ("zwei", "einbahn", "standard"))] == [12, 16, 12]
    for f, o in (("standard", "frei"), ("lang", "frei"), ("zwei", "frei"), ("standard", "einbahn"), ("lang", "einbahn"), ("zwei", "rechts")):
        assert _fahrten_ohne_kreis(M.karte(f, o)) == 0, (f, o)
    for key in D.VARIANTEN:
        halte = sum(z["halt"] for z in D.kurve(key))
        if D.VARIANTEN[key].verfahren == "pibt":
            assert (halte > 0) == (key.endswith("|zeilen") or key == "zwei|einbahn"), key


def test_stehende_laeufe():
    zwei = {z["n"]: z["halt"] for z in D.kurve("zwei|einbahn")}
    assert {n: k for n, k in zwei.items() if k} == {96: 2, 160: 1}
    zeilen = {z["n"]: z["halt"] for z in D.kurve("standard|zeilen")}
    assert (zeilen[48], zeilen[80]) == (18, 20)
    assert all(z["halt"] == 20 for z in D.kurve("lang|zeilen") if z["n"] >= 32)


def test_preset_texte():
    assert D.fahrzeuge("standard", 37) == 80 and "80 Fahrzeuge auf 216 Feldern" in C.PRESET_HELP["Viel Verkehr (Voreinstellung)"]
    assert D.fahrzeuge("standard", 2) == 4 and "4 Fahrzeuge" in C.PRESET_HELP["Wenig Verkehr"]
    assert D.fahrzeuge("lang", 30) == 41 and "41 Fahrzeuge" in C.PRESET_HELP["Längere Gänge"]
    assert D.fahrzeuge("zwei", 19) == 96 and "96 Fahrzeuge" in C.PRESET_HELP["Zwei Spuren, Einbahn"]
    assert D.fahrzeuge("zwei", 10) == 50 and "50 Fahrzeuge" in C.PRESET_HELP["Zwei Spuren, Rechtsverkehr"]
