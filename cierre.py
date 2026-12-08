import streamlit as st
import pandas as pd
import json, os
from datetime import datetime

st.set_page_config(page_title="Cálculo de las tarjetas del cierre del corte", layout="wide")

ARCHIVO = "datos_cierre_tarjetas.json"
CATS = [
    "Banco Atlántida", "Banco Ficohsa", "Banco BAC", "Banco Cuscatlán", "Banco Guadalupe",
    "Gastos de Nelson", "Gastos de Arnold", "Gastos de Sylin",
    "Prestado de Arnold", "Prestado de Nelson"
]
PERSONAS = ["Nelson", "Arnold", "Sylin"]
DIAS = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo"]

def cargar_datos():
    if os.path.exists(ARCHIVO):
        try:
            with open(ARCHIVO, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return []
    return []

def guardar_datos(datos):
    with open(ARCHIVO, "w", encoding="utf-8") as f:
        json.dump(datos, f, ensure_ascii=False, indent=2)

if "registros" not in st.session_state:
    st.session_state.registros = cargar_datos()

st.title("Cálculo de las tarjetas del cierre del corte")

with st.expander("📂 Cargar respaldo anterior de Excel (.csv)", expanded=False):
    archivo = st.file_uploader("Selecciona tu archivo Calculo_tarjetas_cierre_corte.csv", type=["csv"])
    if archivo is not None and st.button("Cargar datos del archivo"):
        try:
            lineas = archivo.getvalue().decode("utf-8-sig").splitlines()
            datos, leyendo = [], False
            for linea in lineas:
                p = linea.split(";")
                if len(p) >= 7 and p[0] == "Persona":
                    leyendo = True
                    continue
                if leyendo:
                    if len(p) < 7 or not p[0].strip():
                        break
                    datos.append({
                        "id": len(datos) + int(datetime.now().timestamp() * 1000),
                        "Persona": p[0].strip(), "Banco / Categoría": p[1].strip(), "Día": p[2].strip(),
                        "Fecha": p[4].strip()[:10], "Fecha y Hora": p[4].strip(), "Por qué": p[5].strip(),
                        "Cantidad": float(p[6].replace(",", ".").strip()),
                        "Estado": p[7].strip() if len(p) > 7 else "No pagado (Debe)"
                    })
            if datos:
                st.session_state.registros = datos
                guardar_datos(datos)
                st.rerun()
        except Exception as e:
            st.error(f"Error al leer archivo: {e}")

with st.expander("➕ Agregar Nuevo Movimiento", expanded=True):
    c1, c2, c3, c4, c5, c6 = st.columns([1.5, 2, 1.3, 1.8, 2.2, 1.5])
    persona = c1.selectbox("Persona", PERSONAS)
    categoria = c2.selectbox("Banco / Categoría", CATS)
    monto = c3.number_input("Cantidad (L.)", min_value=0.0, step=10.0, format="%.2f")
    fecha = c4.date_input("Fecha", datetime.now())
    hora = c4.time_input("Hora", datetime.now().time())
    motivo = c5.text_input("¿Por qué? (Motivo)")
    estado = c6.selectbox("Estado", ["No pagado (Debe)", "Pagado"])

    if st.button("Guardar Movimiento", type="primary", use_container_width=True):
        if monto > 0 and motivo.strip():
            f_str = fecha.strftime('%Y-%m-%d')
            st.session_state.registros.append({
                "id": int(datetime.now().timestamp() * 1000), "Persona": persona,
                "Banco / Categoría": categoria, "Día": DIAS[fecha.weekday()],
                "Fecha": f_str, "Fecha y Hora": f"{f_str} {hora.strftime('%H:%M')}",
                "Por qué": motivo.strip(), "Cantidad": float(monto), "Estado": estado
            })
            guardar_datos(st.session_state.registros)
            st.rerun()
        else:
            st.error("Ingresa una cantidad mayor a 0 y escribe el motivo.")

st.divider()
st.subheader("🔍 Filtrar por Persona y Día Guardado")
fc1, fc2 = st.columns(2)
filtro_persona = fc1.selectbox("Seleccionar Persona:", ["Todas"] + PERSONAS)
fechas_guardadas = sorted(list(set(r["Fecha"] for r in st.session_state.registros if r.get("Fecha"))), reverse=True)
filtro_fecha = fc2.selectbox("Seleccionar Fecha / Día guardado:", ["Todos los días"] + fechas_guardadas)

filtrados = [
    r for r in st.session_state.registros
    if (filtro_persona == "Todas" or r["Persona"] == filtro_persona)
    and (filtro_fecha == "Todos los días" or r["Fecha"] == filtro_fecha)
]

totales = {c: 0.0 for c in CATS}
pagado, debe = 0.0, 0.0
for r in filtrados:
    if r["Banco / Categoría"] in totales:
        totales[r["Banco / Categoría"]] += float(r["Cantidad"])
    if r["Estado"] == "Pagado":
        pagado += float(r["Cantidad"])
    else:
        debe += float(r["Cantidad"])

st.subheader("Resumen por Bancos, Gastos y Préstamos")
cols = st.columns(4)
resumen = list(totales.items()) + [("TOTAL PAGADO", pagado), ("TOTAL DEBE", debe)]
for idx, (nom, val) in enumerate(resumen):
    cols[idx % 4].metric(label=nom, value=f"L. {val:,.2f}")

st.divider()

if filtrados:
    st.subheader("✏️ Corregir, Cambiar Estado (Pagado/Debe) o Borrar")
    opciones = [f"{i+1}. [{r['Persona']}] {r['Banco / Categoría']} | L. {r['Cantidad']:.2f} | {r['Fecha y Hora']} | {r['Por qué']} ({r['Estado']})" for i, r in enumerate(filtrados)]
    sel = st.selectbox("Selecciona el movimiento:", range(len(filtrados)), format_func=lambda x: opciones[x])
    reg_sel = filtrados[sel]
    real_idx = st.session_state.registros.index(reg_sel)

    e0, e1, e2, e3, e4 = st.columns([1.5, 2, 1.3, 2.2, 1.5])
    n_per = e0.selectbox("Cambiar Persona", PERSONAS, index=PERSONAS.index(reg_sel["Persona"]) if reg_sel["Persona"] in PERSONAS else 0, key="ep")
    n_cat = e1.selectbox("Cambiar Banco / Categoría", CATS, index=CATS.index(reg_sel["Banco / Categoría"]) if reg_sel["Banco / Categoría"] in CATS else 0, key="ec")
    n_mon = e2.number_input("Cambiar Cantidad (L.)", min_value=0.0, value=float(reg_sel["Cantidad"]), step=10.0, format="%.2f", key="em")
    n_mot = e3.text_input("Cambiar ¿Por qué?", value=reg_sel["Por qué"], key="et")
    n_est = e4.selectbox("Cambiar Estado", ["No pagado (Debe)", "Pagado"], index=0 if reg_sel["Estado"] == "No pagado (Debe)" else 1, key="es")

    b1, b2, b3 = st.columns(3)
    if b1.button("💾 Guardar Corrección", use_container_width=True):
        st.session_state.registros[real_idx].update({"Persona": n_per, "Banco / Categoría": n_cat, "Cantidad": float(n_mon), "Por qué": n_mot.strip(), "Estado": n_est})
        guardar_datos(st.session_state.registros)
        st.rerun()
    txt_est = "✅ Marcar como PAGADO" if reg_sel["Estado"] != "Pagado" else "🔴 Marcar como DEBE"
    if b2.button(txt_est, use_container_width=True):
        st.session_state.registros[real_idx]["Estado"] = "Pagado" if reg_sel["Estado"] != "Pagado" else "No pagado (Debe)"
        guardar_datos(st.session_state.registros)
        st.rerun()
    if b3.button("🗑️ Borrar Movimiento", use_container_width=True):
        st.session_state.registros.pop(real_idx)
        guardar_datos(st.session_state.registros)
        st.rerun()

    st.divider()
    st.subheader("Detalle de Movimientos")
    df_vista = pd.DataFrame(filtrados)[["Persona", "Banco / Categoría", "Día", "Fecha y Hora", "Por qué", "Cantidad", "Estado"]]
    st.dataframe(df_vista, use_container_width=True, hide_index=True)

    lineas_xl = ["Cálculo de las tarjetas del cierre del corte", "", "Persona;Banco / Categoría;Día;Fecha;Fecha y Hora;Por qué;Cantidad;Estado"]
    for r in filtrados:
        lineas_xl.append(f"{r['Persona']};{r['Banco / Categoría']};{r['Día']};{r['Fecha']};{r['Fecha y Hora']};{r['Por qué']};{r['Cantidad']:.2f};{r['Estado']}")
    lineas_xl += ["", "RESUMEN DE TOTALES;MONTO"] + [f"{n};{v:.2f}" for n, v in resumen]

    st.download_button("📥 Generar y Descargar Documento Excel (.csv) con Todo el Resumen", data="\n".join(lineas_xl).encode("utf-8-sig"), file_name="Calculo_tarjetas_cierre_corte.csv", mime="text/csv", type="primary", use_container_width=True)
else:
    st.info("No hay movimientos registrados todavía. Agrega tus movimientos arriba y al final descarga el documento en Excel.")






