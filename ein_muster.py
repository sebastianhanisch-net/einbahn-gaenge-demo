"""Die Flächen und Einbahnmuster dieses Stücks (demo-eigen; die Grundflächen kommen unverändert aus dem gemeinsamen Kern).

Drei Flächen: "standard" (26 x 16, 216 Felder), "lang" (25 x 13, längere Gänge, 136 Felder) und "zwei" (32 x 22, Gänge 2 Felder breit, 504 Felder).
Muster der Einbahn (nur einspurig):
* "standard": Zeilengänge abwechselnd nach rechts und links, Spaltengänge abwechselnd nach oben und unten.
* "ringe":    jeder Regalblock ist ein Ring, Nachbarblöcke drehen entgegengesetzt; jedes Gangstück zwischen zwei Kreuzungen ist gerichtet.
* "zeilen":   nur die Zeilengänge sind Einbahnen, die Spaltengänge bleiben in beide Richtungen befahrbar."""

from functools import lru_cache

from agv_karte import karte_aus_regel, karte_gitter, standard_karte, zweite_karte, zweispur_karte

MUSTER = ("standard", "ringe", "zeilen")
MUSTER_TEXT = {"standard": "Zeilen und Spalten abwechselnd", "ringe": "Ringe um die Regalblöcke", "zeilen": "nur Zeilen abwechselnd"}

# Raster der einspurigen Flächen: (Breite, Höhe, Abstand der Zeilengänge, Abstand der Spaltengänge)
RASTER = {"standard": (26, 16, 3, 5), "lang": (25, 13, 4, 8)}

_BASIS = {"standard": standard_karte, "lang": zweite_karte, "zwei": zweispur_karte}


def ring_richtung(x: int, y: int, dx: int, dy: int, dz: int, ds: int) -> bool:
    """Regel des Ringmusters: ist die Fahrt von (x, y) in Richtung (dx, dy) erlaubt?

    Der Block (a, b) zwischen den Spaltengängen a, a+1 und den Zeilengängen b, b+1 dreht im Uhrzeigersinn, wenn a + b gerade ist, sonst dagegen.
    Jedes Gangstück gehört zu zwei Nachbarblöcken (am Rand zu einem), die darauf dieselbe Richtung verlangen."""
    if dy == 0:                                        # Gangstück einer Zeile: Spalte des Blocks a, Zeilengang j
        a, j = min(x, x + dx) // ds, y // dz
        return dx == (1 if (a + j) % 2 == 0 else -1)
    i, b = x // ds, min(y, y + dy) // dz               # Gangstück einer Spalte: Spaltengang i, Zeile des Blocks b
    return dy == (-1 if (i + b) % 2 == 0 else 1)


@lru_cache(maxsize=None)
def ringe_karte(flaeche: str):
    b, h, dz, ds = RASTER[flaeche]
    frei = [(x, y) for y in range(h) for x in range(b) if y % dz == 0 or x % ds == 0]
    return karte_aus_regel(b, h, frei, lambda x, y, dx, dy: ring_richtung(x, y, dx, dy, dz, ds), "ringe-" + flaeche)


@lru_cache(maxsize=None)
def karte(flaeche: str, ordnung: str = "frei", muster: str = "standard"):
    """Die Karte zu Fläche, Verkehrsordnung ("frei", "einbahn", "rechts") und Einbahnmuster."""
    if flaeche not in _BASIS or muster not in MUSTER:
        raise ValueError("unbekannte Fläche oder unbekanntes Muster")
    if muster == "standard":
        return _BASIS[flaeche](ordnung)
    if ordnung != "einbahn" or flaeche not in RASTER:
        raise ValueError("Ringe und 'nur Zeilen' gibt es nur als Einbahn auf den einspurigen Flächen")
    if muster == "ringe":
        return ringe_karte(flaeche)
    b, h, dz, ds = RASTER[flaeche]
    return karte_gitter(b, h, dz, ds, 1, "einbahn", muster="zeilen", name="zeilen-" + flaeche)


def verfahren(flaeche: str, ordnung: str, muster: str = "standard") -> str:
    """Wie auf dieser Karte gefahren wird: abgestimmt (PIBT) oder mit bloßem Warten.

    Warten setzt voraus, dass kein Feldpaar in beide Richtungen befahrbar ist: sonst stehen sich zwei Fahrzeuge für immer gegenüber. Deshalb fahren freie
    Gänge, zweispurige Einbahnen (Spurwechsel in beide Richtungen) und das Muster "nur Zeilen" mit PIBT."""
    if ordnung == "frei" or muster == "zeilen" or (ordnung == "einbahn" and flaeche == "zwei"):
        return "pibt"
    return "warten"
