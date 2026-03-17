
import math
import streamlit as st
import pandas as pd

st.set_page_config(page_title="Cotizador Carpintería Web", layout="wide")

DEFAULT_CONFIG = {
    "placa_basica_18": 45.0,
    "placa_premium_18": 85.0,
    "placa_enchapado_18": 220.0,
    "placa_6": 40.0,
    "placa_area_melamina_m2": 2.60 * 1.83,
    "placa_area_enchapado_m2": 2.60 * 1.80,
    "desperdicio_melamina": 1.15,
    "desperdicio_enchapado": 1.25,
    "canto_abs_m": 2.0,
    "guia_comun": 10.0,
    "guia_freno": 22.0,
    "guia_premium": 45.0,
    "bisagra_freno": 3.0,
    "laqueado_m2": 120.0,
    "lustre_m2": 95.0,
    "gastos_fijos_mensuales": 3000.0,
    "costo_operario_dia": 100.0,
    "trabajos_mes": 20.0,
    "margen_basico": 0.25,
    "margen_estandar": 0.35,
    "margen_bueno": 0.45,
    "margen_premium": 0.60,
}

GUIAS = {"Común":"guia_comun","Con freno":"guia_freno","Premium / Blum":"guia_premium"}
MATERIALES = ["Melamina básica","Melamina premium","Enchapado"]
DISENOS = ["Solo barrote","Mixto","Solo estantes"]
DOBLES = ["Ninguno","Laterales","Tapa","Piso","Estantes fijos","Estantes regulables","Frentes / puertas","Divisiones verticales","Todo"]

if "config" not in st.session_state:
    st.session_state.config = DEFAULT_CONFIG.copy()
if "muebles" not in st.session_state:
    st.session_state.muebles = []

cfg = st.session_state.config

def ceil_div(a, b):
    return int(math.ceil(a / b)) if b else 0

def calcular(item, cfg):
    ancho_m = item["ancho_cm"] / 100
    alto_m = item["alto_cm"] / 100
    prof_m = item["prof_cm"] / 100
    area_frontal = ancho_m * alto_m

    if item["diseno"] == "Solo barrote":
        divisiones, est_fijos, est_reg, modulos = 0, 2, 0, 1
    elif item["diseno"] == "Mixto":
        divisiones, est_fijos, est_reg, modulos = 1, 2, 4, 2
    else:
        divisiones, est_fijos, est_reg, modulos = 1, 2, 8, 2

    ancho_util = ancho_m / modulos
    area_laterales = 2 * alto_m * prof_m
    area_tapa_piso = 2 * ancho_m * prof_m
    area_divisiones = divisiones * alto_m * prof_m
    area_est_fijos = est_fijos * ancho_util * prof_m
    area_est_reg = est_reg * ancho_util * prof_m
    area_caj_18 = item["cajones"] * 0.29
    area_zap_18 = item["zapateras"] * 0.29
    area_caj_6 = item["cajones"] * 0.31
    area_zap_6 = item["zapateras"] * 0.31
    area_puertas = area_frontal if item["tiene_puertas"] else 0

    extra = 0
    d = item["dobles"]
    if d == "Laterales":
        extra += area_laterales
    elif d == "Tapa":
        extra += ancho_m * prof_m
    elif d == "Piso":
        extra += ancho_m * prof_m
    elif d == "Estantes fijos":
        extra += area_est_fijos
    elif d == "Estantes regulables":
        extra += area_est_reg
    elif d == "Frentes / puertas":
        extra += area_puertas
    elif d == "Divisiones verticales":
        extra += area_divisiones
    elif d == "Todo":
        extra += area_laterales + area_tapa_piso + area_divisiones + area_est_fijos + area_est_reg + area_puertas

    if item["material"] == "Enchapado":
        placa_area = cfg["placa_area_enchapado_m2"]
        precio_placa = cfg["placa_enchapado_18"]
        desperdicio = cfg["desperdicio_enchapado"] + (0.05 if item["respetar_veta"] else 0)
    else:
        placa_area = cfg["placa_area_melamina_m2"]
        precio_placa = cfg["placa_basica_18"] if item["material"] == "Melamina básica" else cfg["placa_premium_18"]
        desperdicio = cfg["desperdicio_melamina"]

    area_18 = (area_laterales + area_tapa_piso + area_divisiones + area_est_fijos + area_est_reg + area_caj_18 + area_zap_18 + area_puertas + extra) * desperdicio
    placas_18 = ceil_div(area_18, placa_area)
    costo_18 = placas_18 * precio_placa

    area_6 = (area_frontal + area_caj_6 + area_zap_6) * cfg["desperdicio_melamina"]
    placas_6 = ceil_div(area_6, cfg["placa_area_melamina_m2"])
    costo_6 = placas_6 * cfg["placa_6"]

    precio_guia = cfg[GUIAS[item["guias"]]]
    costo_guias = (item["cajones"] + item["zapateras"]) * precio_guia

    bisagras = item["cantidad_puertas"] * (5 if item["alto_cm"] >= 260 else 4) if item["tiene_puertas"] else 0
    costo_bisagras = bisagras * cfg["bisagra_freno"]

    metros_canto = (2 * alto_m * 2) + 2 * ancho_m + item["cajones"] * 4 + item["zapateras"] * 4
    if item["tiene_puertas"] and item["cantidad_puertas"] > 0:
        ancho_puerta = ancho_m / item["cantidad_puertas"]
        metros_canto += item["cantidad_puertas"] * (2 * alto_m + 2 * ancho_puerta)
    costo_canto = metros_canto * cfg["canto_abs_m"]

    costo_acabado = 0
    if item["acabado"] == "Laqueado":
        costo_acabado = item["m2_acabado"] * cfg["laqueado_m2"]
    elif item["acabado"] == "Lustre":
        costo_acabado = item["m2_acabado"] * cfg["lustre_m2"]

    costo_materiales = costo_18 + costo_6 + costo_guias + costo_bisagras + costo_canto + costo_acabado
    costo_mo = cfg["costo_operario_dia"] * (
        item["operarios_fabricacion"] * item["dias_fabricacion"] +
        item["operarios_instalacion"] * item["dias_instalacion"]
    )
    costo_fijo = cfg["gastos_fijos_mensuales"] / cfg["trabajos_mes"]
    costo_total = costo_materiales + costo_mo + costo_fijo

    return {
        "Nombre": item["nombre"],
        "Ambiente": item["ambiente"],
        "Material": item["material"],
        "Ancho cm": item["ancho_cm"],
        "Alto cm": item["alto_cm"],
        "Prof. cm": item["prof_cm"],
        "Placas 18": placas_18,
        "Placas 6": placas_6,
        "Costo materiales": costo_materiales,
        "Costo mano obra": costo_mo,
        "Costo fijo": costo_fijo,
        "Costo total": costo_total,
        "Básico": costo_total * (1 + cfg["margen_basico"]),
        "Estándar": costo_total * (1 + cfg["margen_estandar"]),
        "Bueno": costo_total * (1 + cfg["margen_bueno"]),
        "Premium": costo_total * (1 + cfg["margen_premium"]),
    }

st.sidebar.title("Configuración")
for key, label in [
    ("placa_basica_18","Placa básica 18 mm"),
    ("placa_premium_18","Placa premium 18 mm"),
    ("placa_enchapado_18","Placa enchapada 18 mm"),
    ("placa_6","Placa 6 mm"),
    ("canto_abs_m","Canto ABS por metro"),
    ("guia_comun","Guía común"),
    ("guia_freno","Guía con freno"),
    ("guia_premium","Guía premium / Blum"),
    ("bisagra_freno","Bisagra con freno"),
    ("laqueado_m2","Laqueado por m²"),
    ("lustre_m2","Lustre por m²"),
    ("gastos_fijos_mensuales","Gastos fijos mensuales"),
    ("costo_operario_dia","Costo por operario por día"),
    ("trabajos_mes","Trabajos por mes"),
]:
    cfg[key] = st.sidebar.number_input(label, min_value=0.0, value=float(cfg[key]), step=1.0)

st.title("Cotizador Carpintería Web")
tab1, tab2, tab3 = st.tabs(["Subir plano", "Cargar muebles", "Cotización"])

with tab1:
    archivo = st.file_uploader("Subí PDF, imagen o exportación de SketchUp", type=["pdf","png","jpg","jpeg"])
    if archivo:
        st.success(f"Archivo cargado: {archivo.name}")
    st.info("En esta versión el archivo se carga y la lectura automática queda como etapa siguiente.")

with tab2:
    with st.form("mueble"):
        c1, c2, c3 = st.columns(3)
        with c1:
            nombre = st.text_input("Nombre del mueble", "Vestidor dormitorio")
            ambiente = st.text_input("Ambiente", "Dormitorio")
            ancho_cm = st.number_input("Ancho (cm)", 0, 10000, 140)
            alto_cm = st.number_input("Alto (cm)", 0, 10000, 280)
            prof_cm = st.number_input("Profundidad (cm)", 0, 10000, 60)
        with c2:
            material = st.selectbox("Material", MATERIALES, index=1)
            respetar_veta = st.selectbox("Respetar veta", ["No","Sí"], index=0) == "Sí"
            diseno = st.selectbox("Diseño interior", DISENOS, index=1)
            cajones = st.number_input("Cajones", 0, 50, 4)
            zapateras = st.number_input("Zapateras", 0, 50, 4)
        with c3:
            guias = st.selectbox("Guías", list(GUIAS.keys()), index=1)
            tiene_puertas = st.selectbox("¿Tiene puertas?", ["No","Sí"], index=0) == "Sí"
            cantidad_puertas = st.number_input("Cantidad puertas", 0, 20, 0)
            acabado = st.selectbox("Acabado", ["Ninguno","Laqueado","Lustre"], index=0)
            m2_acabado = st.number_input("m² vistos acabado", 0.0, 1000.0, 0.0, 0.1)
        dobles = st.selectbox("Dobles espesores", DOBLES, index=0)

        st.markdown("**Mano de obra**")
        m1, m2 = st.columns(2)
        with m1:
            operarios_fabricacion = st.number_input("Operarios fabricación", 0.0, 20.0, 2.0, 1.0)
            dias_fabricacion = st.number_input("Días fabricación", 0.0, 60.0, 1.0, 0.5)
        with m2:
            operarios_instalacion = st.number_input("Operarios instalación", 0.0, 20.0, 2.0, 1.0)
            dias_instalacion = st.number_input("Días instalación", 0.0, 60.0, 0.5, 0.5)

        if st.form_submit_button("Agregar mueble"):
            st.session_state.muebles.append({
                "nombre": nombre,
                "ambiente": ambiente,
                "ancho_cm": ancho_cm,
                "alto_cm": alto_cm,
                "prof_cm": prof_cm,
                "material": material,
                "respetar_veta": respetar_veta,
                "diseno": diseno,
                "cajones": cajones,
                "zapateras": zapateras,
                "guias": guias,
                "tiene_puertas": tiene_puertas,
                "cantidad_puertas": cantidad_puertas if tiene_puertas else 0,
                "acabado": acabado,
                "m2_acabado": m2_acabado if acabado != "Ninguno" else 0,
                "dobles": dobles,
                "operarios_fabricacion": operarios_fabricacion,
                "dias_fabricacion": dias_fabricacion,
                "operarios_instalacion": operarios_instalacion,
                "dias_instalacion": dias_instalacion,
            })
            st.success("Mueble agregado.")

    if st.session_state.muebles:
        st.dataframe(pd.DataFrame(st.session_state.muebles), use_container_width=True)
        if st.button("Borrar todos"):
            st.session_state.muebles = []
            st.rerun()

with tab3:
    if not st.session_state.muebles:
        st.info("Primero cargá al menos un mueble.")
    else:
        rows = [calcular(m, cfg) for m in st.session_state.muebles]
        df = pd.DataFrame(rows)
        st.dataframe(df, use_container_width=True)

        total_cost = df["Costo total"].sum()
        total_std = df["Estándar"].sum()
        total_prem = df["Premium"].sum()

        c1, c2, c3 = st.columns(3)
        c1.metric("Costo total proyecto", f"USD {total_cost:,.2f}")
        c2.metric("Venta estándar", f"USD {total_std:,.2f}")
        c3.metric("Venta premium", f"USD {total_prem:,.2f}")

        csv = df.to_csv(index=False).encode("utf-8")
        st.download_button("Descargar CSV", csv, "cotizacion_proyecto.csv", "text/csv")

st.caption("Versión prototipo web con material enchapado incorporado.")
