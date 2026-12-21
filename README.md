# Einbahnen: Layout statt Absprache?

**[→ Demo live ausprobieren](https://sebastianhanisch-einbahn-gaenge-demo.streamlit.app/)**

Zweites Stück der Linie „Viele Fahrzeuge, eine Fläche“ (nach `jeder-fuer-sich-demo`). Dieselbe Fläche mit Gängen, aber jedes Gangstück nur in eine Richtung
befahrbar und in einspurigen Gängen mit bloßem Warten gefahren, gegen freie Gänge mit abgestimmtem Fahren (PIBT). Ausgedachtes Modell, keine Betriebsdaten.

## Kernfrage

In einspurigen Gängen schaffen Einbahnen Frontalbegegnungen ab und verlängern dafür die Wege. Ob sich das lohnt, hängt unter anderem an der Belegung, an
der Breite der Gänge, am Einbahnmuster und daran, ob ein voller Kreis wartender Fahrzeuge gemeinsam weiterrücken darf.

## Modell

* **Flächen:** Standardfläche 26 × 16 Felder (216 befahrbar), längere Gänge 25 × 13 Felder (136 befahrbar), zweispurig 32 × 22 Felder (504 befahrbar).
* **Takt:** Alle Fahrzeuge entscheiden gleichzeitig, jedes fährt höchstens ein Feld, keine zwei stehen auf demselben, kein Platztausch. Am Ziel gibt es sofort
  ein neues (zufällig, je Fahrzeug eine eigene Folge, für beide Seiten gleich).
* **Einbahn:** Zeilen- und Spaltengänge wechseln sich in ihrer Richtung ab. Bei zwei Spuren je Gang fahren beide Spuren in dieselbe Richtung und dürfen die Spur
  wechseln. **Rechtsverkehr** (nur zweispurig): je Gang eine Spur je Richtung, die Kreuzungen werden Kreisverkehre.
* **Verfahren:** freie Gänge und die zweispurige Einbahn mit PIBT, einspurige Einbahn (außer beim Muster „nur Zeilen“, das mit PIBT fährt) und Rechtsverkehr mit Warten (kürzester Weg, bei besetztem Feld stehen).
* **Folgeregel:** **Umlauf** (ein geschlossener Kreis aus mindestens drei Fahrzeugen rückt gemeinsam weiter) oder **Blockregelung** (er darf es nicht).
* **Kennzahl:** erreichte Ziele je Takt, alle Fahrzeuge zusammen, in den Takten 200 bis 799 eines Laufs über 800 Takte.

## Befunde (gemessen, keine Behauptungen)

Alle Zahlen dieses Abschnitts: Mittel über 20 Läufe (Zufalls-Seeds 31100 bis 31119), 800 Takte, gezählt ab Takt 200, Umlauf, falls nichts anderes dasteht.
Sie stehen in `data/kurven.json` oder folgen aus den Karten (mittlere Wege) und werden in `tests/test_claims.py` nachgerechnet.

| Frage | Befund |
|---|---|
| Lohnt die einspurige Einbahn bei wenig Verkehr? | Nein: Bei 4 Fahrzeugen erreicht sie auf der Standardfläche 32 % weniger Ziele als die freien Gänge, auf den längeren Gängen 44 % weniger. |
| Und bei viel Verkehr? | Mit abwechselnden Richtungen: ja. Bei 80 Fahrzeugen (37 % belegt) auf der Standardfläche 56 % mehr, bei 52 Fahrzeugen auf den längeren Gängen 63 % mehr. |
| Ab wann? | In den gerechneten Fahrzeugzahlen wechselt die Führung je Fläche genau einmal: bei etwa 35 Fahrzeugen (16 % belegt, Standardfläche) und etwa 26 (19 %, längere Gänge). |
| Zwei Spuren je Gang? | Von 8 bis 160 Fahrzeugen liegt die Einbahn im Mittel hinter den freien Gängen (9 bis 29 % weniger; ohne die stehen gebliebenen Läufe 5 bis 29 %). Bei 192 (38 % belegt) liegt sie 1 % davor, in 16 von 20 Läufen: praktisch gleichauf. |
| Rechtsverkehr zweispurig? | Er liegt nur bei 128 Fahrzeugen vor den freien Gängen (um 1,6 %), bei 192 um 34 % dahinter. |
| Entscheidet die Folgeregel? | Mit Blockregelung fahren sich auf der Standardfläche bei 48 Fahrzeugen 1 von 20 Läufen fest, bei 72 Fahrzeugen 18 von 20, bei 80 alle 20; im Rechtsverkehr zweispurig ab 48 Fahrzeugen alle 20. |
| Liegt es am Muster? | Ringe um die Regalblöcke verschieben den Wechselpunkt um rund 5 und 4 Fahrzeuge (Standardfläche 40 statt 35, längere Gänge 22 statt 26). Das Muster „nur Zeilen“ liegt mit abgestimmtem Fahren bei keiner gerechneten Fahrzeugzahl vor den freien Gängen; auf dieser Karte kommt das abgestimmte Fahren oft zum Stehen, was bei viel Verkehr das Ergebnis prägt. |
| Wie viel länger sind die Wege? | Mittlerer Weg über alle Feldpaare: Standardfläche 14,8 Felder frei, 22,9 als Einbahn; längere Gänge 14,1 und 27,0; zweispurig 18,7 und 26,9 (Rechtsverkehr 23,0). |

Dass mit Umlauf beim Warten nichts festfährt, wo kein Feldpaar in beide Richtungen befahrbar ist, ist keine Messung: Jeder Wartekreis hat dort mindestens drei
Fahrzeuge und darf weiterrücken.

## Befunde und Korrekturen gegenüber dem Plan

Die Hypothesen standen vor dem ersten Lauf fest (mit Schwellen), Ergebnis:

* **Ein Wechselpunkt je einspuriger Fläche, zwischen 10 % und 25 % Belegung:** bestätigt (16 % und 19 %).
* **„Mit zwei Spuren liegt die Einbahn nie vor den freien Gängen“:** widerlegt. Bei 192 Fahrzeugen liegt sie 1 % davor (eine Vormessung mit anderen Zufalls-Seeds,
  die nicht Teil dieser Demo ist, sah sie dort dahinter, weil einer ihrer 10 Läufe weit zurückfiel). Die Aussage der App ist deshalb: zurück von 8 bis 160 Fahrzeugen, bei 192 praktisch gleichauf.
* **„Andere Einbahnmuster verschieben den Wechselpunkt um weniger als 8 Fahrzeuge“:** für Ringe bestätigt (rund 5), für nur gerichtete Zeilen widerlegt
  (bei keiner gerechneten Fahrzeugzahl vorn).
* **Blockregelung:** auf der Standardfläche bestätigt (bis 48 Fahrzeuge höchstens 1 Lauf von 20, bei 80 alle). Im Rechtsverkehr zweispurig knapp widerlegt:
  bei 32 Fahrzeugen stehen 17 von 20 Läufen, gefordert waren 18.
* **Nicht im Plan:** Das abgestimmte Fahren (PIBT) kommt auf diesen Karten bis zum Ende zum Stehen: auf der zweispurigen Einbahn bei 96 Fahrzeugen in 2 von
  20 Läufen und bei 160 in 1 von 20 (das drückt dort ihr Mittel), beim Muster „nur Zeilen“ auf der Standardfläche bei 48 Fahrzeugen in 18 von 20 und bei 80 in
  allen 20, auf den längeren Gängen ab 32 Fahrzeugen in allen 20 (siehe „Ehrliche Grenzen“).

## Ehrliche Grenzen

* **PIBT ohne Zusage auf diesen Karten:** Die Autoren sagen zu, dass jeder ankommt, wenn jedes benachbarte Feldpaar auf einem einfachen Kreis (mindestens
  drei Felder) liegt (Abstract von arXiv:1901.11282). Bei „nur Zeilen“ (12 bzw. 16 Fahrten auf keinem Kreis) und bei der zweispurigen Einbahn (12 Fahrten am Rand) ist das nicht erfüllt, und dort
  steht in Läufen bis zum Ende alles. Freie Gänge, einspurige Einbahn und Rechtsverkehr erfüllen es. Dass dies die Ursache jedes Stillstands ist, ist nicht
  bewiesen.
* **Stillstand** ist beim Warten ein bewiesener Wartekreis; beim abgestimmten Fahren wird nur beobachtet, dass bis zum Ende kein Fahrzeug mehr fährt
  (mindestens 100 Takte).
* Taktmodell ohne Drehen, Beschleunigen, Laden und Entladen; gleichverteilte zufällige Ziele; zwei Flächen mit Gängen der Breite 1 und eine der Breite 2.
* Einbahnmuster sind fest und nicht optimiert. Die Vorfahrt an gleichen Zielfeldern und die Ränder der zweispurigen Fläche sind eigene Wahlen.

## Orakel und Tests

`python -m pytest tests -q` (189 Tests). Der unabhängige Rechenweg in `tests/test_oracle_einbahn_gaenge.py`: Karten aus eigenen Fahrregeln (Ringe als
Vereinigung gerichteter Blockumrundungen), Entfernungen und starker Zusammenhang mit networkx, eigene SplitMix64-Fassung, Bewegung beim Warten als größter
(Umlauf) bzw. kleinster (Blockregelung) Fixpunkt, Takt für Takt gleich den Läufen des Kerns und gleich einzelnen Zellen von `data/kurven.json`; der Mini-Ring mit
vier Feldern von Hand. `tools/vorrechnen.py --check` rechnet die ganze Datei neu (nicht Teil der Testsuite).

## Dateistruktur

| Datei | Inhalt |
|---|---|
| `app.py` | Streamlit-App |
| `agv_*.py`, `agv_draufsicht.html`, `ANIMATION.md` | gemeinsamer Rechenkern der Linie, unverändert kopiert (Prüfsummen in `tests/test_kern_kopie.py`) |
| `ein_constants.py`, `ein_presets.py`, `ein_layout.py` | Regler, Presets, Permalink, fester Kopf |
| `ein_muster.py` | Flächen und Einbahnmuster |
| `ein_live.py`, `ein_daten.py`, `ein_evaluation.py` | Läufe, vorgerechnete Zeilen, Verdikte |
| `ein_visualization.py`, `ein_pdf_export.py` | Diagramme, PDF |
| `tools/vorrechnen.py`, `data/kurven.json` | Vorrechnung |

## Bewusst nicht enthalten

* Gewichtete oder gelernte Lenkung (Guidance Graphs, Verkehrsflussoptimierung), die Wege je Verkehrslage anpasst.
* Vorausplanen mit Reservierungen: `wege-reservieren-demo`. Die Regel PIBT selbst: `takt-vorrang-demo`.
* Zusagen auf einem festen Ring gegen Verklemmung: `verklemmung-verhindern-demo`; dort ist die Route fest und die Wegewahl kommt nicht vor.
* Verspätungen: `verzoegerte-fahrzeuge-demo`; Auftragsvergabe: `fahrzeug-auftraege-demo`.
* Ein für die Einbahn anders gebautes Layout (etwa mehr oder breitere Gänge) wurde nicht untersucht.

## Literatur

* K. Okumura, M. Machida, X. Défago, Y. Tamura: *Priority Inheritance with Backtracking for Iterative Multi-agent Path Finding*, arXiv:1901.11282 (laut
  Abstract-Seite auf der IJCAI 2019 vorgestellt). Gelesen ist nur die Abstract-Seite.
* R. Stern u. a. (2019): *Multi-Agent Pathfinding: Definitions, Variants, and Benchmarks*, arXiv:1906.08291. Gelesen ist nur die Abstract-Seite.
* Z. Chen, D. Harabor, J. Li, P. J. Stuckey: *Traffic Flow Optimisation for Lifelong Multi-Agent Path Finding*, arXiv:2308.11234 (laut Abstract-Seite zur AAAI 2024
  angenommen). Gelesen ist nur die Abstract-Seite; Vergleiche mit deren Zahlen wurden nicht angestellt.

## Lokal ausführen

```
pip install -r requirements.txt
streamlit run app.py
```

Gebaut mit Streamlit, Plotly und fpdf2.

---

Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html).
