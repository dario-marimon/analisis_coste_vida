"""Genera las dos visualizaciones del apartado 6 a partir del almacén MySQL.

1. mapa_comunidades: poder adquisitivo y sobrecoste por hogar 2019-2025 por comunidad.
2. evolucion_precios: IPC mensual por grupo de gasto (media de 2019 = 100), por territorio.

Uso (desde la raíz del repo, con MySQL levantado y cargado por el ETL):
    .venv/bin/python visualizations/generar_visualizaciones.py
"""

import json
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
from sqlalchemy import create_engine

RAIZ = Path(__file__).resolve().parents[1]
SALIDA = RAIZ / "visualizations"
GEOJSON = RAIZ / "data" / "raw" / "gisco" / "NUTS_RG_10M_2024_4326_LEVL_2.geojson"
INICIO, FIN = 2019, 2025

NOMBRES_CORTOS = {
    "00": "Índice general",
    "01": "Alimentos y bebidas",
    "02": "Alcohol y tabaco",
    "03": "Vestido y calzado",
    "04": "Vivienda y suministros",
    "05": "Muebles y hogar",
    "06": "Sanidad",
    "07": "Transporte",
    "08": "Información y comunicaciones",
    "09": "Ocio y cultura",
    "10": "Educación",
    "11": "Restaurantes y alojamiento",
    "12": "Seguros y servicios financieros",
    "13": "Cuidado personal y otros",
}


def conectar():
    env = {}
    for linea in open(RAIZ / "warehouse" / ".env", encoding="utf-8"):
        if "=" in linea and not linea.startswith("#"):
            clave, valor = linea.strip().split("=", 1)
            env[clave] = valor
    url = (f"mysql+pymysql://{env['MYSQL_USER']}:{env['MYSQL_PASSWORD']}"
           f"@localhost:3306/{env['MYSQL_DATABASE']}?charset=utf8mb4")
    return create_engine(url)


def calcular_comunidades(motor):
    precios = pd.read_sql(f"""
        SELECT p.id_territorio, g.cod_grupo, d.anio, AVG(p.indice) AS indice
        FROM hecho_precios p
        JOIN dim_tiempo d ON d.id_tiempo = p.id_tiempo
        JOIN dim_grupo_gasto g ON g.id_grupo = p.id_grupo
        WHERE d.anio IN ({INICIO}, {FIN})
        GROUP BY p.id_territorio, g.cod_grupo, d.anio""", motor)
    precios = precios.pivot_table(index=["id_territorio", "cod_grupo"], columns="anio", values="indice")
    var_precios = (precios[FIN] / precios[INICIO] - 1).rename("var_precio").reset_index()

    salarios = pd.read_sql(f"""
        SELECT c.id_territorio, d.anio, AVG(c.coste_salarial_total) AS salario
        FROM hecho_coste_laboral c
        JOIN dim_tiempo d ON d.id_tiempo = c.id_tiempo
        JOIN dim_sector s ON s.id_sector = c.id_sector
        WHERE s.cod_sector = 'B_S' AND d.anio IN ({INICIO}, {FIN})
        GROUP BY c.id_territorio, d.anio""", motor)
    salarios = salarios.pivot(index="id_territorio", columns="anio", values="salario")

    gasto = pd.read_sql(f"""
        SELECT h.id_territorio, g.cod_grupo, h.gasto_medio_hogar
        FROM hecho_gasto_hogares h
        JOIN dim_grupo_gasto g ON g.id_grupo = h.id_grupo
        WHERE h.id_tiempo = {INICIO} AND g.cod_grupo <> '00'""", motor)
    gasto = gasto.merge(var_precios, on=["id_territorio", "cod_grupo"])
    gasto["sobrecoste"] = gasto.gasto_medio_hogar * gasto.var_precio
    completos = gasto.groupby("id_territorio").cod_grupo.nunique() == 13
    gasto = gasto[gasto.id_territorio.isin(completos[completos].index)]

    territorios = pd.read_sql("""
        SELECT id_territorio, nombre, cod_nuts FROM dim_territorio WHERE nivel = 'CCAA'""", motor)
    t = territorios.set_index("id_territorio")
    ipc = var_precios[var_precios.cod_grupo == "00"].set_index("id_territorio").var_precio
    t["salario_inicio"] = salarios[INICIO]
    t["salario_fin"] = salarios[FIN]
    t["var_salario"] = salarios[FIN] / salarios[INICIO] - 1
    t["var_ipc"] = ipc
    t["poder_adquisitivo"] = (1 + t.var_salario) / (1 + t.var_ipc) - 1
    t["sobrecoste"] = gasto.groupby("id_territorio").sobrecoste.sum()

    principal = gasto.loc[gasto.groupby("id_territorio").sobrecoste.idxmax()].set_index("id_territorio")
    t["grupo_principal"] = principal.cod_grupo.map(NOMBRES_CORTOS)
    t["euros_principal"] = principal.sobrecoste
    # Ceuta y Melilla no tienen datos de la ETCL ni de la EPF completa: se quedan sin valor
    t.loc[t.nombre.isin(["Ceuta", "Melilla"]), ["poder_adquisitivo", "sobrecoste"]] = None
    return t.reset_index()


def texto_hover(fila):
    if pd.isna(fila.poder_adquisitivo):
        return f"<b>{fila.nombre}</b><br>Sin datos de salarios ni de gasto completo"
    return (f"<b>{fila.nombre}</b><br>"
            f"Poder adquisitivo: {fila.poder_adquisitivo * 100:+.1f} %<br>"
            f"Salario: {fila.salario_inicio:,.0f} € → {fila.salario_fin:,.0f} € al mes "
            f"({fila.var_salario * 100:+.1f} %)<br>"
            f"Precios (IPC general): {fila.var_ipc * 100:+.1f} %<br>"
            f"Sobrecoste por hogar: {fila.sobrecoste:,.0f} € al año<br>"
            f"Grupo que más aporta: {fila.grupo_principal} ({fila.euros_principal:,.0f} €)"
            ).replace(",", ".")


def mover(coordenadas, dx, dy):
    if isinstance(coordenadas[0], (int, float)):
        return [coordenadas[0] + dx, coordenadas[1] + dy]
    return [mover(c, dx, dy) for c in coordenadas]


def mapa_comunidades(datos):
    geojson = json.load(open(GEOJSON, encoding="utf-8"))
    geojson["features"] = [f for f in geojson["features"] if f["properties"]["CNTR_CODE"] == "ES"]
    # Canarias se acerca a la península, como en los mapas habituales de España
    for f in geojson["features"]:
        if f["properties"]["NUTS_ID"] == "ES70":
            f["geometry"]["coordinates"] = mover(f["geometry"]["coordinates"], 6, 6.5)
    hover = datos.apply(texto_hover, axis=1)
    sin_datos = datos[datos.poder_adquisitivo.isna()]

    limite = datos.poder_adquisitivo.abs().max() * 100
    capa_poder = go.Choropleth(
        geojson=geojson, featureidkey="properties.NUTS_ID",
        locations=datos.cod_nuts, z=datos.poder_adquisitivo * 100,
        zmin=-limite, zmax=limite, colorscale="RdBu",
        colorbar=dict(title="%", ticksuffix=" %"),
        text=hover, hovertemplate="%{text}<extra></extra>", marker_line_color="white")
    capa_sobrecoste = go.Choropleth(
        geojson=geojson, featureidkey="properties.NUTS_ID",
        locations=datos.cod_nuts, z=datos.sobrecoste, colorscale="Oranges",
        colorbar=dict(title="€ al año"), visible=False,
        text=hover, hovertemplate="%{text}<extra></extra>", marker_line_color="white")
    capa_gris = go.Choropleth(
        geojson=geojson, featureidkey="properties.NUTS_ID",
        locations=sin_datos.cod_nuts, z=[0] * len(sin_datos),
        colorscale=[[0, "lightgrey"], [1, "lightgrey"]], showscale=False,
        text=hover[sin_datos.index], hovertemplate="%{text}<extra></extra>", marker_line_color="white")

    titulo_poder = f"Variación del poder adquisitivo del salario medio, {INICIO}-{FIN}"
    titulo_sobrecoste = f"Sobrecoste anual de un hogar medio para mantener el consumo de {INICIO}, en {FIN}"
    recuadro = go.Scattergeo(
        lon=[-12.6, -6.9, -6.9, -12.6, -12.6], lat=[33.7, 33.7, 36.2, 36.2, 33.7],
        mode="lines", line=dict(color="grey", width=1), hoverinfo="skip", showlegend=False)
    fig = go.Figure([capa_poder, capa_sobrecoste, capa_gris, recuadro])
    fig.update_geos(fitbounds="locations", visible=False)
    fig.update_layout(
        title=titulo_poder, width=1000, height=650, margin=dict(l=10, r=10, t=90, b=40),
        updatemenus=[dict(
            type="buttons", direction="right", x=0, y=1.08, xanchor="left",
            buttons=[
                dict(label="Poder adquisitivo", method="update",
                     args=[{"visible": [True, False, True, True]}, {"title": titulo_poder}]),
                dict(label="Sobrecoste por hogar", method="update",
                     args=[{"visible": [False, True, True, True]}, {"title": titulo_sobrecoste}]),
            ])],
        annotations=[dict(
            text="Fuente: INE (IPC, ETCL y EPF). Ceuta y Melilla sin datos. "
                 "Poder adquisitivo = (1 + Δsalario) / (1 + ΔIPC) − 1.",
            x=0, y=-0.04, xref="paper", yref="paper", showarrow=False, font=dict(size=11))])
    return fig


def evolucion_precios(motor):
    serie = pd.read_sql(f"""
        SELECT t.nombre, g.cod_grupo, d.anio, d.mes, p.indice
        FROM hecho_precios p
        JOIN dim_tiempo d ON d.id_tiempo = p.id_tiempo
        JOIN dim_territorio t ON t.id_territorio = p.id_territorio
        JOIN dim_grupo_gasto g ON g.id_grupo = p.id_grupo
        WHERE d.anio BETWEEN {INICIO} AND {FIN}
        ORDER BY t.id_territorio, g.cod_grupo, d.anio, d.mes""", motor)
    serie["fecha"] = pd.to_datetime(dict(year=serie.anio, month=serie.mes, day=1))
    base = serie[serie.anio == INICIO].groupby(["nombre", "cod_grupo"]).indice.mean().rename("base")
    serie = serie.join(base, on=["nombre", "cod_grupo"])
    serie["indice_2019"] = serie.indice / serie.base * 100
    serie["nombre"] = serie.nombre.replace("Total Nacional", "España")

    territorios = list(dict.fromkeys(serie.nombre))
    grupos = sorted(serie.cod_grupo.unique())
    colores = dict(zip([g for g in grupos if g != "00"], [
        "#1f77b4", "#ff7f0e", "#2ca02c", "#d62728", "#9467bd", "#8c564b", "#e377c2",
        "#7f7f7f", "#bcbd22", "#17becf", "#393b79", "#ad494a", "#637939"]))

    # Por defecto solo se ven el índice general y los grupos que más se separan; el resto, con un clic
    destacados = ["00", "01", "04", "07", "08", "11"]

    def visibilidad(territorio_elegido):
        return [(True if g in destacados else "legendonly") if t == territorio_elegido else False
                for t in territorios for g in grupos]

    fig = go.Figure()
    for territorio in territorios:
        for grupo in grupos:
            s = serie[(serie.nombre == territorio) & (serie.cod_grupo == grupo)]
            general = grupo == "00"
            fig.add_trace(go.Scatter(
                x=s.fecha, y=s.indice_2019, mode="lines", name=NOMBRES_CORTOS[grupo],
                line=dict(color="black" if general else colores[grupo], width=4 if general else 1.8),
                hovertemplate=f"{NOMBRES_CORTOS[grupo]}<br>%{{x|%m/%Y}}: %{{y:.1f}}<extra></extra>"))
    for traza, visible in zip(fig.data, visibilidad("España")):
        traza.visible = visible

    botones = [dict(label=t, method="update", args=[
        {"visible": visibilidad(t)},
        {"title.text": f"Evolución de los precios por grupo de gasto, {t} (media de {INICIO} = 100)"}])
        for t in territorios]

    fig.add_hline(y=100, line_dash="dot", line_color="grey")
    fig.update_layout(
        title=dict(text=f"Evolución de los precios por grupo de gasto, España (media de {INICIO} = 100)",
                   y=0.97),
        width=1100, height=650, template="plotly_white", hovermode="closest",
        yaxis_title="Índice (media de 2019 = 100)", margin=dict(t=120, b=60),
        legend=dict(title="Grupo de gasto (clic para mostrar u ocultar)"),
        updatemenus=[dict(buttons=botones, x=0, y=1.1, xanchor="left", yanchor="top")],
        annotations=[dict(text="Fuente: INE, IPC por grupos ECOICOP y comunidad autónoma.",
                          x=0, y=-0.1, xref="paper", yref="paper", showarrow=False, font=dict(size=11))])
    return fig


def main():
    motor = conectar()
    datos = calcular_comunidades(motor)
    print(datos[["nombre", "var_salario", "var_ipc", "poder_adquisitivo", "sobrecoste"]]
          .sort_values("poder_adquisitivo", ascending=False).round(3).to_string(index=False))

    for nombre, fig in [("mapa_comunidades", mapa_comunidades(datos)),
                        ("evolucion_precios", evolucion_precios(motor))]:
        fig.write_html(SALIDA / f"{nombre}.html", include_plotlyjs="cdn")
        fig.write_image(SALIDA / f"{nombre}.png", scale=2)
        print(f"Escrito visualizations/{nombre}.html y .png")


if __name__ == "__main__":
    main()
