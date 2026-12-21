"""Szenen und Seite der Draufsicht; die Zeichenlogik der Seite läuft in Node durch (tests/draufsicht_pruefen.js)."""

import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

import ein_live as L
import ein_muster as M
from agv_szene import seite

PRUEFER = Path(__file__).with_name("draufsicht_pruefen.js")


def _felder(flaeche, ordnung, folge, n, seed=1, ansicht="layout"):
    if ansicht == "layout":
        paare = (("frei", "umlauf"), (ordnung, folge))
    else:
        paare = ((ordnung, "umlauf"), (ordnung, "zone"))
    laeufe = [(o, f, L.simuliere(flaeche, o, f, n, seed)) for o, f in paare]
    kennz = [L.kennzahlen(e) for _, _, e in laeufe]
    von, bis = L.ausschnitt(L.steht_ab(kennz[1]))
    felder = []
    for (o, f, e), k in zip(laeufe, kennz):
        v = M.verfahren(flaeche, o)
        felder.append((L.titel(o, v, f), L.szene_aus(e, M.karte(flaeche, o), von, bis, L.untertitel(o, v, k))))
    return felder, kennz, von, bis


def test_beide_szenen_haben_gleichen_start_und_gleiche_laenge():
    felder, _, von, bis = _felder("standard", "einbahn", "umlauf", 16)
    (t1, a), (t2, b) = felder
    assert t1 == "Freie Gänge, abgestimmt" and t2 == "Einbahn, Warten, Umlauf"
    assert a["pos"][0] == b["pos"][0] and a["ziel"][0] == b["ziel"][0] and a["n"] == b["n"] == 16
    assert len(a["pos"]) == len(b["pos"]) == bis - von + 1 == 151
    assert a["karte"]["einbahn"] == [] and len(b["karte"]["einbahn"]) == len(M.karte("standard", "einbahn").einbahnkanten()) > 0
    assert "vorrang" not in a and "marken" not in a                       # PIBT-Vorrang ist Thema eines anderen Stücks


def test_blockierter_kreis_ist_ab_dem_stillstandstakt_markiert():
    felder, kennz, von, bis = _felder("standard", "einbahn", "zone", 80, ansicht="folge")
    (t_umlauf, a), (t_zone, b) = felder
    assert t_umlauf == "Einbahn, Warten, Umlauf" and t_zone == "Einbahn, Warten, Blockregelung"
    t = kennz[1].stillstand
    assert t is not None and kennz[0].stillstand is None and "marken" not in a
    marken = b["marken"]
    assert marken[t - von - 1] == [] and marken[t - von] and any(art == "kreis" for _, art in marken[t - von])
    assert bis == max(150, t + 60)


def test_zwei_spuren_haben_je_nach_ordnung_pfeile():
    einbahn = _felder("zwei", "einbahn", "umlauf", 32)[0]
    rechts = _felder("zwei", "rechts", "umlauf", 32)[0]
    assert einbahn[1][1]["karte"]["einbahn"] and rechts[1][1]["karte"]["einbahn"]
    assert [t for t, _ in rechts] == ["Freie Gänge, abgestimmt", "Rechtsverkehr, Warten, Umlauf"]


@pytest.mark.parametrize("dunkel", [False, True])
def test_seite_ist_vollstaendig(dunkel):
    felder = _felder("standard", "einbahn", "umlauf", 16)[0]
    html = seite(felder, dunkel)
    assert "__DATEN__" not in html
    daten = json.loads(re.search(r'<script id="daten" type="application/json">(.*?)</script>', html, re.S).group(1))
    assert daten["dunkel"] is dunkel and [f["titel"] for f in daten["felder"]] == [t for t, _ in felder]


@pytest.mark.skipif(shutil.which("node") is None, reason="Node ist nicht installiert")
@pytest.mark.parametrize("flaeche,ordnung,folge,n,ansicht", [
    ("standard", "einbahn", "umlauf", 80, "layout"), ("standard", "einbahn", "zone", 80, "folge"), ("lang", "einbahn", "umlauf", 41, "layout"),
    ("zwei", "einbahn", "umlauf", 96, "layout"), ("zwei", "rechts", "zone", 50, "layout")])
def test_seite_laeuft_in_node(tmp_path, flaeche, ordnung, folge, n, ansicht):
    pfad = tmp_path / "seite.html"
    pfad.write_text(seite(_felder(flaeche, ordnung, folge, n, ansicht=ansicht)[0]), encoding="utf-8")
    aus = subprocess.run(["node", str(PRUEFER), str(pfad)], capture_output=True, text=True, encoding="utf-8", timeout=120)
    assert aus.returncode == 0 and re.search(r"GESAMT: \d+ Prüfungen, 0 Fehler", aus.stdout), aus.stdout[-2000:] + aus.stderr[-2000:]
