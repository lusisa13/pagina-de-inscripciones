from datetime import date
import hashlib
import os
import streamlit as st
from seguridad import (
    validar_comprobante,
    validar_dni,
    validar_telefono,
    validar_texto_basico,
)

# ---------------------------------------------------------
# CONFIGURACIÓN INICIAL Y CLAVE DEL PANEL PRIVADO
# ---------------------------------------------------------
# Contraseña de prueba por defecto: enduro2026
HASH_POR_DEFECTO = hashlib.sha256("enduro2026".encode()).hexdigest()
ADMIN_HASH = st.secrets.get("ADMIN_PASSWORD_HASH", HASH_POR_DEFECTO)

CARPETA_COMPROBANTES = "comprobantes_privados"
os.makedirs(CARPETA_COMPROBANTES, exist_ok=True)


# ---------------------------------------------------------
# FUNCIONES DE CATEGORÍAS Y REGLAS (ESTILO LISTAS PARALELAS)
# ---------------------------------------------------------
def inicializar_datos():
  # Si es la primera vez que carga la app, creamos las listas paralelas
  if "cat_nombres" not in st.session_state:
    st.session_state.cat_nombres = [
        "Senior A",
        "Senior B",
        "Junior A",
        "Junior B",
        "Master A",
        "Master B",
        "Master C",
        "Master D",
        "Master Principiantes",
        "Master Leyenda A",
        "Master Leyenda B",
        "Principiantes A1",
        "Principiantes A2",
        "Principiantes B (Enduro Calle)",
        "Sub-17",
        "Infantiles A1",
        "Infantiles A2",
        "Infantiles B",
    ]
    # Edad mínima que debe cumplir en el año calendario (0 = sin límite inferior)
    st.session_state.cat_edad_min = [
        0,
        0,
        0,
        0,
        35,
        40,
        45,
        50,
        35,
        58,
        58,
        0,
        0,
        0,
        15,
        12,
        12,
        0,
    ]
    # Edad máxima permitida en el año calendario (99 = sin límite superior)
    st.session_state.cat_edad_max = [
        99,
        99,
        99,
        99,
        40,
        45,
        50,
        99,
        99,
        99,
        99,
        99,
        99,
        99,
        16,
        14,
        14,
        11,
    ]
    st.session_state.cat_descripciones = [
        "Pilotos con la máxima experiencia competitiva.",
        (
            "Ex pilotos Senior y pilotos que sean un 8% más lentos como mínimo"
            " del tiempo del mejor Senior A."
        ),
        (
            "Pilotos que no tengan la experiencia conductiva para entrar en"
            " Senior A."
        ),
        (
            "Pilotos que no tengan la experiencia conductiva para entrar en"
            " Junior A y que sean un 8% más lentos."
        ),
        "Edad de 35 a 40 años cumplidos o a cumplir en el año calendario.",
        "Edad de 40 a 45 años cumplidos o a cumplir en el año calendario.",
        "Edad de 45 a 50 años cumplidos o a cumplir en el año calendario.",
        "Edad de 50 años en adelante.",
        (
            "Pilotos de más de 35 años que no hayan salido campeones en ninguna"
            " categoría (poca experiencia)."
        ),
        "Pilotos de 58 años en adelante con más experiencia competitiva.",
        "Pilotos de 58 años en adelante con menos experiencia competitiva.",
        (
            "Ex Principiantes A: pilotos con pocos años de experiencia y sin"
            " nivel para Junior B."
        ),
        (
            "Ex Principiantes B: pilotos sin experiencia competitiva y un 8%"
            " más lentos como mínimo que el mejor Principiante A1."
        ),
        (
            "Ex Enduro Calle: motos de calle transformadas para enduro (sujeto"
            " a criterio de la organización)."
        ),
        (
            "Pilotos de 15 y 16 años (no debe cumplir 17 en el transcurso del"
            " año; si cumple 17, pasa a Principiantes)."
        ),
        (
            "Pilotos de 12 a 14 años (no debe cumplir 15 en el transcurso del"
            " año, caso contrario pasa a Sub-17/Principiantes)."
        ),
        (
            "Pilotos de 12 a 14 años con motos de menor cilindrada y/o pilotos"
            " de Infantiles B de mayor calidad conductiva."
        ),
        (
            "Pilotos hasta 11 años de edad (no debe cumplir 12 en el transcurso"
            " del año, caso contrario pasa a Infantiles A)."
        ),
    ]
    st.session_state.cat_activas = [True] * len(st.session_state.cat_nombres)

  # Listas paralelas para guardar las inscripciones recibidas
  if "insc_nombre" not in st.session_state:
    st.session_state.insc_nombre = []
    st.session_state.insc_dni = []
    st.session_state.insc_tel = []
    st.session_state.insc_prov = []
    st.session_state.insc_loc = []
    st.session_state.insc_nac = []
    st.session_state.insc_cat = []
    st.session_state.insc_archivo = []
    st.session_state.insc_estado_pago = []


def calcular_edad_anio_calendario(fecha_nac):
  # En enduro se toma la edad que cumple el piloto en el año en curso
  anio_actual = date.today().year
  return anio_actual - fecha_nac.year


def validar_regla_categoria(indice_cat, fecha_nac):
  edad_calendario = calcular_edad_anio_calendario(fecha_nac)
  edad_min = st.session_state.cat_edad_min[indice_cat]
  edad_max = st.session_state.cat_edad_max[indice_cat]

  if edad_calendario < edad_min:
    return (
        False,
        (
            f"Para esta categoría necesitás tener {edad_min} años (o cumplirlos"
            f" este año). Tu edad calendario es {edad_calendario}."
        ),
    )
  if edad_calendario > edad_max:
    return (
        False,
        (
            f"Esta categoría es hasta {edad_max} años en el año calendario. Tu"
            f" edad calendario es {edad_calendario}."
        ),
    )
  return True, "OK"


# ---------------------------------------------------------
# PANTALLA 1: FORMULARIO PÚBLICO DE INSCRIPCIÓN
# ---------------------------------------------------------
def mostrar_inscripcion():
  st.title("🏍️ Inscripción - Campeonato de Enduro")
  st.write(
      "Completá tus datos para inscribirte. Revisá la descripción de cada"
      " categoría antes de confirmar."
  )

  # Filtramos solo las categorías activas
  indices_activos = []
  nombres_activos = []
  for i in range(len(st.session_state.cat_nombres)):
    if st.session_state.cat_activas[i]:
      indices_activos.append(i)
      nombres_activos.append(st.session_state.cat_nombres[i])

  # Selector de categoría fuera del form para que la descripción se actualice al instante
