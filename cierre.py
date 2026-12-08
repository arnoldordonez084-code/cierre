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
PERSONAS = ["Nelson", "Arnold", "Sailing"]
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

# Casillas de selección (Filtros por Persona y por Fecha/Día guardado)
st.subheader("🔍 Filtrar por Persona y Día Guardado")
f_col1, f_col2 = st.columns(2)

with f_col1:
    filtro_persona = st.selectbox("Seleccionar Persona:", ["Todas"] + PERSONAS)

fechas_guardadas = sorted(list(set(r.get("Fecha", r.get("Fecha y Hora", "")[:10]) for r in registros if r.get("Fecha") or r.get("Fecha y Hora"))), reverse=True)
with f_col2:
    filtro_fecha = st.selectbox("Seleccionar Fecha / Día guardado:", ["Todos los días"] + fechas_guardadas)

# Aplicar filtros para mostrar resultados
registros_filtrados = []
for r in registros:
    pers_reg = r.get("Persona", "Sin asignar")
    fec_reg = r.get("Fecha", r.get("Fecha y Hora", "")[:10])
    cumple_persona = (filtro_persona == "Todas") or (pers_reg == filtro_persona)
    cumple_fecha = (filtro_fecha == "Todos los días") or (fec_reg == filtro_fecha)
    if cumple_persona and cumple_fecha:
        registros_filtrados.append(r)

# Cálculo de totales según la selección
totales = {c: 0.0 for c in CATS}
total_pagado = 0.0
total_debe = 0.0

for r in registros_filtrados:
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

# Sección para Corregir, Cambiar Estado o Borrar cualquier movimiento
if registros_filtrados:
    st.subheader("✏️ Corregir, Cambiar Estado (Pagado/Debe) o Borrar")
    opciones_reg = [
        f"{i+1}. [{r.get('Persona', 'N/A')}] {r['Banco / Categoría']} | L. {r['Cantidad']:.2f} | {r['Fecha y Hora']} | {r['Por qué']} ({r['Estado']})"
        for i, r in enumerate(registros_filtrados)
    ]
    sel_idx = st.selectbox("Selecciona el movimiento que quieres modificar o eliminar:", range(len(registros_filtrados)), format_func=lambda x: opciones_reg[x])
    reg_sel = registros_filtrados[sel_idx]
    real_idx = registros.index(reg_sel)

    c_ed0, c_ed1, c_ed2, c_ed3, c_ed4 = st.columns([1.5, 2, 1.3, 2.2, 1.5])
    with c_ed0:
        pers_actual = reg_sel.get("Persona", PERSONAS[0])
        nueva_persona = st.selectbox("Cambiar Persona", PERSONAS, index=PERSONAS.index(pers_actual) if pers_actual in PERSONAS else 0, key="ed_per")
    with c_ed1:
        nueva_cat = st.selectbox("Cambiar Banco / Categoría", CATS, index=CATS.index(reg_sel["Banco / Categoría"]) if reg_sel["Banco / Categoría"] in CATS else 0, key="ed_cat")
    with c_ed2:
        nuevo_monto = st.number_input("Cambiar Cantidad (L.)", min_value=0.0, value=float(reg_sel["Cantidad"]), step=10.0, format="%.2f", key="ed_mon")
    with c_ed3:
        nuevo_motivo = st.text_input("Cambiar ¿Por qué?", value=reg_sel["Por qué"], key="ed_mot")
    with c_ed4:
        nuevo_estado = st.selectbox("Cambiar Estado", ["No pagado (Debe)", "Pagado"], index=0 if reg_sel["Estado"] == "No pagado (Debe)" else 1, key="ed_est")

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
        texto_toggle = "✅ Marcar como PAGADO" if reg_sel["Estado"] != "Pagado" else "🔴 Marcar como DEBE"
        if st.button(texto_toggle, use_container_width=True):
            registros[real_idx]["Estado"] = "Pagado" if reg_sel["Estado"] != "Pagado" else "No pagado (Debe)"
            guardar_datos(registros)
            st.rerun()
    with b3:
        if st.button("🗑️ Borrar Movimiento", use_container_width=True):
            registros.pop(real_idx)
            guardar_datos(registros)
            st.rerun()

    st.divider()

    # Tabla general y descarga a Excel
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

     
