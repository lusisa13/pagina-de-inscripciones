de Fecha Importación Fecha Importación hashlib
Importación OS Importación Streamlit como St de seguridad Importación (
    validar_comprobante,
    validar_dni,
    validar_telefono,
    validar_texto_basico,
)

# ---------------------------------------------------------
# CONFIGURACIÓN INICIAL Y CLAVE DEL PANEL PRIVADO
# ---------------------------------------------------------
# Para producción en Streamlit Cloud, poné ADMIN_PASSWORD_HASH en Secrets.
# Si no está en Secrets, usa "enduro2026" por defecto para que pruebes ahora.
HASH_POR_DEFECTO = hashlib.sha256("enduro2026".encode()).hexdigest()
ADMIN_HASH = st.secrets.get("ADMIN_PASSWORD_HASH", HASH_POR_DEFECTO)

CARPETA_COMPROBANTES = "comprobantes_privados"
os.makedirs(CARPETA_COMPROBANTES, exist_ok=Cierto)


# ---------------------------------------------------------
# FUNCIONES DE CATEGORÍAS Y REGLAS (ESTILO LISTAS PARALELAS)
# ---------------------------------------------------------
def inicializar_datos():
  # Si es la primera vez que carga la app, creamos las listas paralelas
  si "cat_nombres" no en st.session_state:
    st.session_state.cat_nombres = [
        "Senior A",
        "Senior B",
        "Junior A",
        "Junior B",
        "Maestro A",
        "Master B",
        "Master C",
        "Master D",
        "Master Principiantes",
        "Maestra Leyenda A",
        "Maestra Leyenda B",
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
            "del tiempo del mejor Senior A."
        ),
        (
            "Pilotos que no tengan la experiencia conductiva para entrar en"
            "Senior A."
        ),
        (
            "Pilotos que no tengan la experiencia conductiva para entrar en"
            "Junior A y que sean un 8% más lentos."
        ),
        "Edad de 35 a 40 años cumplidos o a cumplir en el año calendario.",
        "Edad de 40 a 45 años cumplidos o a cumplir en el año calendario.",
        "Edad de 45 a 50 años cumplidos o a cumplir en el año calendario.",
        "Edad de 50 años en adelante.",
        (
            "Pilotos de más de 35 años que no hayan salido campeones en ninguna"
            "categoría (poca experiencia)."
        ),
        "Pilotos de 58 años en adelante con más experiencia competitiva.",
        "Pilotos de 58 años en adelante con menos experiencia competitiva.",
        (
            "Ex Principiantes A: pilotos con pocos años de experiencia y sin"
            "nivel para Junior B."
        ),
        (
            "Ex Principiantes B: pilotos sin experiencia competitiva y un 8%"
            " más lentos como mínimo que el mejor Principiante A1."
        ),
        (
            "Ex Enduro Calle: motos de calle transformadas para enduro (sujeto"
            "a criterio de la organización)."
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
            "del año, caso contrario pasa a Infantiles A)."
        ),
    ]
    st.session_state.cat_activas = [Cierto] * len(st.session_state.cat_nombres)

  # Listas paralelas para guardar las inscripciones recibidas
  si "insc_nombre" no en st.session_state:
    st.session_state.insc_nombre = []
    st.session_state.insc_dni = []
    st.session_state.insc_tel = []
    st.session_state.insc_prov = []
    st.session_state.insc_loc = []
    st.session_state.insc_nac = []
    st.session_state.insc_cat = []
    st.session_state.insc_archivo = []


Def calcular_edad_anio_calendario(fecha_nac):
  # En enduro se toma la edad que cumple el piloto en el año en curso
  anio_actual = date.today().year
  Regreso anio_actual - fecha_nac.año Def validar_regla_categoria(indice_cat, fecha_nac):
  edad_calendario = calcular_edad_anio_calendario(fecha_nac)
  edad_min = st.session_state.cat_edad_min[indice_cat]
  edad_max = st.session_state.cat_edad_max[indice_cat]

  si edad_calendario < edad_min:
    Regreso (
        Falso,
        (
            f"Para esta categoría necesitás tener {edad_min} años (o cumplirlos"
            f" este año). Tu edad calendario es {edad_calendario}."
        ),
    )
  si edad_calendario > edad_max:
    Regreso (
        Falso,
        (
            f"Esta categoría es hasta {edad_max} años en el año calendario. Tu"
            f" edad calendario es {edad_calendario}."
        ),
    )
  Regreso Cierto, "OK"


# ---------------------------------------------------------
# PANTALLA 1: FORMULARIO PÚBLICO DE INSCRIPCIÓN
# ---------------------------------------------------------
def mostrar_inscripcion():
  st.title("🏍️ Inscripción - Campeonato de Enduro")
  st.write(
      "Completá tus datos y adjuntá el comprobante de pago. Revisá la"
      " descripción de cada categoría antes de confirmar."
  )

  # Filtramos solo las categorías activas
  indices_activos = []
  nombres_activos = []
  para i en Rango(len(st.session_state.cat_nombres)):
    si st.session_state.cat_activas[i]:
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

  con st.form("form_inscripcion", clear_on_submit=Cierto):
    nombre = st.text_input("Nombre y Apellido")
 DNI = st.text_input("DNI (sin puntos)")
    telefono = st.text_input("Teléfono / WhatsApp")
    provincia = st.text_input("Provincia", valor="Catamarca")
    localidad = st.text_input("Localidad")
    fecha_nac = st.date_input(
        "Fecha de nacimiento",
 min_value=fecha(1940, 1, 1),
        max_value=date.today(),
    )
    comprobante = st.file_uploader(
        "Adjuntar comprobante de pago (JPG, PNG o PDF - máx 5 MB)",
        tipo=["jpg", "jpeg", "PNG", "pdf"],
 )

enviar = st.form_submit_button("Enviar Inscripción")

  si enviar:
    errores = []

    si no validar_texto_basico(nombre, 3):
      errores.append("Ingresá un nombre y apellido válidos.")
    si no validar_dni(dni):
      errores.append("El DNI debe tener 7 u 8 números, sin puntos.")
    si no validar_telefono(teléfono):
 errores.append("El teléfono ingresado no es válido.")
    si no validar_texto_basico(provincia, 2) o no validar_texto_basico(
        localidad, 2
    ):
      errores.append("Completá provincia y localidad.")

    # Validar regla de edad de la categoría elegida
    ok_cat, msg_cat = validar_regla_categoria(indice_real, fecha_nac)
    si no ok_cat:
      errores.append(msg_cat)

    # Validar archivo por bytes reales y tamaño
    ok_arch, msg_arch, datos_arch, nombre_seguro = validar_comprobante(
        comprobante
    )
    si no ok_arch:
      errores.append(msg_arch)

    si len(errores) > 0:
      para e en errores:
        st.error(e)
    si no,:
      # Guardamos el archivo en carpeta privada con nombre aleatorio
      ruta_guardado = os.path.join(CARPETA_COMPROBANTES, nombre_seguro)
      con Abierto(ruta_guardado, "wb") como f:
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

st.success(f"¡Inscripción registrada con éxito en {cat_elegida_nombre}!")


# ---------------------------------------------------------
# PANTALLA 2: PANEL PRIVADO (SOLO ADMINISTRADOR)
# ---------------------------------------------------------
def mostrar_panel_privado():
  st.title("🔒 Panel Privado de Administración")

  si "admin_logueado" no en st.session_state:
    st.session_state.admin_logueado = Falso

  si no st.session_state.admin_logueado:
    clave = st.text_input("Contraseña de acceso", tipo="password")
    si st.button("Ingresar"):
      hash_ingresado = hashlib.sha256(clave.encode()).hexdigest()
      si hash_ingresado == ADMIN_HASH:
        st.session_state.admin_logueado = Cierto
        st.rerun()
      si no,:
        st.error("Contraseña incorrecta.")
    Regreso

  si st.button("Cerrar sesión"):
    st.session_state.admin_logueado = Falso st.rerun()

tab1, tab2 = st.tabs(["Editar Reglas de Categorías", "Ver Inscriptos"])

  con Pestaña 1:
 st.subheader("Modificar categoría existente")
    indice = st.selectbox(
        "Seleccioná la categoría",
        Rango(len(st.session_state.cat_nombres)),
        format_func=lambda i: st.session_state.cat_nombres[i],
 )

nuevo_min = st.number_input( "Edad mínima (año calendario, 0 = sin límite)",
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

    si st.button("Guardar cambios"):
      st.session_state.cat_edad_min[indice] = nuevo_min
      st.session_state.cat_edad_max[indice] = nuevo_max
      st.session_state.cat_descripciones[indice] = nueva_desc
      st.session_state.cat_activas[indice] = activa
      st.success("Reglas actualizadas correctamente.")

  con Pestaña 2:
 st.subheader("Pilotos inscriptos")
 Total = len(st.session_state.insc_nombre)
    si Total == 0:
      st.write("Todavía no hay inscripciones cargadas.")
    si no,:
      para i en Rango(total):
        st.write(
            F"**{i + 1}. {st.session_state.insc_nombre[i]}** | "
            f"DNI: {st.session_state.insc_dni[i]} | "
            f"Cat: {st.session_state.insc_cat[i]} | "
            f"Tel: {st.session_state.insc_tel[i]} | "
            f"{st.session_state.insc_loc[i]}, {st.session_state.insc_prov[i]}"
        )


# ---------------------------------------------------------
# MENÚ PRINCIPAL
# ---------------------------------------------------------
def principal():
  st.set_page_config(page_title="Inscripciones Enduro", page_icon="🏍️")
 inicializar_datos()

opcion = st.sidebar.radio( "Menú", ["Formulario de Inscripción", "Panel Privado (Admin)"]
  )
  si Opcion == "Formulario de Inscripción":
    mostrar_inscripcion()
  si no,:
 mostrar_panel_privado()

director()
