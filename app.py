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
ADMIN_HASH = HASH_POR_DEFECTO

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
  cat_elegida_nombre = st.selectbox("Categoría a inscribirse", nombres_activos)
  indice_real = indices_activos[nombres_activos.index(cat_elegida_nombre)]

  # Pequeña descripción guía para el piloto
  st.info(
      f"**Descripción de {cat_elegida_nombre}:**\n\n"
      f"{st.session_state.cat_descripciones[indice_real]}"
  )

  with st.form("form_inscripcion", clear_on_submit=True):
    nombre = st.text_input("Nombre y Apellido")
    dni = st.text_input("DNI (sin puntos)")
    telefono = st.text_input("Teléfono / WhatsApp")
    provincia = st.text_input("Provincia", value="Catamarca")
    localidad = st.text_input("Localidad")
    fecha_nac = st.date_input(
        "Fecha de nacimiento",
        min_value=date(1940, 1, 1),
        max_value=date.today(),
    )
    comprobante = st.file_uploader(
        "Adjuntar comprobante de pago (opcional - JPG, PNG o PDF - máx 5 MB)",
        type=["jpg", "jpeg", "png", "pdf"],
    )

    enviar = st.form_submit_button("Enviar Inscripción")

  if enviar:
    errores = []

    if not validar_texto_basico(nombre, 3):
      errores.append("Ingresá un nombre y apellido válidos.")
    if not validar_dni(dni):
      errores.append("El DNI debe tener 7 u 8 números, sin puntos.")
    if not validar_telefono(telefono):
      errores.append("El teléfono ingresado no es válido.")
    if not validar_texto_basico(provincia, 2) or not validar_texto_basico(
        localidad, 2
    ):
      errores.append("Completá provincia y localidad.")

    # Validar regla de edad de la categoría elegida
    ok_cat, msg_cat = validar_regla_categoria(indice_real, fecha_nac)
    if not ok_cat:
      errores.append(msg_cat)

    # Comprobante opcional: si subió archivo, lo validamos por bytes reales
    datos_arch = None
    nombre_seguro = "Sin comprobante"
    estado_pago = "Pendiente de pago"

    if comprobante is not None:
      ok_arch, msg_arch, datos_arch, nombre_seguro = validar_comprobante(
          comprobante
      )
      if not ok_arch:
        errores.append(msg_arch)
      else:
        estado_pago = "Comprobante enviado"

    if len(errores) > 0:
      for e in errores:
        st.error(e)
    else:
      # Solo guardamos el archivo si el piloto adjuntó uno
      if datos_arch is not None:
        ruta_guardado = os.path.join(CARPETA_COMPROBANTES, nombre_seguro)
        with open(ruta_guardado, "wb") as f:
          f.write(datos_arch)

      # Guardamos en las listas paralelas
      st.session_state.insc_nombre.append(nombre.strip())
      st.session_state.insc_dni.append(dni.strip())
      st.session_state.insc_tel.append(telefono.strip())
      st.session_state.insc_prov.append(provincia.strip())
      st.session_state.insc_loc.append(localidad.strip())
      st.session_state.insc_nac.append(str(fecha_nac))
      st.session_state.insc_cat.append(cat_elegida_nombre)
      st.session_state.insc_archivo.append(nombre_seguro)
      st.session_state.insc_estado_pago.append(estado_pago)

      if estado_pago == "Pendiente de pago":
        st.success(
            f"¡Inscripción registrada en {cat_elegida_nombre}! Quedó como"
            " **Pendiente de pago**."
        )
      else:
        st.success(
            f"¡Inscripción registrada en {cat_elegida_nombre} con comprobante"
            " enviado!"
        )


# ---------------------------------------------------------
# PANTALLA 2: PANEL PRIVADO (SOLO ADMINISTRADOR)
# ---------------------------------------------------------
def mostrar_panel_privado():
  st.title("🔒 Panel Privado de Administración")

  if "admin_logueado" not in st.session_state:
    st.session_state.admin_logueado = False

  if not st.session_state.admin_logueado:
    clave = st.text_input("Contraseña de acceso", type="password")
    if st.button("Ingresar"):
      hash_ingresado = hashlib.sha256(clave.encode()).hexdigest()
      if hash_ingresado == ADMIN_HASH:
        st.session_state.admin_logueado = True
        st.rerun()
      else:
        st.error("Contraseña incorrecta.")
    return

  if st.button("Cerrar sesión"):
    st.session_state.admin_logueado = False
    st.rerun()

  tab1, tab2 = st.tabs(["Editar Reglas de Categorías", "Ver Inscriptos"])

  with tab1:
    st.subheader("Modificar categoría existente")
    indice = st.selectbox(
        "Seleccioná la categoría",
        range(len(st.session_state.cat_nombres)),
        format_func=lambda i: st.session_state.cat_nombres[i],
    )

    nuevo_min = st.number_input(
        "Edad mínima (año calendario, 0 = sin límite)",
        0,
        99,
        st.session_state.cat_edad_min[indice],
    )
    nuevo_max = st.number_input(
        "Edad máxima (año calendario, 99 = sin límite)",
        0,
        99,
        st.session_state.cat_edad_max[indice],
    )
    nueva_desc = st.text_area(
        "Descripción guía para el piloto",
        st.session_state.cat_descripciones[indice],
    )
    activa = st.checkbox(
        "Categoría visible/activa", st.session_state.cat_activas[indice]
    )

    if st.button("Guardar cambios"):
      st.session_state.cat_edad_min[indice] = nuevo_min
      st.session_state.cat_edad_max[indice] = nuevo_max
      st.session_state.cat_descripciones[indice] = nueva_desc
      st.session_state.cat_activas[indice] = activa
      st.success("Reglas actualizadas correctamente.")

  with tab2:
    st.subheader("Pilotos inscriptos")
    total = len(st.session_state.insc_nombre)
    if total == 0:
      st.write("Todavía no hay inscripciones cargadas.")
    else:
      for i in range(total):
        estado = st.session_state.insc_estado_pago[i]
        st.write(
            f"**{i + 1}. {st.session_state.insc_nombre[i]}** | "
            f"DNI: {st.session_state.insc_dni[i]} | "
            f"Cat: {st.session_state.insc_cat[i]} | "
            f"Estado: **{estado}** | "
            f"Tel: {st.session_state.insc_tel[i]} | "
            f"{st.session_state.insc_loc[i]}, {st.session_state.insc_prov[i]}"
        )


# ---------------------------------------------------------
# MENÚ PRINCIPAL
# ---------------------------------------------------------
def principal():
  st.set_page_config(page_title="Inscripciones Enduro", page_icon="🏍️")
  inicializar_datos()

  opcion = st.sidebar.radio(
      "Menú", ["Formulario de Inscripción", "Panel Privado (Admin)"]
  )
  if opcion == "Formulario de Inscripción":
    mostrar_inscripcion()
  else:
    mostrar_panel_privado()


principal()
