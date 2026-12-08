import streamlit as st
import pandas as pd
import json
import os
from datetime import datetime

st.set_page_config(page_title="Cálculo de las tarjetas del cierre del corte", layout="wide")

ARCHIVO = "datos_cierre_tarjetas.json"
CATS = [
    "Banco Atlántida", "Banco Ficohsa", "Banco BAC", "Banco Cuscatlán", "Banco Guadalupe",
    "Gastos de Nelson", "Gastos de Arnold", "Gastos de Sailing",
    "Prestado de Arnold", "Prestado de Nelson"
]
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

st.title("Cálculo de las tarjetas del cierre del corte")

registros = cargar_datos()

# Formulario para agregar nuevos movimientos
with st.expander("➕ Agregar Nuevo Movimiento", expanded=True):
    col1, col2, col3, col4, col5 = st.columns([2, 1.5, 2, 2.5, 1.5])
    with col1:
        categoria = st.selectbox("Banco / Categoría", CATS)
    with col2:
        monto = st.number_input("Cantidad (L.)", min_value=0.0, step=10.0, format="%.2f")
    with col3:
        fecha = st.date_input("Fecha", datetime.now())
        hora = st.time_input("Hora", datetime.now().time())
    with col4:
        motivo = st.text_input("¿Por qué? (Motivo)")
    with col5:
        estado = st.selectbox("Estado", ["No pagado (Debe)", "Pagado"])

    if st.button("Guardar Movimiento", type="primary", use_container_width=True):
        if monto > 0 and motivo.strip():
            dia_nombre = DIAS[fecha.weekday()]
            fecha_hora_str = f"{fecha.strftime('%Y-%m-%d')} {hora.strftime('%H:%M')}"
            registros.append({
                "Banco / Categoría": categoria,
                "Día": dia_nombre,
                "Fecha y Hora": fecha_hora_str,
                "Por qué": motivo.strip(),
                "Cantidad": float(monto),
                "Estado": estado
            })
            guardar_datos(registros)
            st.rerun()
        else:
            st.error("Ingresa una cantidad mayor a 0 y escribe el motivo.")

# Cálculo de totales
totales = {c: 0.0 for c in CATS}
total_pagado = 0.0
total_debe = 0.0

for r in registros:
    cat = r.get("Banco / Categoría", "")
    cant = float(r.get("Cantidad", 0))
    if cat in totales:
        totales[cat] += cant
    if r.get("Estado") == "Pagado":
        total_pagado += cant
    else:
        total_debe += cant

# Mostrar tarjetas de resumen
st.subheader("Resumen por Bancos, Gastos y Préstamos")
cols = st.columns(4)
items_resumen = list(totales.items()) + [("TOTAL PAGADO", total_pagado), ("TOTAL DEBE", total_debe)]

for idx, (nombre, valor) in enumerate(items_resumen):
    with cols[idx % 4]:
        st.metric(label=nombre, value=f"L. {valor:,.2f}")

st.divider()

# Tabla editable y descarga a Excel
st.subheader("Detalle de Movimientos (Haz doble clic en cualquier celda para editar)")

if registros:
    df = pd.DataFrame(registros)
    df_editado = st.data_editor(
        df,
        num_rows="dynamic",
        use_container_width=True,
        column_config={
            "Banco / Categoría": st.column_config.SelectboxColumn(options=CATS, required=True),
            "Estado": st.column_config.SelectboxColumn(options=["No pagado (Debe)", "Pagado"], required=True),
            "Cantidad": st.column_config.NumberColumn(min_value=0.0, format="L. %.2f", required=True)
        }
    )

    col_btn1, col_btn2 = st.columns(2)
    with col_btn1:
        if st.button("💾 Guardar Cambios de la Tabla", use_container_width=True):
            guardar_datos(df_editado.to_dict(orient="records"))
            st.success("Cambios guardados.")
            st.rerun()

    with col_btn2:
        csv_data = df_editado.to_csv(index=False, sep=";").encode("utf-8-sig")
        st.download_button(
            label="📥 Descargar en Excel (.csv)",
            data=csv_data,
            file_name="Calculo_tarjetas_cierre_corte.csv",
            mime="text/csv",
            use_container_width=True
        )
else:
    st.info("Aún no hay movimientos registrados. Usa el formulario de arriba para agregar el primero.")

