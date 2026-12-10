"""Genera las visualizaciones del apartado 6 a partir del almacén MySQL.

evolucion_precios: IPC mensual por grupo de gasto (media de 2019 = 100), por territorio.
mapa_3d: mapa 3D de las comunidades; altura = sobrecoste anual del hogar medio frente a 2019,
color = variación del poder adquisitivo del salario medio. Un año por fotograma, 2019-2025.

Uso (desde la raíz del repo, con MySQL levantado y cargado por el ETL):
    .venv/bin/python visualizations/generar_visualizaciones.py
"""

import json
import shutil
import subprocess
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


DESTACADOS = {"01": "#257de0", "11": "#00b894", "12": "#d6336c", "02": "#6a4ce2", "04": "#f47230",
              "08": "#f2a600"}
TINTA, TINTA_SUAVE, REJILLA, EJE = "#191919", "#666666", "#ececec", "#c2c2c2"
LETRA = "system-ui, -apple-system, Segoe UI, Roboto, Helvetica, Arial, sans-serif"


def separar(valores, hueco):
    orden = sorted(range(len(valores)), key=lambda i: valores[i])
    pos = list(valores)
    for _ in range(100):
        for a, b in zip(orden, orden[1:]):
            if pos[b] - pos[a] < hueco:
                medio = (pos[a] + pos[b]) / 2
                pos[a], pos[b] = medio - hueco / 2, medio + hueco / 2
    return pos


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
    resto = [g for g in sorted(serie.cod_grupo.unique()) if g != "00" and g not in DESTACADOS]
    orden = resto + list(DESTACADOS) + ["00"]

    fig = go.Figure()
    textos = {}
    for territorio in territorios:
        datos_t = serie[serie.nombre == territorio]
        for grupo in orden:
            s = datos_t[datos_t.cod_grupo == grupo]
            if grupo in resto:
                linea = dict(color="#e0e0e0", width=1)
                leyenda = dict(name="Resto de grupos", legendgroup="resto", showlegend=grupo == resto[0])
            elif grupo == "00":
                linea = dict(color=TINTA, width=3.2)
                leyenda = dict(name=NOMBRES_CORTOS[grupo], legendgroup=grupo)
            else:
                linea = dict(color=DESTACADOS[grupo], width=2.4)
                leyenda = dict(name=NOMBRES_CORTOS[grupo], legendgroup=grupo)
            fig.add_trace(go.Scatter(
                x=s.fecha, y=s.indice_2019, mode="lines", line=linea, **leyenda,
                hovertemplate=f"{NOMBRES_CORTOS[grupo]}: %{{y:.1f}}<extra></extra>"))

        finales = datos_t[datos_t.fecha == datos_t.fecha.max()].set_index("cod_grupo").indice_2019
        etiquetados = list(DESTACADOS) + ["00"]
        rango = datos_t.indice_2019.max() - datos_t.indice_2019.min()
        posiciones = separar([finales[g] for g in etiquetados], rango * 0.05)
        notas = []
        for grupo, y in zip(etiquetados, posiciones):
            color = TINTA if grupo == "00" else DESTACADOS[grupo]
            valor = f"{finales[grupo]:.1f}".replace(".", ",")
            notas.append(dict(
                x=datos_t.fecha.max(), y=y, xanchor="left", xshift=10, showarrow=False,
                text=f"<span style='color:{color}'>●</span> {NOMBRES_CORTOS[grupo]} <b>{valor}</b>",
                font=dict(size=13, color=TINTA)))
        notas.append(dict(x=0, y=-0.12, xref="paper", yref="paper", xanchor="left", showarrow=False,
                          text="Fuente: INE, IPC por grupos ECOICOP y comunidad autónoma. "
                               "Haz clic en la leyenda para mostrar u ocultar grupos.",
                          font=dict(size=11, color=TINTA_SUAVE)))

        anual = datos_t[datos_t.anio.isin([INICIO, FIN]) & (datos_t.cod_grupo != "00")]
        anual = anual.groupby(["cod_grupo", "anio"]).indice.mean().unstack()
        mayor = (anual[FIN] / anual[INICIO]).idxmax()
        en = "En España" if territorio == "España" else f"En {territorio}"
        textos[territorio] = (
            f"<b>{en}, lo que más sube desde {INICIO} es {NOMBRES_CORTOS[mayor].lower()}</b><br>"
            f"<span style='font-size:14px;color:{TINTA_SUAVE}'>Índice de precios por grupo de gasto, "
            f"mensual, {INICIO}-{FIN}. Media de {INICIO} = 100</span>", notas)

    por_territorio = len(orden)

    def visibles(elegido):
        return [territorios[i // por_territorio] == elegido for i in range(len(fig.data))]

    for traza, v in zip(fig.data, visibles("España")):
        traza.visible = v

    botones = [dict(label=t, method="update", args=[
        {"visible": visibles(t)},
        {"title.text": textos[t][0], "annotations": textos[t][1]}]) for t in territorios]

    fig.add_hline(y=100, line_color=EJE, line_width=1)
    fig.update_layout(
        title=dict(text=textos["España"][0], x=0.02, xanchor="left", y=0.96,
                   font=dict(size=21, color=TINTA)),
        annotations=textos["España"][1], separators=",.",
        width=1200, height=700, plot_bgcolor="white", paper_bgcolor="white",
        font=dict(family=LETRA, color=TINTA_SUAVE, size=13),
        margin=dict(l=60, r=280, t=185, b=80), hovermode="x unified",
        hoverlabel=dict(bgcolor="white", bordercolor=EJE, font=dict(family=LETRA, color=TINTA, size=12)),
        legend=dict(orientation="h", x=0.27, y=1.03, xanchor="left", yanchor="bottom",
                    font=dict(size=12, color=TINTA), itemclick="toggle", itemdoubleclick="toggleothers"),
        xaxis=dict(showgrid=False, showline=True, linecolor=EJE, ticks="outside", tickcolor=EJE,
                   dtick="M12", tickformat="%Y", range=[f"{INICIO}-01-01", f"{FIN}-12-15"], showspikes=True, spikecolor=EJE, spikethickness=1,
                   spikedash="solid", spikemode="across"),
        yaxis=dict(gridcolor=REJILLA, zeroline=False, title=None, ticks="", nticks=7),
        updatemenus=[dict(buttons=botones, x=0, xanchor="left", y=1.1, yanchor="bottom",
                          bgcolor="white", bordercolor=EJE, font=dict(color=TINTA, size=13),
                          showactive=True)])
    return fig


NOMBRES_MAPA = {
    "ES61": "Andalucía", "ES24": "Aragón", "ES12": "Asturias", "ES53": "Baleares",
    "ES70": "Canarias", "ES13": "Cantabria", "ES41": "Castilla y León", "ES42": "Castilla-La Mancha",
    "ES51": "Cataluña", "ES52": "C. Valenciana", "ES43": "Extremadura", "ES11": "Galicia",
    "ES30": "Madrid", "ES62": "Murcia", "ES22": "Navarra", "ES21": "País Vasco",
    "ES23": "La Rioja", "ES63": "Ceuta", "ES64": "Melilla",
}
VECINOS = ["PT11", "PT15", "PT19", "PT1A", "PT1B", "PT1C", "PT1D", "FRI1", "FRI2", "FRI3",
           "FRJ1", "FRJ2", "FRK1", "FRK2", "FRL0", "FRM0"]
DESPLAZAMIENTO_CANARIAS = (6, 6.5)


def indicadores_por_anio(motor):
    precios = pd.read_sql(f"""
        SELECT p.id_territorio, g.cod_grupo, d.anio, AVG(p.indice) AS indice
        FROM hecho_precios p
        JOIN dim_tiempo d ON d.id_tiempo = p.id_tiempo
        JOIN dim_grupo_gasto g ON g.id_grupo = p.id_grupo
        WHERE d.anio BETWEEN {INICIO} AND {FIN}
        GROUP BY p.id_territorio, g.cod_grupo, d.anio""", motor)
    precios = precios.pivot_table(index=["id_territorio", "cod_grupo"], columns="anio", values="indice")
    var_precios = precios.div(precios[INICIO], axis=0) - 1

    salarios = pd.read_sql(f"""
        SELECT c.id_territorio, d.anio, AVG(c.coste_salarial_total) AS salario
        FROM hecho_coste_laboral c
        JOIN dim_tiempo d ON d.id_tiempo = c.id_tiempo
        JOIN dim_sector s ON s.id_sector = c.id_sector
        WHERE s.cod_sector = 'B_S' AND d.anio BETWEEN {INICIO} AND {FIN}
        GROUP BY c.id_territorio, d.anio""", motor)
    salarios = salarios.pivot(index="id_territorio", columns="anio", values="salario")

    gasto = pd.read_sql(f"""
        SELECT h.id_territorio, g.cod_grupo, h.gasto_medio_hogar
        FROM hecho_gasto_hogares h
        JOIN dim_grupo_gasto g ON g.id_grupo = h.id_grupo
        WHERE h.id_tiempo = {INICIO} AND g.cod_grupo <> '00'""", motor)
    gasto = gasto.set_index(["id_territorio", "cod_grupo"]).gasto_medio_hogar
    completos = gasto.groupby(level=0).size() == 13

    territorios = pd.read_sql("""
        SELECT id_territorio, nombre, nivel, cod_nuts FROM dim_territorio""", motor)

    resultado = {}
    for t in territorios.itertuples():
        if not completos.get(t.id_territorio, False) or t.id_territorio not in salarios.index:
            resultado[t.id_territorio] = None
            continue
        anios = {}
        for anio in range(INICIO, FIN + 1):
            var_ipc = var_precios.loc[(t.id_territorio, "00"), anio]
            var_salario = salarios.loc[t.id_territorio, anio] / salarios.loc[t.id_territorio, INICIO] - 1
            aportes = (gasto[t.id_territorio] * var_precios.loc[t.id_territorio, anio]).dropna()
            aportes = aportes.sort_values(ascending=False)
            anios[anio] = dict(
                salario=round(salarios.loc[t.id_territorio, anio], 2),
                var_salario=round(var_salario, 5),
                var_ipc=round(var_ipc, 5),
                poder=round((1 + var_salario) / (1 + var_ipc) - 1, 5),
                sobrecoste=round(aportes.sum(), 2),
                grupos=[[NOMBRES_CORTOS[g], round(e, 2)] for g, e in aportes.items()])
        resultado[t.id_territorio] = anios
    return territorios, resultado


def redondear(coordenadas, dx=0, dy=0):
    if isinstance(coordenadas[0], (int, float)):
        return [round(coordenadas[0] + dx, 3), round(coordenadas[1] + dy, 3)]
    return [redondear(c, dx, dy) for c in coordenadas]


def centro(multipoligono):
    def area_y_centro(anillo):
        a = cx = cy = 0
        for (x1, y1), (x2, y2) in zip(anillo, anillo[1:]):
            cruz = x1 * y2 - x2 * y1
            a += cruz
            cx += (x1 + x2) * cruz
            cy += (y1 + y2) * cruz
        return a / 2, cx / (3 * a), cy / (3 * a)

    mayor = max((area_y_centro(p[0]) for p in multipoligono), key=lambda r: abs(r[0]))
    return [round(mayor[1], 3), round(mayor[2], 3)]


def mapa_3d(motor):
    territorios, indicadores = indicadores_por_anio(motor)
    geo = json.load(open(GEOJSON, encoding="utf-8"))
    por_nuts = {f["properties"]["NUTS_ID"]: f for f in geo["features"]}

    comunidades, vecinos = [], []
    for t in territorios[territorios.nivel == "CCAA"].itertuples():
        dx, dy = DESPLAZAMIENTO_CANARIAS if t.cod_nuts == "ES70" else (0, 0)
        forma = redondear(por_nuts[t.cod_nuts]["geometry"]["coordinates"], dx, dy)
        comunidades.append(dict(
            nuts=t.cod_nuts, nombre=t.nombre, corto=NOMBRES_MAPA[t.cod_nuts],
            centro=centro(forma), forma=forma, datos=indicadores[t.id_territorio]))
    for nuts in VECINOS:
        vecinos.append(redondear(por_nuts[nuts]["geometry"]["coordinates"]))

    datos = dict(inicio=INICIO, fin=FIN, espana=indicadores[1],
                 comunidades=comunidades, vecinos=vecinos)
    plantilla = (SALIDA / "plantilla_mapa_3d.html").read_text(encoding="utf-8")
    return plantilla.replace("__DATOS__", json.dumps(datos, ensure_ascii=False, separators=(",", ":")))


def capturar(html, png):
    chrome = shutil.which("google-chrome") or shutil.which("chromium")
    if not chrome:
        print("Sin Chrome: no se genera", png.name)
        return
    subprocess.run([chrome, "--headless=new", "--enable-unsafe-swiftshader", "--use-angle=swiftshader",
                    "--hide-scrollbars", "--window-size=1600,1000", "--force-device-scale-factor=2",
                    "--virtual-time-budget=8000", f"--screenshot={png}",
                    f"file://{html}?captura"], check=True, capture_output=True)


def main():
    motor = conectar()
    fig = evolucion_precios(motor)
    fig.write_html(SALIDA / "evolucion_precios.html", include_plotlyjs="cdn")
    fig.write_image(SALIDA / "evolucion_precios.png", scale=2)
    print("Escrito visualizations/evolucion_precios.html y .png")

    (SALIDA / "mapa_3d.html").write_text(mapa_3d(motor), encoding="utf-8")
    capturar(SALIDA / "mapa_3d.html", SALIDA / "mapa_3d.png")
    print("Escrito visualizations/mapa_3d.html y .png")


if __name__ == "__main__":
    main()
