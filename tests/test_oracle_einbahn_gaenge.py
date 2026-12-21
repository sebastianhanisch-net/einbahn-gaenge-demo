"""Orakel: ein zweiter, getrennt geschriebener Rechenweg gegen den Rechenkern, die Muster und die vorgerechneten Zahlen.

Nichts hier benutzt die Regeln des Kerns: die Karten entstehen aus eigenen Fahrregeln (Ringe als Vereinigung gerichteter Blockumrundungen), die Entfernungen
aus networkx, der Zufall aus einer eigenen SplitMix64-Fassung und die Bewegung beim Warten als Fixpunkt (bei Umlauf der größte, bei Blockregelung der
kleinste) statt als Kettenauflösung."""

import networkx as nx
import pytest

import ein_constants as C
import ein_daten as D
import ein_muster as M
from agv_bewegung import ausfuehren
from agv_karte import karte_aus_regel
from agv_verfahren import lauf

M64 = 2**64 - 1
RICHTUNGEN = ((1, 0), (-1, 0), (0, 1), (0, -1))                         # rechts, links, unten, oben
LAGE = {"standard": (26, 16, 3, 5, 1), "lang": (25, 13, 4, 8, 1), "zwei": (32, 22, 4, 6, 2)}


class Splitmix:
    def __init__(self, seed):
        self.zustand = seed % (M64 + 1)

    def zahl(self):
        self.zustand = (self.zustand + 0x9E3779B97F4A7C15) % (M64 + 1)
        z = self.zustand
        z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) % (M64 + 1)
        z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) % (M64 + 1)
        return z ^ (z >> 31)


def test_splitmix_hat_die_veroeffentlichten_ersten_werte():
    r = Splitmix(0)
    assert [r.zahl() for _ in range(3)] == [0xE220A8397B1DCDAF, 0x6E789E6AA1B965F4, 0x06C45D188009454F]


# ---------------------------------------------------------------- Karten aus eigenen Regeln
def _felder(flaeche):
    b, h, dz, ds, breite = LAGE[flaeche]
    return [(x, y) for y in range(h) for x in range(b) if y % dz < breite or x % ds < breite]


def _kanten_standard(flaeche, ordnung):
    """Gerichtete Kanten als Menge von (Feld, Feld) in Koordinaten."""
    b, h, dz, ds, breite = LAGE[flaeche]
    frei = set(_felder(flaeche))
    kanten = set()
    for x, y in frei:
        zeile, spalte = y % dz < breite, x % ds < breite
        for dx, dy in RICHTUNGEN:
            ziel = (x + dx, y + dy)
            if ziel not in frei:
                continue
            ok = True
            if ordnung == "einbahn" and breite == 1:
                ok = dx == (1 if (y // dz) % 2 == 0 else -1) if dy == 0 else dy == (-1 if (x // ds) % 2 == 0 else 1)
            elif ordnung == "einbahn":                                  # zwei Spuren: beide gleich gerichtet, quer (Spurwechsel) in beide Richtungen
                if dy == 0 and zeile:
                    ok = dx == (1 if (y // dz) % 2 == 0 else -1)
                elif dy != 0 and spalte and not (zeile and dy == (1 if y % dz == 0 else -1)):
                    ok = dy == (-1 if (x // ds) % 2 == 0 else 1)
            elif ordnung == "rechts":                                   # je Gang eine Spur je Richtung
                if dy == 0:
                    ok = zeile and dx == (-1 if y % dz == 0 else 1)
                else:
                    ok = spalte and dy == (1 if x % ds == 0 else -1)
            if ok:
                kanten.add(((x, y), ziel))
    return kanten


def _ringe(flaeche):
    """Jeder Block als gerichteter Ring, gerade Blöcke im Uhrzeigersinn (oben nach rechts, rechts nach unten), die Nachbarn dagegen."""
    b, h, dz, ds, _ = LAGE[flaeche]
    kanten = set()
    for spalte_block, x0 in enumerate(range(0, b - 1, ds)):
        for zeile_block, y0 in enumerate(range(0, h - 1, dz)):
            oben = [(x, y0) for x in range(x0, x0 + ds + 1)]
            rechts = [(x0 + ds, y) for y in range(y0, y0 + dz + 1)]
            unten = [(x, y0 + dz) for x in range(x0 + ds, x0 - 1, -1)]
            links = [(x0, y) for y in range(y0 + dz, y0 - 1, -1)]
            runde = oben + rechts[1:] + unten[1:] + links[1:]
            if (spalte_block + zeile_block) % 2:
                runde = runde[::-1]
            kanten |= set(zip(runde, runde[1:]))
    return kanten


def _als_menge(karte):
    return {(karte.zellen[a], karte.zellen[c]) for a in range(karte.m) for c in karte.nach[a]}


@pytest.mark.parametrize("flaeche,ordnung", [("standard", "frei"), ("standard", "einbahn"), ("lang", "frei"), ("lang", "einbahn"), ("zwei", "frei"),
                                             ("zwei", "einbahn"), ("zwei", "rechts")])
def test_karten_stimmen_mit_den_eigenen_regeln_ueberein(flaeche, ordnung):
    karte = M.karte(flaeche, ordnung)
    assert list(karte.zellen) == _felder(flaeche) and karte.m == C.FELDER[flaeche]
    assert _als_menge(karte) == _kanten_standard(flaeche, ordnung)


@pytest.mark.parametrize("flaeche", C.FLAECHEN_EINSPURIG)
def test_ringe_sind_die_vereinigung_gerichteter_blockumrundungen(flaeche):
    assert _als_menge(M.karte(flaeche, "einbahn", "ringe")) == _ringe(flaeche)


@pytest.mark.parametrize("flaeche", C.FLAECHEN_EINSPURIG)
def test_nur_zeilen_laesst_spalten_in_beide_richtungen(flaeche):
    b, h, dz, ds, _ = LAGE[flaeche]
    kanten = _als_menge(M.karte(flaeche, "einbahn", "zeilen"))
    for (a, c) in _kanten_standard(flaeche, "frei"):
        if a[0] == c[0]:
            assert (a, c) in kanten                                  # Spalten: beide Richtungen
        else:
            assert ((a, c) in kanten) == (c[0] - a[0] == (1 if (a[1] // dz) % 2 == 0 else -1))


@pytest.mark.parametrize("flaeche,ordnung,muster", [("standard", "einbahn", "standard"), ("standard", "einbahn", "ringe"), ("standard", "einbahn", "zeilen"),
                                                    ("lang", "einbahn", "ringe"), ("zwei", "einbahn", "standard"), ("zwei", "rechts", "standard")])
def test_karte_ist_stark_zusammenhaengend_und_entfernungen_stimmen_mit_networkx(flaeche, ordnung, muster):
    karte = M.karte(flaeche, ordnung, muster)
    g = nx.DiGraph([(a, c) for a in range(karte.m) for c in karte.nach[a]])
    assert g.number_of_nodes() == karte.m and nx.is_strongly_connected(g)
    for ziel in range(0, karte.m, 17):
        erwartet = nx.single_source_shortest_path_length(g.reverse(copy=False), ziel)
        assert karte.dist(ziel) == [erwartet[a] for a in range(karte.m)]


def test_mittlerer_weg_stimmt_mit_networkx():
    karte = M.karte("lang", "einbahn")
    g = nx.DiGraph([(a, c) for a in range(karte.m) for c in karte.nach[a]])
    wege = [d for _, je in nx.all_pairs_shortest_path_length(g) for d in je.values()]
    assert len(wege) == karte.m**2
    assert D.mittlerer_weg("lang", "einbahn") == pytest.approx(sum(wege) / (karte.m * (karte.m - 1)), rel=1e-12)


def test_einbahn_verlaengert_die_wege():
    for flaeche in C.FLAECHEN:
        assert D.mittlerer_weg(flaeche, "einbahn") > D.mittlerer_weg(flaeche, "frei")


# ---------------------------------------------------------------- Bewegung: Mini-Ring von Hand
def test_mini_ring_rueckt_beim_umlauf_und_steht_bei_blockregelung():
    """Vier Felder im Quadrat als gerichteter Ring, alle belegt: 0 -> 1 -> 2 -> 3 -> 0."""
    ring = karte_aus_regel(2, 2, [(0, 0), (1, 0), (0, 1), (1, 1)],
                           lambda x, y, dx, dy: (x, y, dx, dy) in {(0, 0, 1, 0), (1, 0, 0, 1), (1, 1, -1, 0), (0, 1, 0, -1)})
    pos = [ring.zelle(0, 0), ring.zelle(1, 0), ring.zelle(1, 1), ring.zelle(0, 1)]
    wunsch = pos[1:] + pos[:1]
    assert ausfuehren(pos, wunsch, umlauf=True) == wunsch
    assert ausfuehren(pos, wunsch, umlauf=False) == pos


def test_kreis_geht_vor_einfahrendem_mit_kleinerer_nummer():
    pos, wunsch = [9, 0, 1, 2, 3], [1, 1, 2, 3, 0]
    assert ausfuehren(pos, wunsch, True) == [9, 1, 2, 3, 0]
    assert ausfuehren(pos, wunsch, False) == pos


# ---------------------------------------------------------------- Warten: eigene Simulation
def _eigene_simulation(karte, n, seed, schritte, warm, umlauf):
    """Kürzester Weg und Warten; Bewegung als Fixpunkt. Liefert (Positionen je Takt, erreicht nach warm, erreicht gesamt, Stillstandstakt)."""
    m = karte.m
    g = nx.DiGraph([(a, c) for a in range(m) for c in karte.nach[a]])
    dist = {z: nx.single_source_shortest_path_length(g.reverse(copy=False), z) for z in range(m)}
    start = Splitmix(seed)
    felder = list(range(m))
    for i in range(m - 1, 0, -1):
        j = start.zahl() % (i + 1)
        felder[i], felder[j] = felder[j], felder[i]
    pos = felder[:n]
    folgen = [Splitmix(seed * 1000003 + i) for i in range(n)]

    def neues_ziel(i):
        z = pos[i]
        while z == pos[i]:
            z = folgen[i].zahl() % m
        return z

    ziele = [neues_ziel(i) for i in range(n)]
    verlauf, erreicht, gesamt, stillstand = [list(pos)], 0, 0, None
    for t in range(schritte):
        wunsch = [next(c for c in karte.nach[pos[i]] if dist[ziele[i]][c] == dist[ziele[i]][pos[i]] - 1) for i in range(n)]
        belegt = {p: i for i, p in enumerate(pos)}
        warte_auf = nx.DiGraph([(i, belegt[wunsch[i]]) for i in range(n) if wunsch[i] in belegt])
        kreise = [list(k) for k in nx.simple_cycles(warte_auf)]
        if stillstand is None and any(len(k) == 2 or not umlauf for k in kreise):
            stillstand = t
        vorrang = {i for k in kreise if len(k) >= 3 for i in k} if umlauf else set()
        sieger = {}
        for i in sorted(range(n), key=lambda i: (i not in vorrang, i)):
            sieger.setdefault(wunsch[i], i)
        bewerber = set(sieger.values())
        if umlauf:                                                    # größter Fixpunkt: wer nicht nachrücken kann, fällt heraus
            zieht = set(bewerber)
            while True:
                raus = {i for i in zieht if wunsch[i] in belegt and belegt[wunsch[i]] not in zieht}
                if not raus:
                    break
                zieht -= raus
        else:                                                         # kleinster Fixpunkt: nur wer in ein freies oder frei werdendes Feld fährt
            zieht = set()
            while True:
                neu = {i for i in bewerber - zieht if wunsch[i] not in belegt or belegt[wunsch[i]] in zieht}
                if not neu:
                    break
                zieht |= neu
        pos = [wunsch[i] if i in zieht else pos[i] for i in range(n)]
        assert len(set(pos)) == n
        verlauf.append(list(pos))
        for i in range(n):
            if pos[i] == ziele[i]:
                gesamt += 1
                erreicht += t >= warm
                ziele[i] = neues_ziel(i)
    return verlauf, erreicht, gesamt, stillstand


FAELLE = [("standard", "einbahn", "standard", 10, "umlauf", 5), ("standard", "einbahn", "standard", 70, "umlauf", 6),
          ("standard", "einbahn", "standard", 80, "zone", 31100), ("standard", "einbahn", "standard", 64, "zone", 31103),
          ("standard", "einbahn", "ringe", 40, "umlauf", 8), ("lang", "einbahn", "standard", 45, "zone", 31101), ("zwei", "rechts", "standard", 60, "umlauf", 3),
          ("zwei", "rechts", "standard", 60, "zone", 31100)]


@pytest.mark.parametrize("flaeche,ordnung,muster,n,folge,seed", FAELLE)
def test_warten_takt_fuer_takt_gleich_der_eigenen_simulation(flaeche, ordnung, muster, n, folge, seed):
    karte = M.karte(flaeche, ordnung, muster)
    e = lauf(karte, "warten", n, seed, 260, 100, folge=folge, spur=True)
    verlauf, erreicht, gesamt, stillstand = _eigene_simulation(karte, n, seed, 260, 100, folge == "umlauf")
    assert e.spur["pos"] == verlauf
    assert (e.erreicht, e.erreicht_gesamt, e.stillstand) == (erreicht, gesamt, stillstand)


@pytest.mark.parametrize("key,n,seed", [("standard|einbahn|umlauf", 48, 31100), ("standard|einbahn|zone", 80, 31105), ("standard|ringe", 32, 31110),
                                        ("lang|einbahn|umlauf", 24, 31119), ("zwei|rechts|umlauf", 32, 31102)])
def test_vorgerechnete_zellen_mit_dem_eigenen_rechenweg(key, n, seed):
    v = D.VARIANTEN[key]
    karte = M.karte(v.flaeche, v.ordnung, v.muster)
    _, erreicht, gesamt, stillstand = _eigene_simulation(karte, n, seed, C.SCHRITTE, C.WARM, v.folge == "umlauf")
    assert D.zelle(key, n)[seed - C.SEED_AB][:3] == [erreicht, gesamt, -1 if stillstand is None else stillstand]


# ---------------------------------------------------------------- Takte nachprüfen
def _pruefe_spur(karte, kanten, spur, umlauf=True):
    for alt, neu in zip(spur["pos"], spur["pos"][1:]):
        assert len(set(neu)) == len(neu)
        belegt = {p: i for i, p in enumerate(alt)}
        for i, (a, b) in enumerate(zip(alt, neu)):
            if a != b:
                assert (karte.zellen[a], karte.zellen[b]) in kanten, "gegen die erlaubte Richtung"
                j = belegt.get(b)
                assert j is None or neu[j] != a, "Platztausch"
        if not umlauf:
            g = nx.DiGraph([(i, belegt[b]) for i, (a, b) in enumerate(zip(alt, neu)) if a != b and b in belegt])
            assert nx.is_directed_acyclic_graph(g), "Kreis trotz Blockregelung"


@pytest.mark.parametrize("flaeche,ordnung,n", [("standard", "frei", 60), ("zwei", "frei", 120), ("zwei", "einbahn", 120)])
def test_abgestimmtes_fahren_haelt_die_regeln_in_jedem_takt(flaeche, ordnung, n):
    karte = M.karte(flaeche, ordnung)
    e = lauf(karte, "pibt", n, 4, 200, 50, spur=True)
    _pruefe_spur(karte, _kanten_standard(flaeche, ordnung), e.spur)


@pytest.mark.parametrize("folge", C.FOLGEN)
def test_warten_auf_dem_rechtsverkehr_haelt_die_regeln_in_jedem_takt(folge):
    karte = M.karte("zwei", "rechts")
    e = lauf(karte, "warten", 80, 4, 200, 50, folge=folge, spur=True)
    _pruefe_spur(karte, _kanten_standard("zwei", "rechts"), e.spur, folge == "umlauf")


@pytest.mark.parametrize("flaeche,ordnung,muster", [("standard", "einbahn", "standard"), ("standard", "einbahn", "ringe"), ("lang", "einbahn", "standard"),
                                                    ("zwei", "rechts", "standard")])
def test_ohne_gegenverkehr_kann_beim_umlauf_nichts_festfahren(flaeche, ordnung, muster):
    """Kein Feldpaar ist in beide Richtungen befahrbar: jeder Wartekreis hat mindestens drei Fahrzeuge und rückt."""
    karte = M.karte(flaeche, ordnung, muster)
    g = nx.DiGraph([(a, c) for a in range(karte.m) for c in karte.nach[a]])
    assert not any(g.has_edge(c, a) for a, c in g.edges)
    e = lauf(karte, "warten", karte.m * 38 // 100, 9, 400, 100)
    assert e.stillstand is None and e.fest == ()
