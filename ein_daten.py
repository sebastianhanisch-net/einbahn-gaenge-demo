"""Die vorgerechneten Läufe (data/kurven.json, tools/vorrechnen.py) und ihre Zusammenfassungen. Reine Funktionen über ganzen Zahlen."""

import json
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import ein_constants as C
import ein_muster as M

DATEI = Path(__file__).resolve().parent / "data" / "kurven.json"
TAKTE_GEZAEHLT = C.SCHRITTE - C.WARM


@dataclass(frozen=True)
class Variante:
    flaeche: str
    ordnung: str
    muster: str = "standard"
    folge: str = "umlauf"
    pibt_erzwungen: bool = False           # Gegenprobe: abgestimmtes Fahren auch auf der einspurigen Standard-Einbahn

    @property
    def verfahren(self) -> str:
        return "pibt" if self.pibt_erzwungen else M.verfahren(self.flaeche, self.ordnung, self.muster)


def _varianten():
    aus = {}
    for f in C.FLAECHEN_EINSPURIG:
        aus[f + "|frei"] = Variante(f, "frei")
        aus[f + "|einbahn|umlauf"] = Variante(f, "einbahn")
        aus[f + "|einbahn|zone"] = Variante(f, "einbahn", folge="zone")
        aus[f + "|ringe"] = Variante(f, "einbahn", "ringe")
        aus[f + "|zeilen"] = Variante(f, "einbahn", "zeilen")
        aus[f + "|einbahn|pibt"] = Variante(f, "einbahn", pibt_erzwungen=True)
    aus["zwei|frei"] = Variante("zwei", "frei")
    aus["zwei|einbahn"] = Variante("zwei", "einbahn")
    aus["zwei|rechts|umlauf"] = Variante("zwei", "rechts")
    aus["zwei|rechts|zone"] = Variante("zwei", "rechts", folge="zone")
    return aus


VARIANTEN = _varianten()


def schluessel(flaeche: str, ordnung: str, folge: str = "umlauf") -> str:
    """Schlüssel der rechten Seite (Einbahn oder Rechtsverkehr) zu den Reglern; "frei" für die linke."""
    if ordnung == "frei":
        return flaeche + "|frei"
    if flaeche == "zwei" and ordnung == "einbahn":
        return "zwei|einbahn"
    return "%s|%s|%s" % (flaeche, ordnung, folge)


@lru_cache(maxsize=1)
def lade() -> dict:
    return json.loads(DATEI.read_text(encoding="utf-8"))


def zelle(key: str, n: int) -> list:
    """Je Lauf [erreicht nach Einschwingzeit, erreicht gesamt, bewiesener Stillstandstakt oder -1, Takt ab dem alles steht oder -1],
    in der Reihenfolge der Seeds ab SEED_AB."""
    return lade()["zellen"][key][str(n)]


def halt(positionen: list):
    """Takt, ab dem sich bis zum Ende kein Fahrzeug mehr bewegt (nur beobachtet, kein Beweis), oder None.

    positionen[t] sind die Felder nach t Takten; das Stehen muss mindestens HALT_MINDEST Takte bis zum Ende dauern."""
    ab = len(positionen) - 1
    while ab > 0 and positionen[ab - 1] == positionen[ab]:
        ab -= 1
    return ab if len(positionen) - 1 - ab >= C.HALT_MINDEST else None


def durchsatz(werte: list) -> float:
    """Mittel der erreichten Ziele je Takt über die Läufe."""
    return sum(w[0] for w in werte) / (len(werte) * TAKTE_GEZAEHLT)


def mit_stillstand(werte: list) -> int:
    return sum(w[2] >= 0 for w in werte)


def mit_halt(werte: list) -> int:
    return sum(w[3] >= 0 for w in werte)


def kurve(key: str) -> list:
    """Zeilen über das Raster der Fahrzeugzahlen dieser Fläche."""
    aus = []
    for n in C.N_RASTER[VARIANTEN[key].flaeche]:
        w = zelle(key, n)
        aus.append({"n": n, "durchsatz": durchsatz(w), "stillstand": mit_stillstand(w), "halt": mit_halt(w), "laeufe": len(w)})
    return aus


def naechstes_n(flaeche: str, n: int) -> int:
    """Nächster Rasterpunkt der Vorrechnung (bei gleichem Abstand der kleinere)."""
    return min(C.N_RASTER[flaeche], key=lambda m: (abs(m - n), m))


def fahrzeuge(flaeche: str, anteil: int) -> int:
    """Fahrzeugzahl zur Belegung in Prozent (kaufmännisch gerundet, mindestens 2)."""
    return max(2, (anteil * C.FELDER[flaeche] + 50) // 100)


def vorzeichenwechsel(reihe: list, referenz: list) -> list:
    """Wechsel des Vorzeichens von (reihe - referenz) entlang des Rasters als (n_vorher, n_nachher, +1 oder -1); Nullen zählen zur Seite davor (<= 0 gilt als
    'nicht besser'). +1: die Reihe geht in Führung."""
    wechsel = []
    for (a, b), (c, d) in zip(zip(reihe, referenz), zip(reihe[1:], referenz[1:])):
        vorher, nachher = a["durchsatz"] - b["durchsatz"] > 0, c["durchsatz"] - d["durchsatz"] > 0
        if vorher != nachher:
            wechsel.append((a["n"], c["n"], 1 if nachher else -1))
    return wechsel


def wechselpunkt(reihe: list, referenz: list):
    """Fahrzeugzahl (linear zwischen zwei Rasterpunkten interpoliert), ab der die Reihe über der Referenz liegt.

    None, wenn die Reihe nie führt; das erste Raster-n, wenn sie von Anfang an führt. Bei mehreren Wechseln gilt der erste nach oben."""
    diff = [a["durchsatz"] - b["durchsatz"] for a, b in zip(reihe, referenz)]
    ns = [a["n"] for a in reihe]
    if diff and diff[0] > 0:
        return float(ns[0])
    for k in range(1, len(diff)):
        if diff[k] > 0 >= diff[k - 1]:
            return ns[k - 1] + (-diff[k - 1]) / (diff[k] - diff[k - 1]) * (ns[k] - ns[k - 1])
    return None


def vorsprung(reihe: list, referenz: list) -> float:
    """Größter Vorsprung der Reihe vor der Referenz, als Anteil der Referenz (negativ, wenn sie immer hinten liegt)."""
    return max((a["durchsatz"] - b["durchsatz"]) / b["durchsatz"] for a, b in zip(reihe, referenz))


def belastbarer_wechselpunkt(reihe: list, referenz: list):
    """Wechselpunkt nur, wenn es genau einen Wechsel nach oben gibt und der Vorsprung mindestens BELASTBAR erreicht; sonst None."""
    if len(vorzeichenwechsel(reihe, referenz)) > 1 or vorsprung(reihe, referenz) < C.BELASTBAR:
        return None
    return wechselpunkt(reihe, referenz)


def abstand_prozent(reihe: list, referenz: list) -> list:
    """(Fahrzeugzahl, Abstand der Reihe zur Referenz in % der Referenz) je Rasterpunkt."""
    return [(a["n"], 100.0 * (a["durchsatz"] - b["durchsatz"]) / b["durchsatz"]) for a, b in zip(reihe, referenz)]


@lru_cache(maxsize=None)
def mittlerer_weg(flaeche: str, ordnung: str = "frei", muster: str = "standard") -> float:
    """Mittlere Weglänge (Felder) über alle Paare befahrbarer Felder."""
    return M.karte(flaeche, ordnung, muster).mittlerer_weg()
