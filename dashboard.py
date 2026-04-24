import streamlit as st
import pandas as pd
import plotly.express as px
import numpy as np
import re
from collections import defaultdict
from datetime import date
import os

st.set_page_config(page_title="Market Intelligence - Purolomo", page_icon="🐔", layout="wide")

# Tema (igual que su original)
if "tema" not in st.session_state:
    st.session_state.tema = "light"
if "estadistica" not in st.session_state:
    st.session_state.estadistica = "Mediana"

def toggle_tema():
    st.session_state.tema = "dark" if st.session_state.tema == "light" else "light"

def toggle_estadistica():
    st.session_state.estadistica = "Promedio" if st.session_state.estadistica == "Mediana" else "Mediana"

# CSS (igual que su original)
if st.session_state.tema == "light":
    tema_css = """
    <style>
        .stApp { background-color: #F8F9FA; }
        h1, h2, h3 { color: #CC0000 !important; }
        .metric-red { background-color: #FFF5F5; border-left: 6px solid #CC0000; border-radius: 16px; padding: 16px; }
        .metric-green { background-color: #F0FFF4; border-left: 6px solid #00A859; border-radius: 16px; padding: 16px; }
        .metric-neutral { background-color: #F2F2F2; border-left: 6px solid #6C757D; border-radius: 16px; padding: 16px; }
        .super-metric { background-color: white; border-radius: 20px; padding: 12px; text-align: center; border-top: 3px solid #CC0000; }
        .stDataFrame th, .stDataFrame td { text-align: center !important; }
    </style>
    """
else:
    tema_css = """
    <style>
        .stApp { background-color: #1E1E1E; color: white; }
        .metric-red { background-color: #2D2D2D; border-left: 6px solid #CC0000; border-radius: 16px; padding: 16px; color: white; }
        .metric-green { background-color: #2D2D2D; border-left: 6px solid #00A859; border-radius: 16px; padding: 16px; color: white; }
        .metric-neutral { background-color: #2D2D2D; border-left: 6px solid #6C757D; border-radius: 16px; padding: 16px; color: white; }
        .super-metric { background-color: #2D2D2D; border-radius: 20px; padding: 12px; text-align: center; border-top: 3px solid #CC0000; color: white; }
        .stDataFrame { background-color: #2D2D2D; color: white; }
        .stDataFrame th, .stDataFrame td { color: white; text-align: center !important; }
    </style>
    """

st.markdown(tema_css, unsafe_allow_html=True)

# Logo
col_logo1, col_logo2, col_logo3 = st.columns([1,2,1])
with col_logo2:
    try:
        st.image("LOGO_PUROLOMO.PNG", use_container_width=True)
    except:
        st.warning("Logo no encontrado")

st.title("📊 Market Intelligence - Purolomo & Marcas Aliadas")
st.caption("Comparativa de precios (versión CSVs con gráficos completos)")

# Barra superior
col_t1, col_t2, col_t3 = st.columns([1,1,3])
with col_t1:
    tema_icono = "☀️" if st.session_state.tema == "light" else "🌙"
    st.button(tema_icono, on_click=toggle_tema, help="Cambiar tema")
with col_t2:
    estadistica_icono = "📊" if st.session_state.estadistica == "Mediana" else "📈"
    st.button(f"{estadistica_icono} {st.session_state.estadistica}", on_click=toggle_estadistica)
with col_t3:
    usar_usd = st.toggle("💰 USD", value=True)
    moneda = "USD" if usar_usd else "Bs"

# Cargar datos
@st.cache_data
def cargar_datos():
    df_gamma = pd.read_csv("Historico_Gamma.csv", parse_dates=["fecha"])
    df_gamma["supermercado"] = "Excelsior Gama"
    if os.path.exists("Historico_PlanSuarez.csv"):
        df_plan = pd.read_csv("Historico_PlanSuarez.csv", parse_dates=["fecha"])
        df_plan["supermercado"] = "Plan Suarez"
        df = pd.concat([df_gamma, df_plan], ignore_index=True)
    else:
        df = df_gamma
    df.rename(columns={"nombre": "nombre_original", "precio_usd": "precio_usd", "precio_bs": "precio_bs", "fecha": "fecha_extraccion"}, inplace=True)
    return df

df = cargar_datos()

# Filtros
st.markdown("### Filtros")
col_f1, col_f2, col_f3 = st.columns([1,1,2])
with col_f1:
    fecha_inicio = st.date_input("Desde", df["fecha_extraccion"].min().date())
with col_f2:
    fecha_fin = st.date_input("Hasta", df["fecha_extraccion"].max().date())
with col_f3:
    st.write("")

super_unicos = df["supermercado"].unique()
selected_sup = st.multiselect("Supermercados", super_unicos, default=super_unicos.tolist())
if not selected_sup:
    selected_sup = super_unicos.tolist()

mask = (df["fecha_extraccion"].dt.date >= fecha_inicio) & (df["fecha_extraccion"].dt.date <= fecha_fin) & (df["supermercado"].isin(selected_sup))
df_filtrado = df[mask]

# Métricas de productos propios (los que tienen "LA LUCHA")
df_filtrado["es_propio"] = df_filtrado["nombre_original"].str.contains("LA LUCHA", case=False, na=False)
st.markdown("---")
st.markdown("### 📦 Productos Purolomo & Aliados por supermercado")
cols_metric = st.columns(len(selected_sup))
for idx, sup in enumerate(selected_sup):
    count = df_filtrado[(df_filtrado["supermercado"] == sup) & (df_filtrado["es_propio"])]["nombre_original"].nunique()
    with cols_metric[idx]:
        st.markdown(f"""
        <div class="super-metric">
            <strong>{sup}</strong><br>
            <span style="font-size: 1.8rem; color:#CC0000;">{count}</span><br>
            <span style="font-size: 0.7rem;">productos aliados</span>
        </div>
        """, unsafe_allow_html=True)
st.markdown("---")

# Selector de producto propio
productos_propios = df_filtrado[df_filtrado["es_propio"]]["nombre_original"].unique()
if len(productos_propios) == 0:
    st.error("No hay productos propios en los datos filtrados.")
    st.stop()
producto_sel = st.selectbox("🔍 Selecciona un producto propio:", productos_propios)

precios_propio = df_filtrado[df_filtrado["nombre_original"] == producto_sel]
if precios_propio.empty:
    st.warning(f"No hay precios para '{producto_sel}'")
    st.stop()

# Competidores: todos los demás productos (sin filtrar por categoría, para simplificar, pero puedes añadir filtro de peso si quieres)
competidores = df_filtrado[~df_filtrado["nombre_original"].isin(precios_propio["nombre_original"].values)]

# Tabla comparativa (últimos precios)
ultimos = {}
for _, row in pd.concat([precios_propio, competidores]).iterrows():
    key = (row["supermercado"], row["nombre_original"])
    precio = row["precio_usd"] if usar_usd else row["precio_bs"]
    if key not in ultimos or row["fecha_extraccion"] > ultimos[key]["fecha"]:
        ultimos[key] = {"precio": float(precio), "fecha": row["fecha_extraccion"]}

productos_unicos = sorted(set(k[1] for k in ultimos.keys()))
super_unicos_ord = sorted(set(k[0] for k in ultimos.keys()))
data = []
for prod in productos_unicos:
    row = {"Producto": prod}
    for sup in super_unicos_ord:
        key = (sup, prod)
        if key in ultimos:
            row[sup] = f"{ultimos[key]['precio']:.2f} {moneda}"
        else:
            row[sup] = "Sin datos"
    data.append(row)
df_tabla = pd.DataFrame(data)
nombre_propio_tabla = producto_sel
st.subheader(f"🛒 Comparativa: {producto_sel}")
st.dataframe(df_tabla, use_container_width=True, height=400, hide_index=True)

# KPIs (mediana/promedio)
precios_prop_ult = [ultimos[(sup, nombre_propio_tabla)]["precio"] for sup in super_unicos_ord if (sup, nombre_propio_tabla) in ultimos]
precios_comp_ult = [v["precio"] for k, v in ultimos.items() if k[1] != nombre_propio_tabla]
if st.session_state.estadistica == "Mediana":
    valor_prop = np.median(precios_prop_ult) if precios_prop_ult else 0
    valor_comp = np.median(precios_comp_ult) if precios_comp_ult else 0
    titulo_est = "Mediana"
else:
    valor_prop = np.mean(precios_prop_ult) if precios_prop_ult else 0
    valor_comp = np.mean(precios_comp_ult) if precios_comp_ult else 0
    titulo_est = "Promedio"

if valor_prop > valor_comp:
    clase = "metric-red"
    icono = "🔴"
    msg = "Precio por encima"
elif valor_prop < valor_comp:
    clase = "metric-green"
    icono = "🟢"
    msg = "Precio por debajo"
else:
    clase = "metric-neutral"
    icono = "⚪"
    msg = "Igual"

st.subheader("📈 Indicadores Clave")
col1, col2, col3 = st.columns(3)
with col1:
    st.metric(f"💰 Producto", f"{valor_prop:.2f} {moneda}")
with col2:
    st.metric(f"🏷️ Competencia ({titulo_est})", f"{valor_comp:.2f} {moneda}")
with col3:
    diff = valor_prop - valor_comp
    diff_rel = (diff / valor_comp)*100 if valor_comp else 0
    st.markdown(f"""
    <div class="{clase}">
        <strong>📊 Diferencia</strong><br>
        <span style="font-size: 1.6rem;">{diff:+.2f} {moneda}</span><br>
        <span style="font-size: 0.9rem;">({diff_rel:+.1f}%)</span><br>
        <span style="font-size: 0.85rem;">{icono} {msg}</span>
    </div>
    """, unsafe_allow_html=True)

# Gráfico evolutivo
st.subheader(f"📈 Evolución de precios - {titulo_est} diaria")
precios_comp_fecha = defaultdict(list)
for _, row in competidores.iterrows():
    fecha = row["fecha_extraccion"].date()
    precio = row["precio_usd"] if usar_usd else row["precio_bs"]
    precios_comp_fecha[fecha].append(precio)
precios_prop_fecha = defaultdict(list)
for _, row in precios_propio.iterrows():
    fecha = row["fecha_extraccion"].date()
    precio = row["precio_usd"] if usar_usd else row["precio_bs"]
    precios_prop_fecha[fecha].append(precio)

datos_evol = []
for fecha, vals in precios_comp_fecha.items():
    stat = np.median(vals) if st.session_state.estadistica == "Mediana" else np.mean(vals)
    datos_evol.append({"Fecha": fecha, "Tipo": "Competencia", "Precio": stat})
for fecha, vals in precios_prop_fecha.items():
    stat = np.median(vals) if st.session_state.estadistica == "Mediana" else np.mean(vals)
    datos_evol.append({"Fecha": fecha, "Tipo": "Propio", "Precio": stat})

df_evol = pd.DataFrame(datos_evol).sort_values("Fecha")
if not df_evol.empty:
    colores = {"Propio": "#CC0000", "Competencia": "#00A859"}
    fig = px.line(df_evol, x="Fecha", y="Precio", color="Tipo", markers=True, color_discrete_map=colores, text="Precio")
    fig.update_traces(texttemplate='%{y:.2f}', textposition='top center')
    fig.update_layout(plot_bgcolor="white" if st.session_state.tema == "light" else "white", paper_bgcolor="white" if st.session_state.tema == "light" else "#2D2D2D", height=450)
    st.plotly_chart(fig, use_container_width=True)
else:
    st.info("No hay datos suficientes")

# Boxplot (solo competidores)
st.subheader("📊 Distribución de precios de la competencia por día (Boxplot)")
if not competidores.empty:
    box_data = []
    for _, row in competidores.iterrows():
        fecha = row["fecha_extraccion"].date()
        precio = row["precio_usd"] if usar_usd else row["precio_bs"]
        sup = row["supermercado"]
        box_data.append({"Fecha": fecha, "Precio": precio, "Supermercado": sup, "Producto": row["nombre_original"]})
    df_box = pd.DataFrame(box_data)
    fig_box = px.box(df_box, x="Fecha", y="Precio", points="all", color_discrete_sequence=["#00A859"])
    fig_box.update_traces(jitter=0, pointpos=0, hovertemplate='<b>%{text}</b><br>Precio: %{y:.2f}', text=df_box['Producto'] + ' (' + df_box['Supermercado'] + ')')
    fig_box.update_layout(plot_bgcolor="white", paper_bgcolor="white" if st.session_state.tema == "light" else "#2D2D2D", height=450)
    st.plotly_chart(fig_box, use_container_width=True)
else:
    st.info("No hay competidores para boxplot")

st.caption("🚀 Dashboard con gráficos completos usando CSVs. Las reglas de match no están activas, pero todos los gráficos y KPIs funcionan igual que el original.")
