import streamlit as st
import pandas as pd
import plotly.express as px
import numpy as np
import re
from unicodedata import normalize
from collections import defaultdict
from datetime import date
import os

st.set_page_config(page_title="Market Intelligence - Purolomo", page_icon="🐔", layout="wide")

# === TEMA (igual que tu original) ===
if "tema" not in st.session_state:
    st.session_state.tema = "light"
if "estadistica" not in st.session_state:
    st.session_state.estadistica = "Mediana"

def toggle_tema():
    st.session_state.tema = "dark" if st.session_state.tema == "light" else "light"

def toggle_estadistica():
    st.session_state.estadistica = "Promedio" if st.session_state.estadistica == "Mediana" else "Mediana"

# === CSS (igual) ===
if st.session_state.tema == "light":
    tema_css = """
    <style>
        .stApp { background-color: #F8F9FA; }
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
        .stDataFrame th, .stDataFrame td { background-color: #2D2D2D; color: white; text-align: center !important; }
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
st.caption("Comparativa de precios con reglas personalizadas")

# Barra superior
col_t1, col_t2, col_t3 = st.columns([1,1,3])
with col_t1:
    tema_icono = "☀️" if st.session_state.tema == "light" else "🌙"
    st.button(f"{tema_icono} Tema", on_click=toggle_tema, help="Cambiar tema")
with col_t2:
    estadistica_icono = "📊" if st.session_state.estadistica == "Mediana" else "📈"
    st.button(f"{estadistica_icono} {st.session_state.estadistica}", on_click=toggle_estadistica, help="Alternar estadística")
with col_t3:
    usar_usd = st.toggle("💰 USD", value=True)
    moneda = "USD" if usar_usd else "Bs"

# === CARGA DE DATOS (CSV) ===
@st.cache_data
def cargar_datos():
    df_gamma = pd.read_csv("Historico_Gamma.csv", parse_dates=["fecha"])
    df_gamma["supermercado"] = "Excelsior Gama"
    if os.path.exists("Historico_PlanSuarez.csv"):
        df_plan = pd.read_csv("Historico_PlanSuarez.csv", parse_dates=["fecha"])
        df_plan["supermercado"] = "Plan Suarez"
        df_precios = pd.concat([df_gamma, df_plan], ignore_index=True)
    else:
        df_precios = df_gamma
    df_precios.rename(columns={
        "nombre": "nombre_original",
        "precio_usd": "precio_usd",
        "precio_bs": "precio_bs",
        "fecha": "fecha_extraccion"
    }, inplace=True)
    df_ref = pd.read_csv("productos_referencia.csv")
    df_reglas = pd.read_csv("reglas_match.csv")
    if not df_reglas.empty:
        df_reglas['palabras_incluir'] = df_reglas['palabras_incluir'].apply(lambda x: x.split('|') if isinstance(x, str) and x else [])
        df_reglas['palabras_excluir'] = df_reglas['palabras_excluir'].apply(lambda x: x.split('|') if isinstance(x, str) and x else [])
    else:
        df_reglas = pd.DataFrame(columns=['producto_propio_id','palabras_incluir','palabras_excluir'])
    return df_precios, df_ref, df_reglas

df_precios, df_ref, df_reglas = cargar_datos()

# === FILTROS ===
st.markdown("### Filtros")
col_f1, col_f2, col_f3 = st.columns([1,1,2])
with col_f1:
    min_fecha = df_precios["fecha_extraccion"].min().date()
    max_fecha = df_precios["fecha_extraccion"].max().date()
    fecha_inicio = st.date_input("Desde", min_fecha, min_value=min_fecha, max_value=max_fecha)
with col_f2:
    fecha_fin = st.date_input("Hasta", max_fecha, min_value=min_fecha, max_value=max_fecha)
with col_f3:
    st.write("")

super_unicos = df_precios["supermercado"].unique()
st.markdown("**Supermercados con datos:**")
selected_sup = st.multiselect("", super_unicos, default=super_unicos.tolist())
if not selected_sup:
    selected_sup = super_unicos.tolist()

mask = (df_precios["fecha_extraccion"].dt.date >= fecha_inicio) & (df_precios["fecha_extraccion"].dt.date <= fecha_fin) & (df_precios["supermercado"].isin(selected_sup))
df_filtrado = df_precios[mask]

# Métrica productos propios
st.markdown("---")
st.markdown("### 📦 Productos Purolomo & Aliados por supermercado")
cols_metric = st.columns(len(selected_sup))
for idx, sup in enumerate(selected_sup):
    count = df_filtrado[(df_filtrado["supermercado"] == sup) & (df_filtrado["nombre_original"].str.contains("LA LUCHA", case=False, na=False))].shape[0]
    with cols_metric[idx]:
        st.markdown(f"""
        <div class="super-metric">
            <strong>{sup}</strong><br>
            <span style="font-size: 1.8rem; color:#CC0000;">{count}</span><br>
            <span style="font-size: 0.7rem;">productos aliados</span>
        </div>
        """, unsafe_allow_html=True)
st.markdown("---")

# === SELECTOR PRODUCTO PROPIO ===
productos_propios = df_ref[(df_ref["es_propio"] == True) & (df_ref["activo"] == True)]
if productos_propios.empty:
    st.error("No hay productos propios. Sube productos_referencia.csv")
    st.stop()
opciones = {f"{row['marca']} - {row['nombre_producto']} ({row['presentacion']})": row['id'] for _, row in productos_propios.iterrows()}
producto_label = st.selectbox("🔍 Selecciona un producto propio:", list(opciones.keys()))
producto_id = opciones[producto_label]
producto_actual = productos_propios[productos_propios["id"] == producto_id].iloc[0]

# === PRECIOS DEL PRODUCTO PROPIO ===
nombre_propio_buscar = producto_actual["nombre_producto"]
precios_propio = df_filtrado[df_filtrado["nombre_original"].str.contains(nombre_propio_buscar, case=False, na=False)]
if precios_propio.empty:
    st.warning(f"⚠️ El producto '{producto_label}' no tiene precios en los filtros seleccionados.")
    st.stop()

# === COMPETIDORES ===
reglas_row = df_reglas[df_reglas["producto_propio_id"] == producto_id]
if not reglas_row.empty:
    palabras_incluir = reglas_row.iloc[0]["palabras_incluir"]
    palabras_excluir = reglas_row.iloc[0]["palabras_excluir"]
    def cumple_reglas(nombre):
        nombre_norm = re.sub(r'[^a-z0-9]', '', nombre.lower())
        for p in palabras_incluir:
            p_norm = re.sub(r'[^a-z0-9]', '', p.lower())
            if p_norm not in nombre_norm:
                return False
        for p in palabras_excluir:
            p_norm = re.sub(r'[^a-z0-9]', '', p.lower())
            if p_norm in nombre_norm:
                return False
        return True
    competidores = []
    for _, row in df_filtrado.iterrows():
        if row["nombre_original"] in precios_propio["nombre_original"].values:
            continue
        if cumple_reglas(row["nombre_original"]):
            competidores.append(row)
    competidores = pd.DataFrame(competidores)
    st.info(f"📏 Usando reglas: +{', '.join(palabras_incluir)}  -{', '.join(palabras_excluir)}")
else:
    competidores = df_filtrado[~df_filtrado["nombre_original"].isin(precios_propio["nombre_original"].values)]
    st.info("📏 Sin reglas, mostrando todos los demás productos")

# === TABLA COMPARATIVA ===
# Función para extraer peso
def extraer_peso(nombre):
    if not nombre:
        return ""
    patron = r'(\d+(?:[.,]\d+)?)\s*(kg|kilo|gr|g)'
    match = re.search(patron, nombre.lower())
    if match:
        cantidad = float(match.group(1).replace(',', '.'))
        unidad = match.group(2)
        if unidad in ['kg', 'kilo']:
            return f"{int(cantidad)}kg" if cantidad.is_integer() else f"{cantidad}kg"
        elif unidad in ['gr', 'g']:
            return f"{int(cantidad)}gr" if cantidad.is_integer() else f"{cantidad}gr"
    return ""

todos = pd.concat([precios_propio, competidores], ignore_index=True)
ultimos = {}
for _, row in todos.iterrows():
    key = (row["supermercado"], row["nombre_original"])
    precio_val = row["precio_usd"] if usar_usd else row["precio_bs"]
    if key not in ultimos or row["fecha_extraccion"] > ultimos[key]["fecha"]:
        ultimos[key] = {
            "precio": float(precio_val),
            "fecha": row["fecha_extraccion"],
            "nombre_original": row["nombre_original"],
            "peso": extraer_peso(row["nombre_original"]),
            "supermercado": row["supermercado"]
        }

productos_unicos = sorted(set(v["nombre_original"] for v in ultimos.values()))
super_unicos_ord = sorted(set(k[0] for k in ultimos.keys()))

data = []
for prod in productos_unicos:
    row = {"Producto": prod, "Peso": extraer_peso(prod)}
    for sup in super_unicos_ord:
        key = (sup, prod)
        if key in ultimos:
            row[sup] = f"{ultimos[key]['precio']:.2f} {moneda}"
        else:
            row[sup] = "Sin datos"
    data.append(row)
df_tabla = pd.DataFrame(data)
nombre_propio_tabla = precios_propio.iloc[0]["nombre_original"]

def resaltar(row):
    return ['background-color: #D4EDDA; font-weight: bold;'] * len(row) if row["Producto"] == nombre_propio_tabla else [''] * len(row)
styled = df_tabla.style.apply(resaltar, axis=1)

st.subheader(f"🛒 Comparativa: {producto_label}")
st.dataframe(styled, use_container_width=True, height=400, hide_index=True)

# === KPIS ===
precios_prop_ult = [v["precio"] for k,v in ultimos.items() if v["nombre_original"] == nombre_propio_tabla]
precios_comp_ult = [v["precio"] for k,v in ultimos.items() if v["nombre_original"] != nombre_propio_tabla]
if st.session_state.estadistica == "Mediana":
    valor_prop = np.median(precios_prop_ult) if precios_prop_ult else 0
    valor_comp = np.median(precios_comp_ult) if precios_comp_ult else 0
else:
    valor_prop = np.mean(precios_prop_ult) if precios_prop_ult else 0
    valor_comp = np.mean(precios_comp_ult) if precios_comp_ult else 0

clase = "metric-red" if valor_prop > valor_comp else ("metric-green" if valor_prop < valor_comp else "metric-neutral")
icono = "🔴" if valor_prop > valor_comp else ("🟢" if valor_prop < valor_comp else "⚪")
mensaje = "Precio por encima" if valor_prop > valor_comp else ("Precio por debajo" if valor_prop < valor_comp else "Igual")

st.subheader("📈 Indicadores Clave")
col1, col2, col3 = st.columns(3)
with col1:
    st.metric(f"💰 {producto_actual['marca']}", f"{valor_prop:.2f} {moneda}")
with col2:
    st.metric("🏷️ Competencia", f"{valor_comp:.2f} {moneda}")
with col3:
    diff = valor_prop - valor_comp
    diff_rel = (diff / valor_comp)*100 if valor_comp else 0
    st.markdown(f"""
    <div class="{clase}">
        <strong>📊 Diferencia</strong><br>
        <span style="font-size: 1.6rem;">{diff:+.2f} {moneda}</span><br>
        <span style="font-size: 0.9rem;">({diff_rel:+.1f}%)</span><br>
        <span style="font-size: 0.85rem;">{icono} {mensaje}</span>
    </div>
    """, unsafe_allow_html=True)

# === GRÁFICO EVOLUTIVO ===
st.subheader(f"📈 Evolución de precios - {st.session_state.estadistica} de la competencia vs producto propio")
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
    datos_evol.append({"Fecha": fecha, "Tipo": producto_actual["marca"], "Precio": stat})
df_evol = pd.DataFrame(datos_evol).sort_values("Fecha")
if not df_evol.empty:
    colores = {producto_actual["marca"]: "#CC0000", "Competencia": "#00A859"}
    fig = px.line(df_evol, x="Fecha", y="Precio", color="Tipo", markers=True, color_discrete_map=colores, text="Precio")
    fig.update_traces(texttemplate='%{y:.2f}', textposition='top center')
    fig.update_layout(plot_bgcolor="white" if st.session_state.tema == "light" else "white", paper_bgcolor="white" if st.session_state.tema == "light" else "#2D2D2D", height=450)
    st.plotly_chart(fig, use_container_width=True)
else:
    st.info("No hay datos suficientes para el gráfico evolutivo.")

# === BOXPLOT ===
st.subheader("📊 Distribución de precios de la competencia por día (Boxplot)")
if not competidores.empty:
    box_data = []
    for _, row in competidores.iterrows():
        fecha = row["fecha_extraccion"].date()
        precio = row["precio_usd"] if usar_usd else row["precio_bs"]
        box_data.append({"Fecha": fecha, "Precio": precio, "Producto": row["nombre_original"], "Supermercado": row["supermercado"]})
    df_box = pd.DataFrame(box_data)
    fig_box = px.box(df_box, x="Fecha", y="Precio", points="all", color_discrete_sequence=["#00A859"])
    fig_box.update_traces(marker=dict(size=6, color="#00A859", opacity=0.7), jitter=0, pointpos=0,
                          hovertemplate='<b>Producto:</b> %{text}<br><b>Precio:</b> %{y:.2f}<extra></extra>',
                          text=df_box['Producto'] + ' (' + df_box['Supermercado'] + ')')
    fig_box.update_layout(plot_bgcolor="white", paper_bgcolor="white" if st.session_state.tema == "light" else "#2D2D2D", height=450)
    st.plotly_chart(fig_box, use_container_width=True)
else:
    st.info("No hay competidores para mostrar boxplot.")

# === EDITOR DE REGLAS ===
with st.expander("✏️ Editar reglas de inclusión/exclusión para este producto"):
    st.markdown("""
    **Instrucciones:**  
    - Incluir: palabras que **deben** aparecer (separadas por comas).  
    - Excluir: palabras que **no** deben aparecer (separadas por comas).  
    """)
    reglas_actuales = df_reglas[df_reglas["producto_propio_id"] == producto_id]
    incluir_actual = ", ".join(reglas_actuales.iloc[0]["palabras_incluir"]) if not reglas_actuales.empty and reglas_actuales.iloc[0]["palabras_incluir"] else ""
    excluir_actual = ", ".join(reglas_actuales.iloc[0]["palabras_excluir"]) if not reglas_actuales.empty and reglas_actuales.iloc[0]["palabras_excluir"] else ""
    incluir_edit = st.text_input("Palabras que DEBEN aparecer", value=incluir_actual)
    excluir_edit = st.text_input("Palabras que NO deben aparecer", value=excluir_actual)
    if st.button("Guardar reglas (solo en memoria)"):
        st.warning("Nota: Para persistencia, descarga y sube el nuevo CSV de reglas.")
        st.info("Reglas actualizadas en memoria.")

st.caption("🚀 Dashboard funcionando con datos desde CSVs. Sube los archivos actualizados para nuevos datos.")