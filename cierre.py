import streamlit as st
from streamlit_gsheets import GSheetsConnection
import pandas as pd
from datetime import datetime

st.set_page_config(page_title="Cálculo de las tarjetas del cierre del corte", layout="wide")

CATS = [
    "Banco Atlántida", "Banco Ficohsa", "Banco BAC", "Banco Cuscatlán", "Banco Guadalupe",
    "Gastos de Nelson", "Gastos de Arnold", "Gastos de Sailing",
    "Prestado de Arnold", "Prestado de Nelson"
]
PERSONAS = ["Nelson", "Arnold", "Sailing"]
DIAS = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo"]
COLUMNAS = ["id", "Persona", "Banco / Categoría", "Día", "Fecha", "Fecha y Hora", "Por qué", "Cantidad", "Estado"]

conn = st.connection("gsheets", type=GSheetsConnection)

def cargar_datos():
    try:
        df = conn.read(ttl=0)
        if df is None or df.empty:
            return []
        df = df.dropna(how="all")
        return df.to_dict(orient="records")
    except Exception:
        return []

def guardar_datos(datos):
    df = pd.DataFrame(datos, columns=COLUMNAS)
    conn.update(data=df)

st.title("Cálculo de las tarjetas del cierre del corte")

registros = cargar_datos()

with st.expander("➕ Agregar Nuevo Movimiento", expanded=True):
    col1, col2, col3, col4, col5, col6 = st.columns([1.5, 2, 1.3, 1.8, 2.2, 1.5])
    with col1:
        persona = st.selectbox("Persona", PERSONAS)
    with col2:
        categoria = st.selectbox("Banco / Categoría", CATS)
    with col3:
        monto = st.number_input("Cantidad (L.)", min_value=0.0, step=10.0, format="%.2f")
    with col4:
        fecha = st.date_input("Fecha", datetime.now())
        hora = st.time_input("Hora", datetime.now().time())
    with col5:
        motivo = st.text_input("¿Por qué? (Motivo)")
    with col6:
        estado = st.selectbox("Estado", ["No pagado (Debe)", "Pagado"])

    if st.button("Guardar Movimiento", type="primary", use_container_width=True):
        if monto > 0 and motivo.strip():
            dia_nombre = DIAS[fecha.weekday()]
            fecha_solo_str = fecha.strftime('%Y-%m-%d')
            fecha_hora_str = f"{fecha_solo_str} {hora.strftime('%H:%M')}"
            registros.append({
                "id": int(datetime.now().timestamp() * 1000),
                "Persona": persona,
                "Banco / Categoría": categoria,
                "Día": dia_nombre,
                "Fecha": fecha_solo_str,
                "Fecha y Hora": fecha_hora_str,
                "Por qué": motivo.strip(),
                "Cantidad": float(monto),
                "Estado": estado
            })
            guardar_datos(registros)
            st.rerun()
        else:
            st.error("Ingresa una cantidad mayor a 0 y escribe el motivo.")

st.divider()

st.subheader("🔍 Filtrar por Persona y Día Guardado")
f_col1, f_col2 = st.columns(2)

with f_col1:
    filtro_persona = st.selectbox("Seleccionar Persona:", ["Todas"] + PERSONAS)

fechas_guardadas = sorted(list(set(str(r.get("Fecha", "")) for r in registros if r.get("Fecha"))), reverse=True)
with f_col2:
    filtro_fecha = st.selectbox("Seleccionar Fecha / Día guardado:", ["Todos los días"] + fechas_guardadas)

registros_filtrados = []
for r in registros:
    pers_reg = str(r.get("Persona", "Sin asignar"))
    fec_reg = str(r.get("Fecha", ""))
    cumple_persona = (filtro_persona == "Todas") or (pers_reg == filtro_persona)
    cumple_fecha = (filtro_fecha == "Todos los días") or (fec_reg == filtro_fecha)
    if cumple_persona and cumple_fecha:
        registros_filtrados.append(r)

totales = {c: 0.0 for c in CATS}
total_pagado = 0.0
total_debe = 0.0

for r in registros_filtrados:
    cat = str(r.get("Banco / Categoría", ""))
    cant = float(r.get("Cantidad", 0))
    if cat in totales:
        totales[cat] += cant
    if str(r.get("Estado", "")) == "Pagado":
        total_pagado += cant
    else:
        total_debe += cant

st.subheader("Resumen por Bancos, Gastos y Préstamos")
cols = st.columns(4)
items_resumen = list(totales.items()) + [("TOTAL PAGADO", total_pagado), ("TOTAL DEBE", total_debe)]

for idx, (nombre, valor) in enumerate(items_resumen):
    with cols[idx % 4]:
        st.metric(label=nombre, value=f"L. {valor:,.2f}")

st.divider()

if registros_filtrados:
    st.subheader("✏️ Corregir, Cambiar Estado (Pagado/Debe) o Borrar")
    opciones_reg = [
        f"{i+1}. [{r.get('Persona', 'N/A')}] {r['Banco / Categoría']} | L. {float(r['Cantidad']):.2f} | {r['Fecha y Hora']} | {r['Por qué']} ({r['Estado']})"
        for i, r in enumerate(registros_filtrados)
    ]
    sel_idx = st.selectbox("Selecciona el movimiento que quieres modificar o eliminar:", range(len(registros_filtrados)), format_func=lambda x: opciones_reg[x])
    reg_sel = registros_filtrados[sel_idx]
    real_idx = registros.index(reg_sel)

    c_ed0, c_ed1, c_ed2, c_ed3, c_ed4 = st.columns([1.5, 2, 1.3, 2.2, 1.5])
    with c_ed0:
        pers_actual = str(reg_sel.get("Persona", PERSONAS[0]))
        nueva_persona = st.selectbox("Cambiar Persona", PERSONAS, index=PERSONAS.index(pers_actual) if pers_actual in PERSONAS else 0, key="ed_per")
    with c_ed1:
        cat_actual = str(reg_sel.get("Banco / Categoría", CATS[0]))
        nueva_cat = st.selectbox("Cambiar Banco / Categoría", CATS, index=CATS.index(cat_actual) if cat_actual in CATS else 0, key="ed_cat")
    with c_ed2:
        nuevo_monto = st.number_input("Cambiar Cantidad (L.)", min_value=0.0, value=float(reg_sel["Cantidad"]), step=10.0, format="%.2f", key="ed_mon")
    with c_ed3:
        nuevo_motivo = st.text_input("Cambiar ¿Por qué?", value=str(reg_sel["Por qué"]), key="ed_mot")
    with c_ed4:
        est_actual = str(reg_sel.get("Estado", "No pagado (Debe)"))
        nuevo_estado = st.selectbox("Cambiar Estado", ["No pagado (Debe)", "Pagado"], index=0 if est_actual == "No pagado (Debe)" else 1, key="ed_est")

    b1, b2, b3 = st.columns(3)
    with b1:
        if st.button("💾 Guardar Corrección", use_container_width=True):
            registros[real_idx]["Persona"] = nueva_persona
            registros[real_idx]["Banco / Categoría"] = nueva_cat
            registros[real_idx]["Cantidad"] = float(nuevo_monto)
            registros[real_idx]["Por qué"] = nuevo_motivo.strip()
            registros[real_idx]["Estado"] = nuevo_estado
            guardar_datos(registros)
            st.success("Movimiento actualizado.")
            st.rerun()
    with b2:
        texto_toggle = "✅ Marcar como PAGADO" if str(reg_sel["Estado"]) != "Pagado" else "🔴 Marcar como DEBE"
        if st.button(texto_toggle, use_container_width=True):
            registros[real_idx]["Estado"] = "Pagado" if str(reg_sel["Estado"]) != "Pagado" else "No pagado (Debe)"
            guardar_datos(registros)
            st.rerun()
    with b3:
        if st.button("🗑️ Borrar Movimiento", use_container_width=True):
            registros.pop(real_idx)
            guardar_datos(registros)
            st.rerun()

    st.divider()

    st.subheader("Detalle de Movimientos Seleccionados")
    df = pd.DataFrame(registros_filtrados).drop(columns=["id", "Fecha"], errors="ignore")
    st.dataframe(df, use_container_width=True, hide_index=True)

    csv_data = df.to_csv(index=False, sep=";").encode("utf-8-sig")
    st.download_button(
        label="📥 Descargar Selección en Excel (.csv)",
        data=csv_data,
        file_name="Calculo_tarjetas_cierre_corte.csv",
        mime="text/csv",
        use_container_width=True
    )
else:
    st.info("No hay movimientos registrados para la persona o fecha seleccionada.")

