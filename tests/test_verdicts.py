"""Verdikte an von Hand gesetzten Werten (DEMO-PLAYBOOK §12): jede Zahl im Text und jede Schwelle der Art steht hier."""

import ein_evaluation as ev
import ein_live as L


def _k(durchsatz, gesamt=100, stillstand=None, fest=0, halt=None):
    return L.Kennzahlen(durchsatz, gesamt, stillstand, (), fest, halt)


def _z(durchsatz, n=32, stillstand=0, halt=0, laeufe=20):
    return {"n": n, "durchsatz": durchsatz, "stillstand": stillstand, "halt": halt, "laeufe": laeufe}


def test_zahlen_und_belegung():
    assert ev.zahl(3.0) == "3" and ev.zahl(3.25, 2) == "3,25" and ev.takt_text(None) == "keiner" and ev.takt_text(7) == "Takt 7"
    assert ev.belegung("standard", 54) == 25.0
    assert ev.mehr_weniger(1.5, 1.0) == "50 Prozent mehr" and ev.mehr_weniger(0.75, 1.0) == "25 Prozent weniger"
    assert ev.mehr_weniger(1.004, 1.0) == "gleich viel"


def test_lauf_ja_nein_und_uneinig():
    art, text = ev.verdikt_lauf("einbahn", 40, _k(1.0), _k(1.5), _z(1.0), _z(1.4))
    assert art == "success" and "Ja, hier lohnt sich die Einbahn" in text and "50 Prozent mehr" in text and "1,400 (Einbahn) gegen 1,000" in text
    art, text = ev.verdikt_lauf("rechts", 40, _k(2.0), _k(1.0), _z(2.0), _z(1.5))
    assert art == "info" and "Nein, hier lohnt sich der Rechtsverkehr nicht" in text and "50 Prozent weniger" in text
    art, text = ev.verdikt_lauf("einbahn", 40, _k(1.0), _k(1.1), _z(1.2), _z(1.0))
    assert art == "info" and "Knapp" in text


def test_lauf_nennt_stehende_laeufe_auch_wenn_dieser_faehrt():
    art, text = ev.verdikt_lauf("einbahn", 40, _k(1.0), _k(1.5), _z(1.0), _z(1.4, halt=2))
    assert "Von den 20 vorgerechneten Läufen fahren sich dabei 2 fest" in text


def test_lauf_mit_bewiesenem_stillstand():
    art, text = ev.verdikt_lauf("einbahn", 80, _k(1.9, 1200), _k(0.1, 300, stillstand=208, fest=66), _z(1.9, 80), _z(0.1, 80, stillstand=20))
    assert art == "warning" and "ab Takt 208 fest" in text and "66 von 80" in text and "300 Ziele" in text and "20 von 20" in text


def test_lauf_mit_beobachtetem_stehen():
    art, text = ev.verdikt_lauf("einbahn", 96, _k(4.0, 3000), _k(0.5, 400, halt=529), _z(4.0, 96), _z(3.1, 96, halt=2))
    assert art == "warning" and "ab Takt 529 fährt kein Fahrzeug mehr" in text and "bis Takt 800" in text and "2 von 20" in text


def _reihen(a, b, ns=(10, 20, 30)):
    return [_z(x, n) for n, x in zip(ns, a)], [_z(y, n) for n, y in zip(ns, b)]


def test_wechsel_interpoliert_und_nennt_die_eigene_lage():
    reihe, ref = _reihen((0.5, 0.9, 1.5), (1.0, 1.0, 1.0))           # Differenz -0,5, -0,1, +0,5: Wechsel bei 20 + 10 * 0,1 / 0,6 = 21,7
    art, text = ev.verdikt_wechsel("standard", "einbahn", 30, reihe, ref)
    assert art == "info" and "**22 Fahrzeugen** (10 Prozent belegt)" in text and "darüber." in text
    assert "darunter." in ev.verdikt_wechsel("standard", "einbahn", 10, reihe, ref)[1]


def test_wechsel_nie_vorn_knapp_und_mehrmals():
    reihe, ref = _reihen((0.5, 0.6, 0.7), (1.0, 1.0, 1.0))
    assert "bis 30, also 14 Prozent belegt" in ev.verdikt_wechsel("standard", "einbahn", 30, reihe, ref)[1]
    reihe, ref = _reihen((0.5, 0.9, 1.01), (1.0, 1.0, 1.0))
    text = ev.verdikt_wechsel("standard", "einbahn", 30, reihe, ref)[1]
    assert "Nur bei 30 Fahrzeugen" in text and "um rund 1 Prozent" in text and "kein belastbarer Wechselpunkt" in text
    reihe, ref = _reihen((0.5, 1.5, 0.5), (1.0, 1.0, 1.0))
    assert "mehrmals" in ev.verdikt_wechsel("standard", "rechts", 30, reihe, ref)[1]


def test_breite_alle_zurueck_und_mit_ausnahme():
    zeilen = {"standard": [(4, -30.0), (80, 56.0)], "lang": [(4, -44.0), (52, 63.0)], "zwei": [(8, -28.0), (192, -5.0)]}
    art, text = ev.verdikt_breite(zeilen, [])
    assert art == "success" and "56 Prozent mehr" in text and "63 Prozent mehr" in text
    assert "(4 Fahrzeuge: 30 Prozent weniger)" in text and "bei allen 2 gerechneten" in text
    zeilen["zwei"] = [(8, -28.0), (192, 1.0)]
    art, text = ev.verdikt_breite(zeilen, [(96, 2, 20)])
    assert art == "info" and "bei 1 von 2" in text and "nur bei 192 Fahrzeugen, um rund 1 Prozent" in text and "96 Fahrzeuge: 2 von 20" in text


def test_folge_drei_arten():
    zeilen = [_z(1, 48, 1), _z(1, 72, 18), _z(1, 80, 20)]
    art, text = ev.verdikt_folge("standard", "einbahn", 80, zeilen[2], zeilen, _z(3, 80))
    assert art == "warning" and "in 20 von 20" in text and "mit Umlauf in 0" in text and "bei 72 Fahrzeugen (33 Prozent belegt)" in text
    assert ev.verdikt_folge("standard", "einbahn", 48, zeilen[0], zeilen, _z(2, 48))[0] == "info"
    art, text = ev.verdikt_folge("standard", "einbahn", 8, _z(0.3, 8), [_z(0.3, 8)], _z(0.3, 8))
    assert art == "success" and "Bei keiner" in text


def test_muster_gleich_und_ungleich():
    gleich = {"standard": {"standard": 30, "ringe": 33, "zeilen": 31}}
    art, text = ev.verdikt_muster(gleich, {"standard": (80, 0, 20)})
    assert art == "success" and "um höchstens rund 3 Fahrzeuge" in text and "Nur Zeilen" in text and "Stehen" not in text
    nie = {"standard": {"standard": 35, "ringe": 40, "zeilen": None}, "lang": {"standard": 26, "ringe": 22, "zeilen": None}}
    art, text = ev.verdikt_muster(nie, {"standard": (80, 17, 20), "lang": (52, 19, 20)})
    assert art == "warning" and "um höchstens rund 5 Fahrzeuge" in text and "Standardfläche, lange Gänge" in text
    assert "bei 80 Fahrzeugen: 17 von 20" in text and "nicht egal" in text
    weit = {"standard": {"standard": 30, "ringe": 38, "zeilen": 31}}
    assert ev.verdikt_muster(weit, {})[0] == "warning"               # genau 8 zählt als verschoben
