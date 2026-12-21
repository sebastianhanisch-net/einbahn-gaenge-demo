"""Verdikte als reine Funktionen: Kennzahlen oder Zeilen hinein, (Art, Text) heraus. Die App ruft st.<Art>(Text)."""

import ein_constants as C
import ein_daten as D


def zahl(x: float, stellen: int = 1) -> str:
    """Deutsche Dezimalschreibweise; ganze Zahlen ohne Nachkommastellen, wenn stellen=1."""
    text = f"{x:.{stellen}f}"
    if stellen == 1 and text.endswith(".0"):
        text = text[:-2]
    return text.replace(".", ",")


def takt_text(takt) -> str:
    return "keiner" if takt is None else "Takt %d" % takt


def belegung(flaeche: str, n: float) -> float:
    """Belegung in Prozent der befahrbaren Felder."""
    return 100.0 * n / C.FELDER[flaeche]


def mehr_weniger(wert: float, basis: float) -> str:
    """'12 Prozent mehr' bzw. '12 Prozent weniger' gegenüber der Basis; 'gleich viel' bei weniger als 0,5 Prozent Abstand."""
    p = 100.0 * (wert - basis) / basis
    if abs(p) < 0.5:
        return "gleich viel"
    return "%s Prozent %s" % (zahl(abs(p), 0), "mehr" if p > 0 else "weniger")


# name: (Nominativ, mit Artikel) der rechten Seite
NAMEN = {"einbahn": ("die Einbahn", "Einbahn"), "rechts": ("der Rechtsverkehr", "Rechtsverkehr")}


def verdikt_lauf(ordnung: str, n: int, frei, rechts, zeile_frei: dict, zeile_rechts: dict) -> tuple:
    """Kernfrage zum eingestellten Lauf. zeile_*: Rasterzeile (Mittel über viele Läufe) bei der nächsten vorgerechneten Fahrzeugzahl."""
    mit_artikel, name = NAMEN[ordnung]
    m_frei, m_rechts, laeufe, n_raster = zeile_frei["durchsatz"], zeile_rechts["durchsatz"], zeile_rechts["laeufe"], zeile_rechts["n"]
    mittel = "Im Mittel über %d vorgerechnete Läufe bei %d Fahrzeugen sind es %s (%s) gegen %s (freie Gänge) Ziele je Takt." % (
        laeufe, n_raster, zahl(m_rechts, 3), name, zahl(m_frei, 3))
    if rechts.stillstand is not None:
        text = "**Nein, so nicht:** In diesem Lauf fährt sich %s ab Takt %d fest; am Ende sitzen %d von %d Fahrzeugen nachgewiesen fest und es wurden " \
               "%d Ziele erreicht (freie Gänge: %d). " % (mit_artikel, rechts.stillstand, rechts.fest, n, rechts.erreicht_gesamt, frei.erreicht_gesamt)
        text += "Bei %d Fahrzeugen geschieht das in %d von %d vorgerechneten Läufen." % (n_raster, zeile_rechts["stillstand"], laeufe)
        return "warning", text
    if rechts.halt is not None:
        text = "**Nein, so nicht:** In diesem Lauf kommt %s zum Stehen: ab Takt %d fährt kein Fahrzeug mehr (beobachtet bis Takt %d). Erreicht wurden " \
               "%d Ziele (freie Gänge: %d). " % (mit_artikel, rechts.halt, C.SCHRITTE, rechts.erreicht_gesamt, frei.erreicht_gesamt)
        text += "Bei %d Fahrzeugen geschieht das in %d von %d vorgerechneten Läufen." % (n_raster, zeile_rechts["halt"], laeufe)
        return "warning", text
    vorn = rechts.durchsatz > frei.durchsatz
    vorn_mittel = m_rechts > m_frei
    anfang = "In diesem Lauf erreicht %s %s Ziele je Takt, die freien Gänge %s: %s. " % (
        mit_artikel, zahl(rechts.durchsatz, 3), zahl(frei.durchsatz, 3), mehr_weniger(rechts.durchsatz, frei.durchsatz))
    stehende = ""
    fest = max(zeile_rechts["stillstand"], zeile_rechts["halt"])
    if fest:
        stehende = " Von den %d vorgerechneten Läufen fahren sich dabei %d fest." % (laeufe, fest)
    if vorn and vorn_mittel:
        return "success", "**Ja, hier lohnt sich %s.** %s%s%s" % (mit_artikel, anfang, mittel, stehende)
    if not vorn and not vorn_mittel:
        return "info", "**Nein, hier lohnt sich %s nicht.** %s%s%s" % (mit_artikel, anfang, mittel, stehende)
    return "info", "**Knapp:** Dieser eine Lauf und das Mittel sind sich nicht einig. %s%s%s" % (anfang, mittel, stehende)


def verdikt_wechsel(flaeche: str, ordnung: str, n: int, reihe: list, referenz: list) -> tuple:
    """Zur Kurve (Folgeregel Umlauf): wo wechselt die Führung? reihe: rechte Seite, referenz: freie Gänge (Rasterzeilen)."""
    mit_artikel, _ = NAMEN[ordnung]
    punkt, wechsel = D.wechselpunkt(reihe, referenz), D.vorzeichenwechsel(reihe, referenz)
    letztes = reihe[-1]["n"]
    if punkt is None:
        return "info", ("Bei keiner der vorgerechneten Fahrzeugzahlen (bis %d, also %s Prozent belegt) liegt %s im Mittel vor den freien Gängen."
                        % (letztes, zahl(belegung(flaeche, letztes), 0), mit_artikel))
    if D.vorsprung(reihe, referenz) < C.BELASTBAR:
        vorn = " und ".join(str(a["n"]) for a, b in zip(reihe, referenz) if a["durchsatz"] > b["durchsatz"])
        return "info", ("Nur bei %s Fahrzeugen liegt %s im Mittel vorn, und dort nur um rund %s Prozent. Das ist **kein belastbarer Wechselpunkt**."
                        % (vorn, mit_artikel, zahl(100 * D.vorsprung(reihe, referenz))))
    if len(wechsel) > 1:
        stellen = ", ".join("zwischen %d und %d" % (a, b) for a, b, _ in wechsel)
        return "info", "Die Führung wechselt **mehrmals** (%s Fahrzeuge). Eine einzige Schwelle gibt es hier nicht." % stellen
    text = "Im Mittel wechselt die Führung mit Umlauf bei etwa **%s Fahrzeugen** (%s Prozent belegt): darunter liegen die freien Gänge vorn, darüber %s." % (
        zahl(punkt, 0), zahl(belegung(flaeche, punkt), 0), mit_artikel)
    if n > punkt:
        text += " Mit Ihren %d Fahrzeugen sind Sie darüber." % n
    elif n < punkt:
        text += " Mit Ihren %d Fahrzeugen sind Sie darunter." % n
    return "info", text


def verdikt_breite(zeilen: dict, halte: list) -> tuple:
    """Experiment 1. zeilen: {'standard'|'lang'|'zwei': [(n, Abstand der Einbahn zur freien Fläche in Prozent), ...]};
    halte: [(n, stehen gebliebene Läufe, Läufe)] der zweispurigen Einbahn, nur Zeilen mit mindestens einem."""
    teile = []
    for flaeche, name in (("standard", "Standardfläche"), ("lang", "lange Gänge")):
        n, p = zeilen[flaeche][-1]
        teile.append("%s bei %d Fahrzeugen: %s %s" % (name, n, zahl(abs(p), 0), "Prozent mehr" if p > 0 else "Prozent weniger"))
    n_klein, p_klein = zeilen["standard"][0]
    zwei = zeilen["zwei"]
    vorn = [(n, p) for n, p in zwei if p > 0]
    text = "**Einspurig** liegt die Einbahn bei viel Verkehr vorn (%s) und bei wenig Verkehr hinten (%d Fahrzeuge: %s Prozent %s). " % (
        "; ".join(teile), n_klein, zahl(abs(p_klein), 0), "mehr" if p_klein > 0 else "weniger")
    if not vorn:
        art = "success"
        text += "**Zweispurig** liegt sie bei allen %d gerechneten Fahrzeugzahlen zurück." % len(zwei)
    else:
        art = "info"
        text += "**Zweispurig** liegt sie bei %d von %d gerechneten Fahrzeugzahlen zurück; davor nur bei %s Fahrzeugen, um rund %s Prozent." % (
            len(zwei) - len(vorn), len(zwei), " und ".join(str(n) for n, _ in vorn), zahl(max(p for _, p in vorn)))
    if halte:
        text += " Dabei kommt die zweispurige Einbahn in einzelnen Läufen ganz zum Stehen (%s); das drückt ihr Mittel." % (
            ", ".join("%d Fahrzeuge: %d von %d" % h for h in halte))
    return art, text


def verdikt_folge(flaeche: str, ordnung: str, n: int, zeile: dict, zeilen: list, zeile_umlauf: dict) -> tuple:
    """Experiment 2: Blockregelung gegen Umlauf. zeile: Rasterzeile (Blockregelung) bei n, zeilen: alle Rasterzeilen der Blockregelung."""
    _, name = NAMEN[ordnung]
    ab = next((z["n"] for z in zeilen if 2 * z["stillstand"] >= z["laeufe"]), None)
    text = "Bei **%d Fahrzeugen** fährt sich mit Blockregelung die Verkehrsordnung %s in %d von %d Läufen fest, mit Umlauf in %d. " % (
        zeile["n"], name, zeile["stillstand"], zeile["laeufe"], zeile_umlauf["stillstand"])
    if ab is None:
        text += "Bei keiner gerechneten Fahrzeugzahl passiert das in der Hälfte der Läufe oder öfter."
    else:
        text += "Unter den gerechneten Fahrzeugzahlen steht mindestens die Hälfte der Läufe erstmals bei %d Fahrzeugen (%s Prozent belegt)." % (ab, zahl(belegung(flaeche, ab), 0))
    if 2 * zeile["stillstand"] >= zeile["laeufe"]:
        return "warning", text
    if zeile["stillstand"] > 0:
        return "info", text
    return "success", text


def verdikt_muster(punkte: dict, halte: dict, schwelle: int = 8) -> tuple:
    """Experiment 3. punkte: {'standard'|'lang': {'standard': Wechselpunkt, 'ringe': ..., 'zeilen': ...}} (None = nie vorn);
    halte: {'standard'|'lang': (n, stehen gebliebene Läufe, Läufe)} des Musters 'nur Zeilen' bei der größten Fahrzeugzahl."""
    flaechen = {"standard": "Standardfläche", "lang": "lange Gänge"}
    abstaende = [(abs(je["ringe"] - je["standard"]), f) for f, je in punkte.items() if je["ringe"] is not None and je["standard"] is not None]
    teile, gut = [], True
    if len(abstaende) == len(punkte):
        groesste = max(a for a, _ in abstaende)
        teile.append("**Ringe** verschieben den Wechselpunkt gegenüber den abwechselnden Zeilen und Spalten um höchstens rund %s Fahrzeuge (%s)." % (
            zahl(groesste, 0), ", ".join("%s %s" % (flaechen[f], zahl(a, 0)) for a, f in abstaende)))
        gut = groesste < schwelle
    else:
        teile.append("**Ringe** haben nicht auf beiden Flächen einen Wechselpunkt.")
        gut = False
    nie = [f for f, je in punkte.items() if je["zeilen"] is None]
    if nie:
        gut = False
        teile.append("**Nur Zeilen** liegt mit abgestimmtem Fahren bei keiner gerechneten Fahrzeugzahl vor den freien Gängen (%s)." % ", ".join(flaechen[f] for f in nie))
    else:
        d = max(abs(je["zeilen"] - je["standard"]) for je in punkte.values() if je["standard"] is not None)
        teile.append("**Nur Zeilen** verschiebt ihn um bis zu %s Fahrzeuge." % zahl(d, 0))
        gut = gut and d < schwelle
    stehen = ["%s bei %d Fahrzeugen: %d von %d Läufen" % (flaechen[f], n, k, laeufe) for f, (n, k, laeufe) in halte.items() if k]
    if stehen:
        teile.append("Dort kommt das abgestimmte Fahren auch ganz zum Stehen (%s)." % "; ".join(stehen))
    teile.append("Das Muster ist also nicht egal." if not gut else "Das Muster ändert hier wenig.")
    return ("success" if gut else "warning"), " ".join(teile)
