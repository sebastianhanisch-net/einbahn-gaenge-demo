"""Konstanten: Regler-Grenzen, Flächen, Raster der Vorrechnung, Farben und Presets."""

# Flächen: "standard" und "lang" haben 1 Feld breite Gänge, "zwei" 2 Felder breite (gemeinsamer Rechenkern, agv_karte.py).
FLAECHEN = ("standard", "lang", "zwei")
FELDER = {"standard": 216, "lang": 136, "zwei": 504}
FLAECHE_TEXT = {"standard": "Standardfläche (26 x 16)", "lang": "längere Gänge (25 x 13)", "zwei": "zweispurig (32 x 22)"}
FLAECHEN_EINSPURIG = ("standard", "lang")

BREITEN = (1, 2)
DEFAULT_BREITE = 1
DEFAULT_FLAECHE = "standard"                     # nur bei Gangbreite 1
ORDNUNGEN_BREIT = ("einbahn", "rechts")          # nur bei Gangbreite 2; die linke Seite ist immer "frei"
DEFAULT_ORDNUNG = "einbahn"
FOLGEN = ("umlauf", "zone")
DEFAULT_FOLGE = "umlauf"

ANTEIL_MIN, ANTEIL_MAX, DEFAULT_ANTEIL = 2, 38, 37     # Belegung in Prozent der befahrbaren Felder
SEED_MAX, DEFAULT_SEED = 999999, 1

SCHRITTE, WARM = 800, 200                        # Lauflänge; Durchsatz zählt ab Takt WARM
SZENE_LAENGE, SZENE_HOECHST = 150, 300           # Ausschnitt der Draufsicht (Takte)
SZENE_NACHLAUF = 60                              # so viele Takte nach dem ersten Stillstand bleiben sichtbar
HALT_MINDEST = 100                               # so lange muss bis zum Ende alles stehen, damit ein Lauf als stehen geblieben gilt
BELASTBAR = 0.02                                 # erst ab diesem Vorsprung nennt die App einen Wechselpunkt

# Vorrechnung (data/kurven.json, tools/vorrechnen.py): 20 Läufe je Zelle
SEED_AB, SEEDS = 31100, 20
N_RASTER = {
    "standard": (4, 8, 12, 16, 20, 24, 28, 32, 36, 40, 44, 48, 56, 64, 72, 80),
    "lang": (4, 8, 12, 16, 20, 24, 28, 32, 36, 40, 44, 48, 52),
    "zwei": (8, 16, 32, 48, 64, 96, 128, 160, 192),
}

FARBE_FREI = "#0b5cc4"
FARBE_EINBAHN = "#c1272d"
FARBE_ZONE = "#e08a00"
FARBE_RECHTS = "#7a3fb0"
FARBE_LANG = "#1d7a46"

PRESETS = {
    "Viel Verkehr (Voreinstellung)": {"breite": 1, "flaeche": "standard", "folge": "umlauf", "anteil": 37, "seed": DEFAULT_SEED},
    "Wenig Verkehr": {"breite": 1, "flaeche": "standard", "folge": "umlauf", "anteil": 2, "seed": DEFAULT_SEED},
    "Blockregelung": {"breite": 1, "flaeche": "standard", "folge": "zone", "anteil": 37, "seed": DEFAULT_SEED},
    "Längere Gänge": {"breite": 1, "flaeche": "lang", "folge": "umlauf", "anteil": 30, "seed": DEFAULT_SEED},
    "Zwei Spuren, Einbahn": {"breite": 2, "ordnung": "einbahn", "anteil": 19, "seed": DEFAULT_SEED},
    "Zwei Spuren, Rechtsverkehr": {"breite": 2, "ordnung": "rechts", "folge": "zone", "anteil": 10, "seed": DEFAULT_SEED},
}
PRESET_HELP = {
    "Viel Verkehr (Voreinstellung)": "80 Fahrzeuge auf 216 Feldern, Gänge ein Feld breit: links freie Gänge mit abgestimmtem Fahren, rechts Einbahn mit Warten.",
    "Wenig Verkehr": "4 Fahrzeuge: hier überwiegen die längeren Wege der Einbahn.",
    "Blockregelung": "80 Fahrzeuge, aber ein geschlossener Kreis darf nicht weiterrücken.",
    "Längere Gänge": "Zweite Fläche mit längeren Gängen, 41 Fahrzeuge.",
    "Zwei Spuren, Einbahn": "Gänge zwei Felder breit, 96 Fahrzeuge: beide Seiten fahren abgestimmt.",
    "Zwei Spuren, Rechtsverkehr": "Gänge zwei Felder breit, 50 Fahrzeuge, Rechtsverkehr mit Warten und Blockregelung.",
}
