"""PDF-Zusammenfassung des eingestellten Laufs (fpdf2, Standardschrift: nur Zeichen aus Latin-1)."""

from fpdf import FPDF

import ein_constants as C
import ein_evaluation as ev

_ERSATZ = {"–": "-", "—": "-", "„": '"', "“": '"', "‚": "'", "‘": "'", "…": "...", "≥": ">=", "≤": "<="}


def latin1(text: str) -> str:
    """Zeichen ersetzen, die die Standardschrift nicht kennt; Fettdruck-Sternchen entfernen."""
    for alt, neu in _ERSATZ.items():
        text = text.replace(alt, neu)
    return text.replace("**", "").encode("latin-1", "replace").decode("latin-1")


def zeilen(n: int, frei, rechts) -> list:
    """Tabellenzeilen (Kennzahl, freie Gänge, rechte Seite) für den Bericht."""
    return [
        ("Ziele je Takt (Takte %d bis %d)" % (C.WARM, C.SCHRITTE - 1), ev.zahl(frei.durchsatz, 3), ev.zahl(rechts.durchsatz, 3)),
        ("erreichte Ziele in %d Takten" % C.SCHRITTE, str(frei.erreicht_gesamt), str(rechts.erreicht_gesamt)),
        ("erster nachgewiesener Stillstand",) + tuple(ev.takt_text(k.stillstand) if k.geprueft else "nicht geprüft" for k in (frei, rechts)),
        ("am Ende festsitzende Fahrzeuge",) + tuple("%d von %d" % (k.fest, n) if k.geprueft else "nicht geprüft" for k in (frei, rechts)),
        ("alle stehen ab Takt (beobachtet)", ev.takt_text(frei.halt), ev.takt_text(rechts.halt)),
    ]


def build_pdf(flaeche: str, name_rechts: str, n: int, seed: int, frei, rechts, verdikt: str) -> bytes:
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 16)
    pdf.cell(0, 10, latin1("Einbahnen: freie Gänge gegen " + name_rechts), new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 11)
    pdf.multi_cell(0, 6, latin1("Fläche: %s, %d befahrbare Felder, %d Fahrzeuge, Zufalls-Seed %d. Ausgedachtes Modell, keine Betriebsdaten."
                                % (C.FLAECHE_TEXT[flaeche], C.FELDER[flaeche], n, seed)), new_x="LMARGIN", new_y="NEXT")
    pdf.ln(3)
    breiten = (80, 50, 50)
    pdf.set_font("Helvetica", "B", 10)
    for text, breite in zip(("Kennzahl", "freie Gänge", name_rechts), breiten):
        pdf.cell(breite, 7, latin1(text), border=1)
    pdf.ln()
    pdf.set_font("Helvetica", "", 10)
    for reihe in zeilen(n, frei, rechts):
        for text, breite in zip(reihe, breiten):
            pdf.cell(breite, 7, latin1(text), border=1)
        pdf.ln()
    pdf.ln(3)
    pdf.multi_cell(0, 6, latin1(verdikt), new_x="LMARGIN", new_y="NEXT")
    return bytes(pdf.output())
