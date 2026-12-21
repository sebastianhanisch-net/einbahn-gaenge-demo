"""Vorrechnung der Kurven in data/kurven.json (zu teuer für einen Klick in der App).

    python tools/vorrechnen.py            alles neu rechnen und schreiben (höchstens 4 Prozesse)
    python tools/vorrechnen.py --check    alles neu rechnen und mit der Datei vergleichen (nichts schreiben)

Je Lauf stehen vier ganze Zahlen in der Datei: erreichte Ziele in Takt 200 bis 799, erreichte Ziele in allen 800 Takten, der erste Takt mit
nachgewiesen festsitzenden Fahrzeugen (-1 = keiner; nur beim Warten geprüft) und der Takt, ab dem bis zum Ende kein Fahrzeug mehr fährt
(-1 = keiner; nur beobachtet, mindestens 100 Takte lang). Gleiche Zahlen auf jeder Plattform (nur Ganzzahlen, SplitMix64)."""

import json
import sys
from multiprocessing import Pool
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import ein_constants as C  # noqa: E402
import ein_daten as D  # noqa: E402
import ein_muster as M  # noqa: E402
from agv_verfahren import lauf  # noqa: E402

DATEI = D.DATEI
PROZESSE = 4


def rechne(auftrag):
    """Ein Lauf: (Variante, n, seed) -> [erreicht nach der Einschwingzeit, erreicht gesamt, Stillstandstakt oder -1, Halt oder -1]."""
    schluessel, n, seed = auftrag
    v = D.VARIANTEN[schluessel]
    e = lauf(M.karte(v.flaeche, v.ordnung, v.muster), v.verfahren, n, seed, C.SCHRITTE, C.WARM, folge=v.folge, spur=True)
    h = D.halt(e.spur["pos"])
    return [e.erreicht, e.erreicht_gesamt, -1 if e.stillstand is None else e.stillstand, -1 if h is None else h]


def auftraege():
    return [(s, n, C.SEED_AB + k) for s, v in D.VARIANTEN.items() for n in C.N_RASTER[v.flaeche] for k in range(C.SEEDS)]


def bauen(ergebnisse):
    daten = {"format": 2, "schritte": C.SCHRITTE, "warm": C.WARM, "seed_ab": C.SEED_AB, "laeufe": C.SEEDS, "zellen": {}}
    for (schluessel, n, _), werte in zip(auftraege(), ergebnisse):
        daten["zellen"].setdefault(schluessel, {}).setdefault(str(n), []).append(werte)
    return daten


def text(daten):
    return json.dumps(daten, separators=(",", ":"), sort_keys=True) + "\n"


def main():
    liste = auftraege()
    with Pool(PROZESSE) as p:
        ergebnisse = p.map(rechne, liste, chunksize=2)
    neu = text(bauen(ergebnisse))
    if "--check" in sys.argv:
        gleich = DATEI.is_file() and DATEI.read_text(encoding="utf-8") == neu
        print("GESAMT: %d Läufe geprüft, %d Fehler" % (len(liste), 0 if gleich else 1))
        sys.exit(0 if gleich else 1)
    DATEI.parent.mkdir(exist_ok=True)
    DATEI.write_text(neu, encoding="utf-8", newline="\n")
    print("GESAMT: %d Läufe geschrieben nach %s" % (len(liste), DATEI))


if __name__ == "__main__":
    main()
