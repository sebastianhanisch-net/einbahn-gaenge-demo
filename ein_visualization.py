"""Plotly-Abbildungen. Alle Achsen sind gesperrt (fixedrange), damit Touch-Geräte beim Scrollen nicht am Diagramm hängen bleiben."""

import plotly.graph_objects as go

import ein_constants as C


def lock_axes(fig):
    fig.update_xaxes(fixedrange=True)
    fig.update_yaxes(fixedrange=True)
    return fig


def _base(fig, height=360):
    fig.update_layout(height=height, margin=dict(l=10, r=10, t=30, b=10), legend=dict(orientation="h", y=-0.25), plot_bgcolor="rgba(0,0,0,0)")
    return lock_axes(fig)


def _marke(fig, x, text, position="top"):
    fig.add_vline(x=x, line=dict(color="rgba(128,128,128,0.7)", width=1, dash="dot"), annotation_text=text, annotation_position=position)


def _linie(fig, zeilen, name, farbe, dash=None):
    """Kurve Ziele je Takt gegen Fahrzeuge; offene Kreise: in mindestens einem Lauf fährt sich etwas fest oder alles steht."""
    fig.add_trace(go.Scatter(
        x=[z["n"] for z in zeilen], y=[z["durchsatz"] for z in zeilen], mode="lines+markers", name=name, line=dict(color=farbe, width=3, dash=dash),
        marker=dict(size=9, symbol=["circle" if z["stillstand"] == 0 and z["halt"] == 0 else "circle-open" for z in zeilen]),
        customdata=[[max(z["stillstand"], z["halt"]), z["laeufe"]] for z in zeilen],
        hovertemplate="%{x} Fahrzeuge: %{y:.3f} Ziele je Takt, festgefahren in %{customdata[0]} von %{customdata[1]} Läufen<extra></extra>"))


def build_kurve(linien, n_jetzt, punkt=None):
    """linien: [(Name, Zeilen, Farbe, Strichart)]; punkt: Wechselpunkt der rechten Seite in Fahrzeugen (oder None)."""
    fig = go.Figure()
    for name, zeilen, farbe, dash in linien:
        _linie(fig, zeilen, name, farbe, dash)
    _marke(fig, n_jetzt, "eingestellt")
    if punkt is not None:
        _marke(fig, punkt, "Wechselpunkt", "bottom right")
    fig.update_xaxes(title_text="Fahrzeuge")
    fig.update_yaxes(title_text="Ziele je Takt", rangemode="tozero")
    return _base(fig)


def build_breite(linien, anteil_jetzt):
    """linien: [(Name, [(Belegung in %, Abstand in %)], Farbe)]; die Nulllinie ist der Gleichstand mit den freien Gängen."""
    fig = go.Figure()
    for name, punkte, farbe in linien:
        fig.add_trace(go.Scatter(x=[p[0] for p in punkte], y=[p[1] for p in punkte], mode="lines+markers", name=name, line=dict(color=farbe, width=3),
                                 hovertemplate="%{x:.0f} % belegt: %{y:+.0f} % gegenüber freien Gängen<extra></extra>"))
    fig.add_hline(y=0, line=dict(color="rgba(128,128,128,0.9)", width=2))
    _marke(fig, anteil_jetzt, "eingestellt")
    fig.update_xaxes(title_text="Belegung (% der befahrbaren Felder)")
    fig.update_yaxes(title_text="Einbahn gegen freie Gänge (%)")
    return _base(fig, 380)


def build_stillstand(zeilen, n_jetzt):
    """Zahl der festgefahrenen Läufe je Fahrzeugzahl (Blockregelung)."""
    fig = go.Figure(go.Bar(x=[str(z["n"]) for z in zeilen], y=[z["stillstand"] for z in zeilen], name="Blockregelung",
                           marker_color=[C.FARBE_ZONE if z["n"] == n_jetzt else "rgba(224,138,0,0.45)" for z in zeilen],
                           customdata=[[z["laeufe"]] for z in zeilen],
                           hovertemplate="%{x} Fahrzeuge: festgefahren in %{y} von %{customdata[0]} Läufen<extra></extra>"))
    fig.update_xaxes(title_text="Fahrzeuge", type="category")
    fig.update_yaxes(title_text="festgefahrene Läufe", range=[0, zeilen[0]["laeufe"] * 1.05])
    return _base(fig, 320)


def build_muster(punkte):
    """Gruppierte Balken: Wechselpunkt (Fahrzeuge) je Muster und Fläche. punkte wie in verdikt_muster."""
    namen = {"standard": "Zeilen und Spalten", "ringe": "Ringe", "zeilen": "nur Zeilen"}
    flaechen = {"standard": "Standardfläche", "lang": "lange Gänge"}
    farben = {"standard": C.FARBE_EINBAHN, "lang": C.FARBE_LANG}
    fig = go.Figure()
    for flaeche, je in punkte.items():
        fig.add_trace(go.Bar(x=[namen[m] for m in namen], y=[je[m] for m in namen], name=flaechen[flaeche], marker_color=farben[flaeche],
                             hovertemplate="%{x}: Wechsel bei etwa %{y:.0f} Fahrzeugen<extra></extra>"))
    fig.update_layout(barmode="group")
    fig.update_yaxes(title_text="Wechselpunkt (Fahrzeuge)", rangemode="tozero")
    return _base(fig, 320)
