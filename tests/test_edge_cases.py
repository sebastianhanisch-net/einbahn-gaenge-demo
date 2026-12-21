"""Randfälle: Grenzen der Regler, kleinste Fahrzeugzahl, Ausschnitt, Halt und Wechselpunkt an den Schwellen."""

import pytest

import ein_constants as C
import ein_daten as D
import ein_live as L
import ein_muster as M


def test_fahrzeuge_aus_der_belegung_mit_untergrenze_und_runden():
    assert D.fahrzeuge("standard", 37) == 80 and D.fahrzeuge("standard", 38) == 82 and D.fahrzeuge("zwei", 38) == 192
    assert D.fahrzeuge("standard", 2) == 4 and D.fahrzeuge("lang", 2) == 3 and D.fahrzeuge("lang", 1) == 2
    assert D.fahrzeuge("standard", 25) == 54                          # 54,0 genau


def test_zwei_fahrzeuge_laufen_auf_jeder_flaeche():
    for flaeche, ordnung in (("standard", "einbahn"), ("zwei", "frei"), ("zwei", "rechts")):
        k = L.kennzahlen(L.simuliere(flaeche, ordnung, "umlauf", 2, 1))
        assert k.durchsatz > 0 and k.halt is None


def test_halt_braucht_die_mindestdauer_bis_zum_ende():
    start, ende = [[0]], [[1]]
    assert D.halt(start + ende * (C.HALT_MINDEST + 1)) == 1          # steht seit Takt 1, genau HALT_MINDEST Takte bis zum Ende
    assert D.halt(start + ende * C.HALT_MINDEST) is None             # einen Takt zu kurz
    assert D.halt([[0]] * (C.HALT_MINDEST + 1)) == 0
    assert D.halt([[t % 2] for t in range(300)]) is None


def test_ausschnitt():
    assert L.ausschnitt() == (0, C.SZENE_LAENGE)
    assert L.ausschnitt(20) == (0, 150) and L.ausschnitt(208) == (0, 268)
    assert L.ausschnitt(500) == (260, 560) and L.ausschnitt(795) == (500, 800)


def test_wechselpunkt_grenzen():
    def reihe(*werte):
        return [{"n": 10 * (i + 1), "durchsatz": w} for i, w in enumerate(werte)]

    assert D.wechselpunkt(reihe(2, 3), reihe(1, 1)) == 10.0          # führt von Anfang an
    assert D.wechselpunkt(reihe(1, 2), reihe(1, 1)) == 10.0          # Gleichstand zählt als noch nicht vorn: Wechsel genau am ersten Punkt
    assert D.wechselpunkt(reihe(0, 1), reihe(1, 1)) is None          # am Ende genau gleich: nie vorn
    assert D.vorzeichenwechsel(reihe(0, 2, 0), reihe(1, 1, 1)) == [(10, 20, 1), (20, 30, -1)]
    assert D.belastbarer_wechselpunkt(reihe(0, 2, 0), reihe(1, 1, 1)) is None
    assert D.belastbarer_wechselpunkt(reihe(0, 1.01), reihe(1, 1)) is None
    assert D.belastbarer_wechselpunkt(reihe(0, 1.02), reihe(1, 1)) == pytest.approx(10 + 10 * 1 / 1.02)


def test_muster_gibt_es_nur_einspurig_als_einbahn():
    with pytest.raises(ValueError):
        M.karte("zwei", "einbahn", "ringe")
    with pytest.raises(ValueError):
        M.karte("standard", "frei", "zeilen")
    with pytest.raises(ValueError):
        M.karte("nix", "frei")


def test_verfahren_je_karte():
    assert M.verfahren("standard", "frei") == "pibt" and M.verfahren("standard", "einbahn") == "warten"
    assert M.verfahren("standard", "einbahn", "ringe") == "warten" and M.verfahren("standard", "einbahn", "zeilen") == "pibt"
    assert M.verfahren("zwei", "einbahn") == "pibt" and M.verfahren("zwei", "rechts") == "warten"


def test_blockregelung_aendert_das_abgestimmte_fahren_nicht():
    a, b = L.simuliere("zwei", "einbahn", "zone", 40, 3), L.simuliere("zwei", "einbahn", "umlauf", 40, 3)
    assert a.spur["pos"] == b.spur["pos"]
