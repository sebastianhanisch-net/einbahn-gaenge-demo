"""Die Live-Rechnung eines Klicks: je Seite ein Lauf über alle Takte mit Spur, daraus Kennzahlen und die Szene der Draufsicht.

Beide Seiten haben dieselben Startfelder und dieselbe Folge der Ziele je Fahrzeug (gleicher Zufalls-Seed, gleiche Zahl der Felder)."""

from dataclasses import dataclass

import ein_constants as C
import ein_daten as D
import ein_muster as M
from agv_szene import szene
from agv_verfahren import lauf


@dataclass(frozen=True)
class Kennzahlen:
    """Was die App von einem Lauf über SCHRITTE Takte zeigt."""

    durchsatz: float                    # erreichte Ziele je Takt, Takte WARM .. SCHRITTE-1
    erreicht_gesamt: int                # erreichte Ziele in allen Takten
    stillstand: int = None              # erster Takt mit nachgewiesen festsitzenden Fahrzeugen (nur beim Warten geprüft)
    kreis: tuple = ()                   # die Fahrzeuge des ersten Wartekreises (ab 0 gezählt)
    fest: int = 0                       # am Ende nachgewiesen festsitzende Fahrzeuge
    halt: int = None                    # ab diesem Takt fährt bis zum Ende keines mehr (nur beobachtet)
    geprueft: bool = True               # wurde ein Stillstand überhaupt nachgewiesen gesucht? (nur beim Warten)


def simuliere(flaeche: str, ordnung: str, folge: str, n: int, seed: int, muster: str = "standard"):
    """Ein Lauf mit Spur. Das Verfahren folgt aus der Karte (ein_muster.verfahren); die Folgeregel wirkt nur beim Warten."""
    verfahren = M.verfahren(flaeche, ordnung, muster)
    if verfahren == "pibt":
        folge = "umlauf"
    return lauf(M.karte(flaeche, ordnung, muster), verfahren, n, seed, C.SCHRITTE, C.WARM, folge=folge, spur=True)


def kennzahlen(erg) -> Kennzahlen:
    return Kennzahlen(erg.durchsatz, erg.erreicht_gesamt, erg.stillstand, erg.kreis, len(erg.fest), D.halt(erg.spur["pos"]), erg.verfahren == "warten")


def steht_ab(k: Kennzahlen):
    """Der früheste Takt, ab dem etwas steht: bewiesener Stillstand oder beobachtetes Stehen aller; None, wenn nichts davon."""
    takte = [t for t in (k.stillstand, k.halt) if t is not None]
    return min(takte) if takte else None


def ausschnitt(stillstand=None) -> tuple:
    """Zustände (von, bis) der Draufsicht, höchstens SZENE_HOECHST Takte lang.

    Ohne Festfahren die ersten SZENE_LAENGE Takte; sonst bis SZENE_NACHLAUF Takte hinter das erste Festfahren."""
    bis = C.SZENE_LAENGE if stillstand is None else max(C.SZENE_LAENGE, stillstand + C.SZENE_NACHLAUF)
    bis = min(C.SCHRITTE, bis)
    return max(0, bis - C.SZENE_HOECHST), bis


def titel(ordnung: str, verfahren: str, folge: str) -> str:
    if ordnung == "frei":
        return "Freie Gänge, abgestimmt"
    name = "Einbahn" if ordnung == "einbahn" else "Rechtsverkehr"
    if verfahren == "pibt":
        return name + ", abgestimmt"
    return name + ", Warten, " + ("Umlauf" if folge == "umlauf" else "Blockregelung")


def untertitel(ordnung: str, verfahren: str, k: Kennzahlen) -> str:
    """Ein Satz über dem Feld der Draufsicht."""
    if ordnung == "frei":
        return "Jedes Gangstück in beide Richtungen; wer Vorrang hat, schiebt andere beiseite."
    if k.stillstand is not None:
        return "Ab Takt %d festgefahren: Der eingerahmte Kreis darf nicht weiterrücken." % k.stillstand
    if k.halt is not None:
        return "Ab Takt %d fährt hier kein Fahrzeug mehr (beobachtet bis zum Ende des Laufs)." % k.halt
    if verfahren == "pibt":
        return "Pfeile zeigen die erlaubte Richtung; abgestimmt gefahren."
    return "Pfeile zeigen die erlaubte Richtung; ist das nächste Feld besetzt, wird gewartet."


def szene_aus(erg, karte, von: int, bis: int, text: str) -> dict:
    """Szene des Ausschnitts. Vorrangnummern und Vererbung (PIBT) lässt die Draufsicht hier weg: sie sind Thema eines anderen Stücks."""
    spur = {k: v for k, v in erg.spur.items() if k not in ("vorrang", "geerbt")}
    return szene(karte, spur, von, bis, untertitel=text)
