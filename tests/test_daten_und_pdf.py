"""Die vorgerechnete Datei (Format, Stichproben neu gerechnet) und der PDF-Bericht."""

import pytest

import ein_constants as C
import ein_daten as D
import ein_live as L
import ein_muster as M
import ein_pdf_export as PDF
from agv_verfahren import lauf


def test_format_und_umfang():
    d = D.lade()
    assert (d["format"], d["schritte"], d["warm"], d["seed_ab"], d["laeufe"]) == (2, C.SCHRITTE, C.WARM, C.SEED_AB, C.SEEDS)
    assert set(d["zellen"]) == set(D.VARIANTEN)
    for key, je_n in d["zellen"].items():
        assert [int(n) for n in sorted(je_n, key=int)] == list(C.N_RASTER[D.VARIANTEN[key].flaeche]), key
        assert all(len(w) == C.SEEDS and all(len(x) == 4 for x in w) for w in je_n.values()), key


@pytest.mark.parametrize("key,n,k", [
    ("standard|frei", 32, 3), ("standard|einbahn|umlauf", 80, 0), ("standard|einbahn|zone", 72, 7), ("standard|ringe", 40, 19), ("standard|zeilen", 48, 0),
    ("standard|einbahn|pibt", 16, 5), ("lang|frei", 24, 1), ("lang|einbahn|zone", 52, 4), ("lang|zeilen", 24, 2), ("zwei|frei", 64, 11),
    ("zwei|einbahn", 96, 13), ("zwei|rechts|umlauf", 128, 6), ("zwei|rechts|zone", 32, 9)])
def test_stichprobe_neu_gerechnet(key, n, k):
    v = D.VARIANTEN[key]
    e = lauf(M.karte(v.flaeche, v.ordnung, v.muster), v.verfahren, n, C.SEED_AB + k, C.SCHRITTE, C.WARM, folge=v.folge, spur=True)
    h = D.halt(e.spur["pos"])
    assert D.zelle(key, n)[k] == [e.erreicht, e.erreicht_gesamt, -1 if e.stillstand is None else e.stillstand, -1 if h is None else h]


def test_pdf_zeigt_die_kennzahlen_und_ist_ein_pdf():
    frei, rechts = L.Kennzahlen(1.5, 1000, None, geprueft=False), L.Kennzahlen(2.5, 1600, 40, (1, 2, 3), 5)
    zeilen = PDF.zeilen(12, frei, rechts)
    assert ("Ziele je Takt (Takte 200 bis 799)", "1,500", "2,500") in zeilen
    assert ("erster nachgewiesener Stillstand", "nicht geprüft", "Takt 40") in zeilen
    assert ("am Ende festsitzende Fahrzeuge", "nicht geprüft", "5 von 12") in zeilen
    assert ("alle stehen ab Takt (beobachtet)", "keiner", "keiner") in zeilen
    roh = PDF.build_pdf("standard", "Einbahn", 12, 1, frei, rechts, "**Ja** – „gut“")
    assert roh[:5] == b"%PDF-" and len(roh) > 800


def test_pdf_beim_abgestimmten_fahren_meldet_nicht_gepruefte_werte_und_das_beobachtete_stehen():
    """Zweispurige Einbahn (PIBT), 96 Fahrzeuge, Seed 31113: ab Takt 530 fährt keines mehr; ein Nachweis wird dort nicht geführt."""
    frei = L.kennzahlen(L.simuliere("zwei", "frei", "umlauf", 96, 31113))
    rechts = L.kennzahlen(L.simuliere("zwei", "einbahn", "umlauf", 96, 31113))
    assert not frei.geprueft and not rechts.geprueft and rechts.halt == 530
    zeilen = PDF.zeilen(96, frei, rechts)
    assert ("erster nachgewiesener Stillstand", "nicht geprüft", "nicht geprüft") in zeilen
    assert ("am Ende festsitzende Fahrzeuge", "nicht geprüft", "nicht geprüft") in zeilen
    assert ("alle stehen ab Takt (beobachtet)", "keiner", "Takt 530") in zeilen
    assert L.kennzahlen(L.simuliere("standard", "einbahn", "umlauf", 8, 1)).geprueft


def test_latin1_ersetzt_typografie():
    assert PDF.latin1("**a** – „b“ … ≥") == 'a - "b" ... >='
