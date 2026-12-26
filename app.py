"""Einbahnen: Layout statt Absprache? - interaktive Konzept-Demo
Sebastian Hanisch - Operations Research und Machine Learning

Zweites Stück der Linie „Viele Fahrzeuge, eine Fläche“: dieselbe Fläche mit Gängen, aber jedes Gangstück nur in eine Richtung befahrbar, und in
einspurigen Gängen wird dort mit bloßem Warten gefahren. Daneben freie Gänge, in denen abgestimmt gefahren wird (PIBT). Unter anderem entscheiden
Gangbreite, Belegung, Folgeregel und Einbahnmuster.

Lauffähig mit: streamlit run app.py
"""

import streamlit as st

import ein_constants as C
import ein_daten as D
import ein_live as L
import ein_muster as M
from agv_szene import seite
from ein_evaluation import NAMEN, takt_text, verdikt_breite, verdikt_folge, verdikt_lauf, verdikt_muster, verdikt_wechsel, zahl
from ein_layout import dunkles_design, kopf_css
from ein_pdf_export import build_pdf
from ein_presets import (
    bounds,
    init_session_state_defaults,
    load_permalink_settings,
    randomize_seed,
    seed_widget,
    sidebar_presets,
    stash,
    sync_query_params,
    wert,
)
from ein_visualization import build_breite, build_kurve, build_muster, build_stillstand

st.set_page_config(page_title="Einbahnen – Sebastian Hanisch", layout="wide")


@st.cache_resource(show_spinner="Der Lauf wird gerechnet ...", max_entries=6)
def _lauf(flaeche, ordnung, folge, n, seed):
    """Ein Lauf mit Spur (wird nur gelesen, nie verändert)."""
    return L.simuliere(flaeche, ordnung, folge, n, seed)


# Fester Kopf: nur der Titel bleibt beim Scrollen oben (Stylesheet in ein_layout.py).
st.html(kopf_css(dunkles_design()))
with st.container(key="kopf"):
    st.title("↪️ Einbahnen: Layout statt Absprache?")
st.markdown(
    """
Viele Fahrzeuge auf einer Fläche mit Gängen. Wird jedes Gangstück zur **Einbahn** und ist ein Gang nur ein Feld breit, können sich zwei Fahrzeuge dort
nicht mehr frontal begegnen: Dann genügt **bloßes Warten**, sofern ein voller Kreis gemeinsam weiterrücken darf. Dafür werden die **Wege länger**.
Daneben stehen **freie Gänge**, in denen die Fahrzeuge **abgestimmt** ausweichen. Die Frage ist, was mehr Ziele je Takt bringt, und die Antwort hängt
unter anderem an der **Belegung**, an der **Gangbreite**, am **Einbahnmuster** und daran, ob ein **voller Kreis gemeinsam weiterrücken** darf.

Weiter unten: die Kurve über die Fahrzeugzahl, drei **🔬 Experimente**, **🚧 Wo die Annahmen enden** und der Expander **📐 Mathematische Formulierung**.
"""
)

# erklaerseite:einfach:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/einbahn-gaenge-erklaert.json, nicht von Hand ändern)
with st.expander("💬 In einfachen Worten"):
    st.markdown(
        """
In einem erfundenen Lager fahren Fahrzeuge durch Gänge zu immer neuen Zielen. In schmalen Gängen können sich zwei von vorn begegnen, und keines kommt vorbei. Eine **Einbahn** verhindert das: Jeder Gang wird nur noch in eine Richtung befahren, und bloßes Warten vor einem besetzten Feld kann dann genügen. Dafür werden die **Wege länger**. Die Demo stellt das neben **freie Gänge**, in denen die Fahrzeuge abgestimmt ausweichen, und zählt, wie viele Ziele erreicht werden. In den Messläufen mit schmalen Gängen lagen bei wenig Verkehr die freien Gänge vorn, bei dichtem Verkehr die Einbahn mit abwechselnden Richtungen. Mit zwei Spuren je Gang lagen meist die freien Gänge vorn. Beim Warten muss außerdem ein **Kreis** wartender Fahrzeuge gemeinsam weiterrücken dürfen, sonst kann er für immer stehen.

[Ausführlich und verständlich erklärt, mit Fachteil](https://sebastianhanisch.net/einbahn-gaenge-erklaert.html)
        """
    )
# erklaerseite:einfach:end

with st.expander("So funktioniert die Demo", expanded=True):
    st.markdown(
        """
1. **Die Fläche** ist ein Raster mit Regalblöcken; dazwischen liegen Gänge, ein oder zwei Felder breit.
2. **Ein Takt:** Alle Fahrzeuge entscheiden gleichzeitig. Jedes fährt höchstens ein Feld, nie stehen zwei auf demselben, und zwei dürfen nicht die
   Plätze tauschen. Am Ziel bekommt ein Fahrzeug sofort ein neues (zufällig, links und rechts dieselbe Folge).
3. **Links, freie Gänge:** Jede Richtung ist erlaubt. Gefahren wird mit **PIBT**: Jedes Fahrzeug hat einen Vorrang, und wer höheren Vorrang hat, darf
   andere beiseiteschieben. Wie das geht, ist Thema von `takt-vorrang-demo`.
4. **Rechts, Einbahn:** Die Gänge wechseln sich in ihrer Richtung ab. Jedes Fahrzeug nimmt seinen kürzesten erlaubten Weg und **wartet**, wenn das
   nächste Feld besetzt ist. Bei zwei Spuren je Gang lässt sich die Spur wechseln; dort fahren auch die Einbahnen abgestimmt. Außerdem gibt es
   **Rechtsverkehr** (je Gang eine Spur je Richtung) mit Warten.
5. **Folgeregel:** **Umlauf** heißt, ein geschlossener Kreis aus drei oder mehr Fahrzeugen darf gemeinsam weiterrücken. **Blockregelung** heißt,
   man fährt nur in ein Feld, das frei wird, ohne dass sich dabei ein Kreis schließt.
6. **Stillstand:** Beim Warten ist **bewiesen**, dass die genannten Fahrzeuge nie wieder fahren. Beim abgestimmten Fahren wird nichts bewiesen; dort
   heißt es nur, dass ab einem Takt **bis zum Ende des Laufs** kein Fahrzeug mehr gefahren ist.
        """
    )

st.caption("🔗 Die Adresszeile oben spiegelt Ihre aktuelle Konfiguration wider – einfach kopieren, um ein Szenario zu teilen.")

load_permalink_settings()
init_session_state_defaults()

with st.sidebar:
    sidebar_presets()  # Schnellstart oben, das aktive Preset ist hervorgehoben
    st.header("⚙️ Einstellungen")
    breite = st.radio("Gangbreite (Felder)", C.BREITEN, key="breite_radio", horizontal=True,
                      help="1: ein Fahrzeug passt durch einen Gang. 2: zwei Spuren je Gang (andere, größere Fläche).")
    if breite == 1:
        seed_widget("flaeche_radio")
        flaeche = st.radio("Fläche", C.FLAECHEN_EINSPURIG, key="flaeche_radio", format_func=C.FLAECHE_TEXT.get,
                           help="Die zweite Fläche hat längere Gänge und weniger Kreuzungen.")
        stash("flaeche_radio")
        ordnung = "einbahn"
    else:
        flaeche = "zwei"
        seed_widget("ordnung_radio")
        ordnung = st.radio("Verkehrsordnung rechts", C.ORDNUNGEN_BREIT, key="ordnung_radio",
                           format_func={"einbahn": "Einbahn, abgestimmt", "rechts": "Rechtsverkehr, Warten"}.get,
                           help="Links stehen immer die freien Gänge. Einbahn: beide Spuren eines Gangs in dieselbe Richtung. "
                                "Rechtsverkehr: je Gang eine Spur je Richtung, Kreuzungen werden Kreisverkehre.")
        stash("ordnung_radio")
    anteil = st.slider("Belegung (% der befahrbaren Felder)", *bounds("anteil_slider"), key="anteil_slider",
                       help="Anteil der Felder, auf denen ein Fahrzeug steht.")
    n = D.fahrzeuge(flaeche, anteil)
    st.caption("Das sind **%d Fahrzeuge** auf %d befahrbaren Feldern." % (n, C.FELDER[flaeche]))
    mit_folge = breite == 1 or ordnung == "rechts"
    if mit_folge:
        seed_widget("folge_radio")
        folge = st.radio("Folgeregel (rechts)", C.FOLGEN, key="folge_radio",
                         format_func={"umlauf": "Umlauf", "zone": "Blockregelung"}.get,
                         help="Darf ein geschlossener Kreis wartender Fahrzeuge gemeinsam weiterrücken?")
        stash("folge_radio")
    else:
        folge = "umlauf"
    seed = st.number_input("Zufalls-Seed", *bounds("seed_input"), key="seed_input", step=1,
                           help="Legt Startfelder und die Folge der Ziele fest, für beide Seiten gleich.")
    st.button("🎲 Neuer Zufalls-Seed", width="stretch", on_click=randomize_seed)

breite, anteil, seed = int(breite), int(anteil), int(seed)
sync_query_params({"breite_radio": breite, "flaeche_radio": wert("flaeche_radio"), "ordnung_radio": wert("ordnung_radio"),
                   "folge_radio": wert("folge_radio"), "anteil_slider": anteil, "seed_input": seed})

nominativ, name = NAMEN[ordnung]
erg_frei = _lauf(flaeche, "frei", "umlauf", n, seed)
erg_rechts = _lauf(flaeche, ordnung, folge, n, seed)
frei, rechts = L.kennzahlen(erg_frei), L.kennzahlen(erg_rechts)

# --- Ergebnis ------------------------------------------------------------------------------------------------------------------------------

st.markdown("## 🎯 Ergebnis")
m1, m2, m3, m4 = st.columns(4)
m1.metric("Ziele je Takt, freie Gänge", zahl(frei.durchsatz, 3), delta="Referenz", delta_color="off", delta_arrow="off")
unterschied = rechts.durchsatz - frei.durchsatz
m2.metric("Ziele je Takt, " + name, zahl(rechts.durchsatz, 3), delta=("+" if unterschied >= 0 else "") + zahl(unterschied, 3))
m3.metric("Stillstand ab, " + name, takt_text(L.steht_ab(rechts)))
weg_frei, weg_rechts = D.mittlerer_weg(flaeche, "frei"), D.mittlerer_weg(flaeche, ordnung)
m4.metric("Mittlerer Weg, " + name + " (Felder)", zahl(weg_rechts), delta="+%s gegenüber frei" % zahl(weg_rechts - weg_frei), delta_color="inverse")
st.caption("Ein Lauf über %d Takte je Seite mit den Einstellungen links, gleiche Startfelder und gleiche Folge der Ziele. „Ziele je Takt“ zählt die Takte "
           "%d bis %d, alle Fahrzeuge zusammen. „Stillstand“: beim Warten ist bewiesen, dass mindestens ein Teil der Fahrzeuge nie mehr fährt; beim abgestimmten "
           "Fahren heißt es nur, dass ab diesem Takt bis zum Ende keines mehr fährt. Der mittlere Weg ist über alle Paare befahrbarer Felder gemittelt."
           % (C.SCHRITTE, C.WARM, C.SCHRITTE - 1))

# --- Draufsicht ----------------------------------------------------------------------------------------------------------------------------

if mit_folge:
    # feste Beschriftungen: ändern sie sich mit der Verkehrsordnung, zeigt der Schalter im Browser keine Auswahl mehr
    ansicht = st.radio("Draufsicht vergleicht", ("layout", "folge"), key="ansicht_radio", horizontal=True,
                       format_func={"layout": "freie Gänge gegen geregelte Gänge", "folge": "geregelte Gänge: Umlauf gegen Blockregelung"}.get)
else:
    ansicht = "layout"

if ansicht == "layout":
    seiten = (("frei", "umlauf", erg_frei, frei), (ordnung, folge, erg_rechts, rechts))
    von, bis = L.ausschnitt(L.steht_ab(rechts))
else:
    seiten = tuple((ordnung, f, e, L.kennzahlen(e)) for f in C.FOLGEN for e in [_lauf(flaeche, ordnung, f, n, seed)])
    von, bis = L.ausschnitt(L.steht_ab(seiten[1][3]))

felder = []
for seite_ordnung, seite_folge, erg, kennz in seiten:
    verfahren = M.verfahren(flaeche, seite_ordnung)
    text = L.untertitel(seite_ordnung, verfahren, kennz)
    felder.append((L.titel(seite_ordnung, verfahren, seite_folge), L.szene_aus(erg, M.karte(flaeche, seite_ordnung), von, bis, text)))
st.iframe(seite(felder, dunkles_design()), height="content")
st.caption("Takt %d bis %d, beide Felder mit denselben Startfeldern und derselben Folge der Ziele; die Zähler darunter zählen ab Takt %d. Eingerahmt "
           "sind Fahrzeuge in einem nachgewiesenen Wartekreis, gestrichelt die dahinter; ein Tipp auf ein Fahrzeug zeigt sein Ziel." % (von, bis, von))

zeile_frei = next(z for z in D.kurve(flaeche + "|frei") if z["n"] == D.naechstes_n(flaeche, n))
zeile_rechts = next(z for z in D.kurve(D.schluessel(flaeche, ordnung, folge)) if z["n"] == D.naechstes_n(flaeche, n))
art_kern, text_kern = verdikt_lauf(ordnung, n, frei, rechts, zeile_frei, zeile_rechts)

st.download_button(
    "📄 Ergebnis als PDF", data=lambda: build_pdf(flaeche, name, n, seed, frei, rechts, text_kern),
    file_name="einbahnen.pdf", mime="application/pdf", key="pdf_button", on_click="ignore",
)

# --- Kernfrage -----------------------------------------------------------------------------------------------------------------------------

st.markdown("## ❓ Kernfrage: Lohnt sich die Einbahn bei diesem Verkehr?")
getattr(st, art_kern)(text_kern)

st.markdown("## 📈 Ziele je Takt gegen die Zahl der Fahrzeuge")
st.caption("Mittel aus %d Läufen je Punkt (Zufalls-Seeds %d bis %d), %d Takte, gezählt ab Takt %d, vorgerechnet. Offene Kreise: In mindestens einem "
           "dieser Läufe haben sich Fahrzeuge festgefahren." % (C.SEEDS, C.SEED_AB, C.SEED_AB + C.SEEDS - 1, C.SCHRITTE, C.WARM))
linien = [("freie Gänge, abgestimmt", D.kurve(flaeche + "|frei"), C.FARBE_FREI, None)]
if flaeche == "zwei":
    linien.append(("Einbahn, abgestimmt", D.kurve("zwei|einbahn"), C.FARBE_EINBAHN, None))
    linien.append(("Rechtsverkehr, Umlauf", D.kurve("zwei|rechts|umlauf"), C.FARBE_RECHTS, None))
    if ordnung == "rechts":
        linien.append(("Rechtsverkehr, Blockregelung", D.kurve("zwei|rechts|zone"), C.FARBE_ZONE, "dash"))
else:
    linien.append(("Einbahn, Warten, Umlauf", D.kurve(flaeche + "|einbahn|umlauf"), C.FARBE_EINBAHN, None))
    linien.append(("Einbahn, Warten, Blockregelung", D.kurve(flaeche + "|einbahn|zone"), C.FARBE_ZONE, "dash"))
reihe, referenz = D.kurve(D.schluessel(flaeche, ordnung)), D.kurve(flaeche + "|frei")
st.plotly_chart(build_kurve(linien, n, D.belastbarer_wechselpunkt(reihe, referenz)), width="stretch", key="kurve_chart")
kind, text = verdikt_wechsel(flaeche, ordnung, n, reihe, referenz)
getattr(st, kind)(text)

st.markdown("---")

# --- Experimente ---------------------------------------------------------------------------------------------------------------------------

raster_n = D.naechstes_n(flaeche, n)
if raster_n != n:
    st.caption("Die Experimente sind für bestimmte Fahrzeugzahlen vorgerechnet; für Ihre %d zeigen die Sätze den nächsten Wert, %d." % (n, raster_n))

st.subheader("🔬 Experiment 1: Ab welcher Gangbreite kippt es?")
st.caption("Abstand der Einbahn (Umlauf) zu den freien Gängen in Prozent, über der Belegung. Über der Nulllinie bringt die Einbahn mehr. Einspurig wird "
           "auf der Einbahn gewartet, zweispurig auch dort abgestimmt gefahren.")
abstaende = {f: D.abstand_prozent(D.kurve(D.schluessel(f, "einbahn")), D.kurve(f + "|frei")) for f in C.FLAECHEN}
breite_linien = [(C.FLAECHE_TEXT[f], [(100.0 * m / C.FELDER[f], p) for m, p in abstaende[f]], farbe)
                 for f, farbe in zip(C.FLAECHEN, (C.FARBE_EINBAHN, C.FARBE_LANG, C.FARBE_RECHTS))]
st.plotly_chart(build_breite(breite_linien, 100.0 * n / C.FELDER[flaeche]), width="stretch", key="breite_chart")
halte = [(z["n"], z["halt"], z["laeufe"]) for z in D.kurve("zwei|einbahn") if z["halt"]]
kind, text = verdikt_breite(abstaende, halte)
getattr(st, kind)(text)

st.subheader("🔬 Experiment 2: Darf ein voller Kreis weiterrücken?")
folge_flaeche, folge_ordnung = (flaeche, ordnung) if mit_folge else ("standard", "einbahn")
folge_n = D.naechstes_n(folge_flaeche, n if mit_folge else D.fahrzeuge("standard", anteil))
zeilen_zone = D.kurve(D.schluessel(folge_flaeche, folge_ordnung, "zone"))
zeilen_umlauf = D.kurve(D.schluessel(folge_flaeche, folge_ordnung, "umlauf"))
if not mit_folge:
    st.caption("Zweispurige Einbahnen fahren hier abgestimmt, und das setzt Umlauf voraus; Blockregelung ist dafür nicht gerechnet. Gezeigt ist deshalb "
               "die einspurige Standardfläche.")
st.caption("Blockregelung, %s: Läufe von %d, in denen sich Fahrzeuge festfahren." % (C.FLAECHE_TEXT[folge_flaeche], C.SEEDS))
st.plotly_chart(build_stillstand(zeilen_zone, folge_n), width="stretch", key="stillstand_chart")
kind, text = verdikt_folge(folge_flaeche, folge_ordnung, folge_n, next(z for z in zeilen_zone if z["n"] == folge_n), zeilen_zone,
                           next(z for z in zeilen_umlauf if z["n"] == folge_n))
getattr(st, kind)(text)
st.markdown(
    "Dass mit **Umlauf** nichts festfährt, ist hier keine Messung: Wo kein Feldpaar in beide Richtungen befahrbar ist, hat jeder Wartekreis "
    "mindestens drei Fahrzeuge, und der darf weiterrücken. Mit **Blockregelung** darf er es nicht."
)

st.subheader("🔬 Experiment 3: Liegt es am Einbahnmuster?")
st.caption("Wechselpunkt je Muster auf den einspurigen Flächen: die Fahrzeugzahl, ab der die Einbahn im Mittel vor den freien Gängen liegt. "
           "Bei „nur Zeilen“ bleiben die Spalten in beide Richtungen befahrbar, dort wird abgestimmt gefahren (bloßes Warten bliebe hängen).")
punkte = {}
for f in C.FLAECHEN_EINSPURIG:
    referenz = D.kurve(f + "|frei")
    punkte[f] = {m: D.wechselpunkt(D.kurve(f + {"standard": "|einbahn|umlauf", "ringe": "|ringe", "zeilen": "|zeilen"}[m]), referenz) for m in M.MUSTER}
st.plotly_chart(build_muster(punkte), width="stretch", key="muster_chart")
halte_zeilen = {f: (z["n"], z["halt"], z["laeufe"]) for f in C.FLAECHEN_EINSPURIG for z in D.kurve(f + "|zeilen")[-1:]}
kind, text = verdikt_muster(punkte, halte_zeilen)
getattr(st, kind)(text)
st.markdown(
    "| Muster | mittlerer Weg, Standardfläche | mittlerer Weg, lange Gänge |\n|---|---|---|\n| freie Gänge | %s | %s |\n%s"
    % (zahl(D.mittlerer_weg("standard", "frei")), zahl(D.mittlerer_weg("lang", "frei")),
       "\n".join("| %s | %s | %s |" % (M.MUSTER_TEXT[m], zahl(D.mittlerer_weg("standard", "einbahn", m)), zahl(D.mittlerer_weg("lang", "einbahn", m)))
                 for m in M.MUSTER))
)

st.markdown("---")

# --- Grenzen -------------------------------------------------------------------------------------------------------------------------------

st.subheader("🚧 Wo die Annahmen enden")
st.markdown(
    """
| Annahme | Was passiert, wenn sie verletzt ist | Wer setzt an |
|---|---|---|
| **Ein festes Einbahnmuster** | Geprüft sind abwechselnde Richtungen, Ringe und nur gerichtete Zeilen. Gewichtete oder gelernte Lenkung, die je Verkehrslage Richtungen und Wege verschiebt, ist hier nicht nachgebildet. | Forschung zu Guidance-Graphen und Verkehrslenkung |
| **Niemand plant voraus** | Die freien Gänge entscheiden je Takt. Wer Wege im Voraus reserviert, verhält sich anders. | `wege-reservieren-demo` |
| **Ein Takt ist ein Feld; alle fahren gleich schnell und pünktlich** | Kein Beschleunigen, Drehen, Laden oder Verspäten; in echten Anlagen kosten Kurven und Abbiegen Zeit. | `verzoegerte-fahrzeuge-demo` (Verspätungen) |
| **Ziele sind zufällig und gleichmäßig über die Fläche verteilt** | Häufig angefahrene Stellen (Übergabeplätze) sind hier nicht nachgebildet und nicht gemessen. | `fahrzeug-auftraege-demo` (Auftragsvergabe) |
| **Jedes benachbarte Feldpaar liegt auf einem einfachen Kreis aus mindestens drei Feldern** | Nur dann sagt PIBT zu, dass jedes Fahrzeug ankommt. Bei „nur Zeilen“ und bei der zweispurigen Einbahn gibt es am Rand Fahrten auf keinem Kreis; dort kommen Läufe ganz zum Stehen: bei der zweispurigen Einbahn einzelne, bei „nur Zeilen“ und viel Verkehr fast alle oder alle (beobachtet; dass dies die Ursache jedes Stillstands ist, ist nicht bewiesen). | `takt-vorrang-demo` |
| **Stillstand beim Warten heißt: ein Wartekreis** | In einem festen Ring mit zu wenig freien Plätzen ist es eine andere Sorte Verklemmung, und man verhindert sie durch Zusagen. | `verklemmung-verhindern-demo` |
| **Gleiche Fläche links und rechts** | Die freien Gänge und die Einbahn nutzen dieselbe Fläche; ein Layout, das für Einbahnen gebaut ist (etwa mit anderen Gängen), ist nicht untersucht. | – |
"""
)

st.markdown("---")

with st.expander("📐 Mathematische Formulierung"):
    # erklaerseite:lesehilfe:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/einbahn-gaenge-erklaert.json, nicht von Hand ändern)
    st.markdown(
        r"""
**Lesehilfe.** Gegeben sind eine Fläche, eine Verkehrsordnung, eine Zahl von Fahrzeugen und zufällige Ziele. Gesucht ist, wie viele Ziele die Fahrzeuge zusammen je Takt erreichen.

| Symbol | Bedeutung |
|---|---|
| $V$ | befahrbare Felder |
| $A \subseteq V \times V$ | erlaubte Fahrten (benachbarte Felder, in Fahrtrichtung) |
| $p_i(t)$, $z_i(t)$ | Feld und Ziel des Fahrzeugs $i$ in Takt $t$ |
| $d(v, z)$ | Zahl der Fahrten auf dem kürzesten erlaubten Weg von $v$ nach $z$ |
| $a(t)$ | Zahl der Fahrzeuge, die in Takt $t$ ihr Ziel erreichen |
| $D$ | erreichte Ziele je Takt |
| $N$ | Zahl der Fahrzeuge |

[Schritt für Schritt erklärt, mit Herleitung und Literatur](https://sebastianhanisch.net/einbahn-gaenge-erklaert.html#fachleute)
        """
    )
    # erklaerseite:lesehilfe:end
    st.markdown(
        r"""
**Lesehilfe.** Gegeben sind eine Fläche, eine Verkehrsordnung, eine Zahl von Fahrzeugen und zufällige Ziele. Gesucht ist, wie viele Ziele die
Fahrzeuge zusammen je Takt erreichen.

| Symbol | Bedeutung |
|---|---|
| $V$ | befahrbare Felder |
| $A \subseteq V \times V$ | erlaubte Fahrten (benachbarte Felder, in Fahrtrichtung) |
| $p_i(t)$, $z_i(t)$ | Feld und Ziel des Fahrzeugs $i$ in Takt $t$ |
| $d(v, z)$ | Zahl der Fahrten auf dem kürzesten erlaubten Weg von $v$ nach $z$ |
| $a(t)$ | Zahl der Fahrzeuge, die in Takt $t$ ihr Ziel erreichen |
| $D$ | erreichte Ziele je Takt |

**Fläche.** Ein gerichteter Graph $G = (V, A)$. Freie Gänge: $(u,v) \in A$ genau dann, wenn $(v,u) \in A$. Einbahn: Gang- und Spaltenrichtungen wechseln
sich ab. In jedem Fall ist $G$ stark zusammenhängend (jedes Feld ist von jedem erreichbar).

**Ein Takt.** $p_i(t+1) = p_i(t)$ oder $(p_i(t), p_i(t+1)) \in A$. Verboten sind $p_i(t+1) = p_j(t+1)$ und der Platztausch
$p_i(t+1) = p_j(t),\ p_j(t+1) = p_i(t)$ für $i \ne j$.

**Warten.** Gewünscht wird das erste Feld eines kürzesten Weges, also ein $v$ mit $(p_i, v) \in A$ und $d(v, z_i) = d(p_i, z_i) - 1$ (bei mehreren:
rechts, links, unten, oben). Wollen mehrere auf dasselbe Feld, geht bei Umlauf zuerst, wer in einem Kreis aus mindestens drei Fahrzeugen steht, sonst die
kleinste Nummer.

**Folgeregel.** Wartet $i_1$ auf $i_2$, $i_2$ auf $i_3$, …, $i_k$ auf $i_1$, so rückt der Kreis bei **Umlauf** mit $k \ge 3$ gemeinsam weiter, bei
**Blockregelung** nie. Ist jede Kante nur in einer Richtung befahrbar, gibt es keinen Kreis mit $k = 2$; mit Umlauf steht dann kein Kreis.

**Kennzahl.** $D = \frac{1}{600} \sum_{t=200}^{799} a(t)$.

**Wechselpunkt.** Sei $\Delta(N) = D_\text{Einbahn}(N) - D_\text{frei}(N)$ im Mittel über die Läufe. Er ist die Fahrzeugzahl, bei der $\Delta$ von
$\le 0$ nach $> 0$ wechselt, zwischen zwei gerechneten Punkten linear interpoliert.

**PIBT** (Priority Inheritance with Backtracking). Jedes Fahrzeug hat einen Vorrang (längste Zeit seit dem letzten Ziel zuerst). In jedem Takt wählt
jedes, in der Reihenfolge des Vorrangs, ein Feld nahe am Ziel; steht dort ein anderes, übernimmt dieses den Vorrang und wählt selbst (rekursiv); findet es
keins, probiert das erste das nächste Feld. Die Erklärung folgt in `takt-vorrang-demo`.

**Literatur.** K. Okumura, M. Machida, X. Défago, Y. Tamura: *Priority Inheritance with Backtracking for Iterative Multi-agent Path Finding*,
[arXiv:1901.11282](https://arxiv.org/abs/1901.11282) (früher auf der IJCAI 2019 vorgestellt). R. Stern u. a. (2019): *Multi-Agent Pathfinding: Definitions,
Variants, and Benchmarks*, [arXiv:1906.08291](https://arxiv.org/abs/1906.08291). Dass die Lenkung den Durchsatz stark beeinflusst, ist bekannt, etwa
Z. Chen, D. Harabor, J. Li, P. J. Stuckey: *Traffic Flow Optimisation for Lifelong Multi-Agent Path Finding*,
[arXiv:2308.11234](https://arxiv.org/abs/2308.11234).
        """
    )

st.markdown("---")
st.caption(
    "Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – "
    "Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). "
    "Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html)."
)
