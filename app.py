import base64
import csv
from datetime import date, datetime
import hashlib
import io
import json
import os
from fpdf import FPDF
from seguridad import (
    validar_comprobante,
    validar_dni,
    validar_telefono,
    validar_texto_basico,
)
import streamlit as st
from supabase import Client, create_client

# ---------------------------------------------------------
# CONFIGURACIÓN INICIAL, CONTRASEÑA Y CONEXIÓN A SUPABASE
# ---------------------------------------------------------
# Contraseña de prueba por defecto: enduro2026
HASH_POR_DEFECTO = hashlib.sha256("enduro2026".encode()).hexdigest()
ADMIN_HASH = HASH_POR_DEFECTO

BUCKET_COMPROBANTES = "comprobantes"


def buscar_logo():
    for nombre in [
        "logo.png",
        "logo.jpg",
        "logo.jpeg",
        "LOGO.png",
        "LOGO.jpg",
        "LOGO.jpeg",
    ]:
        if os.path.exists(nombre):
            return nombre
    return None


def obtener_logo_base64():
    ruta = buscar_logo()
    if ruta is None:
        return None, None
    ext = os.path.splitext(ruta)[1].lower().replace(".", "")
    if ext == "jpg":
        ext = "jpeg"
    with open(ruta, "rb") as f:
        data = base64.b64encode(f.read()).decode("utf-8")
    return data, f"image/{ext}"


# ---------------------------------------------------------
# ESTILOS VISUALES (TEMA OSCURO RACING + MARCAS DE LLANTAS)
# ---------------------------------------------------------
def aplicar_estilos():
    st.markdown(
        """
        <style>
        /* Fondo general oscuro */
        .stApp {
            background: linear-gradient(160deg, #0d0f12 0%, #171a1f 55%, #0d0f12 100%);
            color: #f3f4f6;
        }

        /* Textos generales en blanco/gris claro */
        .stApp p, .stApp label, .stApp span, .stApp div, .stApp li {
            color: #e5e7eb;
        }
        .stApp h1, .stApp h2, .stApp h3 {
            color: #ffffff !important;
            text-transform: uppercase;
            font-style: italic;
            font-weight: 800;
            letter-spacing: 0.03em;
        }

        /* Banner principal superior con marcas de llantas y logo integrado */
        .hero-racing {
            position: relative;
            overflow: hidden;
            display: flex;
            align-items: center;
            gap: 1.5rem;
            background-color: #0b0d10;
            background-image:
                /* Textura diagonal tipo huellas/tacos de cubierta racing */
                repeating-linear-gradient(
                    -22deg,
                    rgba(230, 57, 70, 0.22) 0px,
                    rgba(230, 57, 70, 0.22) 10px,
                    transparent 10px,
                    transparent 22px
                ),
                repeating-linear-gradient(
                    158deg,
                    rgba(255, 255, 255, 0.04) 0px,
                    rgba(255, 255, 255, 0.04) 6px,
                    transparent 6px,
                    transparent 18px
                ),
                /* Degradado oscuro encima para que se lea perfecto */
                linear-gradient(120deg, rgba(11, 13, 16, 0.92) 0%, rgba(28, 31, 36, 0.85) 55%, rgba(75, 12, 18, 0.88) 100%);
            border: 1px solid #2d3138;
            border-bottom: 5px solid #e63946;
            border-radius: 10px;
            padding: 1.4rem 1.8rem;
            margin-bottom: 1.3rem;
            box-shadow: 0 10px 28px rgba(0, 0, 0, 0.55);
        }
        .hero-logo-wrap {
            flex-shrink: 0;
            background: rgba(255, 255, 255, 0.95);
            padding: 0.35rem;
            border-radius: 8px;
            box-shadow: 0 4px 12px rgba(0, 0, 0, 0.45);
            display: flex;
            align-items: center;
            justify-content: center;
        }
        .hero-logo-wrap img {
            max-height: 92px;
            max-width: 150px;
            object-fit: contain;
            display: block;
            border-radius: 4px;
        }
        .hero-textos {
            display: flex;
            flex-direction: column;
            justify-content: center;
        }
        .hero-racing .linea-blanca {
            font-size: 1.8rem;
            font-weight: 900;
            font-style: italic;
            color: #ffffff;
            text-transform: uppercase;
            line-height: 1.05;
            margin: 0;
            text-shadow: 0 2px 6px rgba(0, 0, 0, 0.6);
        }
        .hero-racing .linea-roja {
            font-size: 1.5rem;
            font-weight: 900;
            font-style: italic;
            color: #e63946;
            text-transform: uppercase;
            line-height: 1.15;
            margin: 0.25rem 0 0 0;
            text-shadow: 0 2px 6px rgba(0, 0, 0, 0.6);
        }

        @media (max-width: 640px) {
            .hero-racing {
                flex-direction: column;
                text-align: center;
                padding: 1.2rem;
            }
        }

        /* Encabezado compacto para panel admin */
        .admin-racing {
            background: #14171c;
            border: 1px solid #2d3138;
            border-left: 5px solid #e63946;
            border-radius: 8px;
            padding: 1.1rem 1.5rem;
            margin-bottom: 1.2rem;
        }
        .admin-racing h2 {
            margin: 0;
            font-size: 1.35rem;
            color: #ffffff !important;
        }
        .admin-racing p {
            margin: 0.25rem 0 0 0;
            font-size: 0.85rem;
            color: #9ca3af;
        }

        /* Tarjeta oscura de categoría */
        .cat-card {
            background-color: #181b21;
            border: 1px solid #2d3138;
            border-left: 4px solid #e63946;
            border-radius: 8px;
            padding: 1rem 1.2rem;
            margin: 0.6rem 0 1.2rem 0;
        }
        .cat-card .titulo-cat {
            font-weight: 800;
            font-style: italic;
            font-size: 1.05rem;
            color: #ffffff;
            text-transform: uppercase;
            margin-bottom: 0.35rem;
        }
        .cat-card .texto-cat {
            font-size: 0.9rem;
            color: #d1d5db;
            margin-bottom: 0.45rem;
        }
        .cat-card .restriccion-cat {
            font-size: 0.83rem;
            color: #fca5a5;
            background: rgba(230, 57, 70, 0.14);
            border: 1px solid rgba(230, 57, 70, 0.35);
            padding: 0.35rem 0.65rem;
            border-radius: 5px;
            display: inline-block;
            font-weight: 600;
        }

        /* Aviso de contacto */
        .aviso-contacto {
            background-color: #181b21;
            border: 1px solid #2d3138;
            border-left: 4px solid #e63946;
            border-radius: 8px;
            padding: 0.8rem 1.1rem;
            font-size: 0.88rem;
            color: #e5e7eb;
            margin-bottom: 1.1rem;
        }

        /* Formulario principal estilo tarjeta oscura */
        [data-testid="stForm"] {
            background-color: #14171c;
            padding: 1.6rem 1.8rem;
            border-radius: 10px;
            border: 1px solid #2d3138;
            box-shadow: 0 6px 20px rgba(0, 0, 0, 0.4);
        }

        /* Inputs oscuros */
        .stTextInput input, .stNumberInput input, .stTextArea textarea {
            background-color: #0e1014 !important;
            color: #ffffff !important;
            border: 1px solid #374151 !important;
            border-radius: 6px !important;
        }
        .stTextInput input:focus, .stNumberInput input:focus, .stTextArea textarea:focus {
            border-color: #e63946 !important;
            box-shadow: 0 0 0 1px #e63946 !important;
        }

        /* Selectboxes oscuros */
        div[data-baseweb="select"] > div {
            background-color: #0e1014 !important;
            color: #ffffff !important;
            border: 1px solid #374151 !important;
            border-radius: 6px !important;
        }

        /* Botones principales rojos racing */
        .stButton > button,
        [data-testid="stFormSubmitButton"] > button,
        .stDownloadButton > button {
            background-color: #e63946 !important;
            color: #ffffff !important;
            border: none !important;
            border-radius: 6px !important;
            padding: 0.6rem 1.3rem !important;
            font-weight: 800 !important;
            text-transform: uppercase !important;
            letter-spacing: 0.04em !important;
            width: 100%;
            transition: all 0.2s ease !important;
        }
        .stButton > button:hover,
        [data-testid="stFormSubmitButton"] > button:hover,
        .stDownloadButton > button:hover {
            background-color: #c92a37 !important;
            box-shadow: 0 4px 14px rgba(230, 57, 70, 0.4) !important;
        }

        /* Barra lateral oscura */
        [data-testid="stSidebar"] {
            background-color: #0b0d10;
            border-right: 1px solid #262930;
        }
        [data-testid="stSidebar"] * {
            color: #f3f4f6 !important;
        }
        .sidebar-brand {
            padding: 0.6rem 0 1rem 0;
            border-bottom: 2px solid #e63946;
            margin-bottom: 1rem;
        }
        .sidebar-brand .brand-title {
            font-size: 1.15rem;
            font-weight: 900;
            font-style: italic;
            text-transform: uppercase;
            color: #ffffff;
        }
        .sidebar-brand .brand-sub {
            font-size: 0.75rem;
            color: #9ca3af;
            text-transform: uppercase;
            letter-spacing: 0.08em;
        }

        /* Ocultar pie de página de Streamlit */
        footer {visibility: hidden;}
        </style>
        """,
        unsafe_allow_html=True,
    )


@st.cache_resource
def obtener_supabase() -> Client | None:
    try:
        url = st.secrets["SUPABASE_URL"]
        key = st.secrets["SUPABASE_SERVICE_KEY"]
        return create_client(url, key)
    except Exception:
        return None


def cargar_desde_nube(supabase: Client):
    res = supabase.table("inscripciones").select("*").order("id").execute()
    filas = res.data or []

    st.session_state.insc_id = []
    st.session_state.insc_nombre = []
    st.session_state.insc_dni = []
    st.session_state.insc_tel = []
    st.session_state.insc_prov = []
    st.session_state.insc_loc = []
    st.session_state.insc_nac = []
    st.session_state.insc_cat = []
    st.session_state.insc_moto = []
    st.session_state.insc_archivo = []
    st.session_state.insc_estado_pago = []
    st.session_state.insc_monto_pago = []

    for f in filas:
        st.session_state.insc_id.append(f["id"])
        st.session_state.insc_nombre.append(f["nombre"])
        st.session_state.insc_dni.append(f["dni"])
        st.session_state.insc_tel.append(f["telefono"])
        st.session_state.insc_prov.append(f["provincia"])
        st.session_state.insc_loc.append(f["localidad"])
        st.session_state.insc_nac.append(f["fecha_nacimiento"])
        st.session_state.insc_cat.append(f["categoria"])
        st.session_state.insc_moto.append(f.get("moto") or "")
        st.session_state.insc_archivo.append(
            f.get("comprobante_path") or "Sin comprobante"
        )
        st.session_state.insc_estado_pago.append(f["estado_pago"])
        st.session_state.insc_monto_pago.append(float(f.get("monto_pago") or 0.0))

    res_h = (
        supabase.table("historial_ediciones").select("*").order("id").execute()
    )
    hist = res_h.data or []

    st.session_state.hist_fecha = []
    st.session_state.hist_piloto = []
    st.session_state.hist_campo = []
    st.session_state.hist_antes = []
    st.session_state.hist_despues = []

    for h in hist:
        st.session_state.hist_fecha.append(h["fecha"])
        st.session_state.hist_piloto.append(h["piloto"])
        st.session_state.hist_campo.append(h["campo"])
        st.session_state.hist_antes.append(h["antes"])
        st.session_state.hist_despues.append(h["despues"])


def obtener_archivo_comprobante(supabase: Client | None, nombre_archivo: str):
    if (
        supabase is None
        or not nombre_archivo
        or nombre_archivo == "Sin comprobante"
    ):
        return None
    try:
        return supabase.storage.from_(BUCKET_COMPROBANTES).download(nombre_archivo)
    except Exception:
        return None


# ---------------------------------------------------------
# FUNCIONES DE CATEGORÍAS Y REGLAS (ESTILO LISTAS PARALELAS)
# ---------------------------------------------------------
def inicializar_datos(supabase: Client | None):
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
        st.session_state.cat_edad_min = [
            0, 0, 0, 0, 35, 40, 45, 50, 35, 58, 58, 0, 0, 0, 15, 12, 12, 0
        ]
        st.session_state.cat_edad_max = [
            99, 99, 99, 99, 40, 45, 50, 99, 99, 99, 99, 99, 99, 99, 16, 14, 14, 11
        ]
        st.session_state.cat_descripciones = [
            "Pilotos con la máxima experiencia competitiva.",
            "Ex pilotos Senior y pilotos que sean un 8% más lentos como mínimo del tiempo del mejor Senior A.",
            "Pilotos que no tengan la experiencia conductiva para entrar en Senior A.",
            "Pilotos que no tengan la experiencia conductiva para entrar en Junior A y que sean un 8% más lentos.",
            "Edad de 35 a 40 años cumplidos o a cumplir en el año calendario.",
            "Edad de 40 a 45 años cumplidos o a cumplir en el año calendario.",
            "Edad de 45 a 50 años cumplidos o a cumplir en el año calendario.",
            "Edad de 50 años en adelante.",
            "Pilotos de más de 35 años que no hayan salido campeones en ninguna categoría (poca experiencia).",
            "Pilotos de 58 años en adelante con más experiencia competitiva.",
            "Pilotos de 58 años en adelante con menos experiencia competitiva.",
            "Ex Principiantes A: pilotos con pocos años de experiencia y sin nivel para Junior B.",
            "Ex Principiantes B: pilotos sin experiencia competitiva y un 8% más lentos como mínimo que el mejor Principiante A1.",
            "Ex Enduro Calle: motos de calle transformadas para enduro (sujeto a criterio de la organización).",
            "Pilotos de 15 y 16 años (no debe cumplir 17 en el transcurso del año; si cumple 17, pasa a Principiantes).",
            "Pilotos de 12 a 14 años (no debe cumplir 15 en el transcurso del año, caso contrario pasa a Sub-17/Principiantes).",
            "Pilotos de 12 a 14 años con motos de menor cilindrada y/o pilotos de Infantiles B de mayor calidad conductiva.",
            "Pilotos hasta 11 años de edad (no debe cumplir 12 en el transcurso del año, caso contrario pasa a Infantiles A).",
        ]
        st.session_state.cat_restricciones = [
            "Sin restricciones adicionales.",
            "Mínimo 8% más lento que el mejor Senior A.",
            "Sin restricciones adicionales.",
            "Mínimo 8% más lento que Junior A.",
            "Cumplir entre 35 y 40 años en el año calendario.",
            "Cumplir entre 40 y 45 años en el año calendario.",
            "Cumplir entre 45 y 50 años en el año calendario.",
            "50 años o más.",
            "No haber salido campeón en ninguna categoría.",
            "58 años o más. Con experiencia.",
            "58 años o más. Menor experiencia.",
            "Sin nivel para Junior B.",
            "Mínimo 8% más lento que el mejor Principiante A1.",
            "Moto de calle transformada para enduro (a criterio de la organización).",
            "No debe cumplir 17 años en el año calendario.",
            "No debe cumplir 15 años en el año calendario.",
            "Motos de menor cilindrada.",
            "No debe cumplir 12 años en el año calendario.",
        ]
        st.session_state.cat_activas = [True] * len(st.session_state.cat_nombres)

    if supabase is not None:
        cargar_desde_nube(supabase)
    else:
        if "insc_nombre" not in st.session_state:
            st.session_state.insc_id = []
            st.session_state.insc_nombre = []
            st.session_state.insc_dni = []
            st.session_state.insc_tel = []
            st.session_state.insc_prov = []
            st.session_state.insc_loc = []
            st.session_state.insc_nac = []
            st.session_state.insc_cat = []
            st.session_state.insc_moto = []
            st.session_state.insc_archivo = []
            st.session_state.insc_estado_pago = []
            st.session_state.insc_monto_pago = []
        if "hist_fecha" not in st.session_state:
            st.session_state.hist_fecha = []
            st.session_state.hist_piloto = []
            st.session_state.hist_campo = []
            st.session_state.hist_antes = []
            st.session_state.hist_despues = []


def registrar_cambio(supabase: Client | None, piloto, campo, antes, despues):
    if str(antes) != str(despues):
        ahora = datetime.now().strftime("%d/%m/%Y %H:%M:%S")
        st.session_state.hist_fecha.append(ahora)
        st.session_state.hist_piloto.append(piloto)
        st.session_state.hist_campo.append(campo)
        st.session_state.hist_antes.append(str(antes))
        st.session_state.hist_despues.append(str(despues))

        if supabase is not None:
            supabase.table("historial_ediciones").insert({
                "fecha": ahora,
                "piloto": piloto,
                "campo": campo,
                "antes": str(antes),
                "despues": str(despues),
            }).execute()


def eliminar_piloto(supabase: Client | None, indice):
    nombre_borrado = st.session_state.insc_nombre[indice]
    dni_borrado = st.session_state.insc_dni[indice]
    id_db = st.session_state.insc_id[indice]

    registrar_cambio(
        supabase,
        nombre_borrado,
        "Inscripción",
        f"Activo (DNI: {dni_borrado})",
        "Eliminado",
    )

    if supabase is not None and id_db is not None:
        supabase.table("inscripciones").delete().eq("id", id_db).execute()

    st.session_state.insc_id.pop(indice)
    st.session_state.insc_nombre.pop(indice)
    st.session_state.insc_dni.pop(indice)
    st.session_state.insc_tel.pop(indice)
    st.session_state.insc_prov.pop(indice)
    st.session_state.insc_loc.pop(indice)
    st.session_state.insc_nac.pop(indice)
    st.session_state.insc_cat.pop(indice)
    st.session_state.insc_moto.pop(indice)
    st.session_state.insc_archivo.pop(indice)
    st.session_state.insc_estado_pago.pop(indice)
    st.session_state.insc_monto_pago.pop(indice)


def calcular_edad_anio_calendario(fecha_nac):
    anio_actual = date.today().year
    return anio_actual - fecha_nac.year


def validar_regla_categoria(indice_cat, fecha_nac):
    edad_calendario = calcular_edad_anio_calendario(fecha_nac)
    edad_min = st.session_state.cat_edad_min[indice_cat]
    edad_max = st.session_state.cat_edad_max[indice_cat]

    if edad_calendario < edad_min:
        return (
            False,
            f"Para esta categoría necesitás tener {edad_min} años (o cumplirlos este año). Tu edad calendario es {edad_calendario}.",
        )
    if edad_calendario > edad_max:
        return (
            False,
            f"Esta categoría es hasta {edad_max} años en el año calendario. Tu edad calendario es {edad_calendario}.",
        )
    return True, "OK"


# ---------------------------------------------------------
# FUNCIONES DE EXPORTACIÓN E IMPORTACIÓN
# ---------------------------------------------------------
def generar_csv_inscriptos():
    salida = io.StringIO()
    writer = csv.writer(salida)
    writer.writerow([
        "Nro", "Nombre y Apellido", "DNI", "Telefono", "Provincia", "Localidad",
        "Fecha Nacimiento", "Categoria", "Moto", "Estado Pago", "Archivo Comprobante", "Monto Pago",
    ])
    for i in range(len(st.session_state.insc_nombre)):
        writer.writerow([
            i + 1,
            st.session_state.insc_nombre[i],
            st.session_state.insc_dni[i],
            st.session_state.insc_tel[i],
            st.session_state.insc_prov[i],
            st.session_state.insc_loc[i],
            st.session_state.insc_nac[i],
            st.session_state.insc_cat[i],
            st.session_state.insc_moto[i],
            st.session_state.insc_estado_pago[i],
            st.session_state.insc_archivo[i],
            st.session_state.insc_monto_pago[i],
        ])
    return salida.getvalue().encode("utf-8-sig")


def generar_txt_inscriptos():
    lineas = ["LISTADO DE INSCRIPTOS - ENDURO", "=" * 50]
    for i in range(len(st.session_state.insc_nombre)):
        lineas.append(f"{i + 1}. {st.session_state.insc_nombre[i]}")
        lineas.append(f"   DNI: {st.session_state.insc_dni[i]} | Tel: {st.session_state.insc_tel[i]}")
        lineas.append(f"   Origen: {st.session_state.insc_loc[i]}, {st.session_state.insc_prov[i]}")
        lineas.append(f"   Fecha Nac.: {st.session_state.insc_nac[i]} | Categoría: {st.session_state.insc_cat[i]}")
        if st.session_state.insc_moto[i] != "":
            lineas.append(f"   Moto: {st.session_state.insc_moto[i]}")
        monto_txt = f" | Monto: ${st.session_state.insc_monto_pago[i]:,.2f}" if st.session_state.insc_monto_pago[i] > 0 else ""
        lineas.append(f"   Pago: {st.session_state.insc_estado_pago[i]}{monto_txt} | Comprobante: {st.session_state.insc_archivo[i]}")
        lineas.append("-" * 50)
    return "\n".join(lineas).encode("utf-8")


def generar_json_inscriptos():
    datos = []
    for i in range(len(st.session_state.insc_nombre)):
        datos.append({
            "nro": i + 1,
            "nombre": st.session_state.insc_nombre[i],
            "dni": st.session_state.insc_dni[i],
            "telefono": st.session_state.insc_tel[i],
            "provincia": st.session_state.insc_prov[i],
            "localidad": st.session_state.insc_loc[i],
            "fecha_nacimiento": st.session_state.insc_nac[i],
            "categoria": st.session_state.insc_cat[i],
            "moto": st.session_state.insc_moto[i],
            "estado_pago": st.session_state.insc_estado_pago[i],
            "monto_pago": st.session_state.insc_monto_pago[i],
            "comprobante": st.session_state.insc_archivo[i],
        })
    return json.dumps(datos, indent=2, ensure_ascii=False).encode("utf-8")


def generar_pdf_inscriptos():
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Arial", "B", 14)
    pdf.cell(0, 10, "LISTADO DE INSCRIPTOS - ENDURO", ln=True, align="C")
    pdf.ln(5)

    pdf.set_font("Arial", size=10)
    for i in range(len(st.session_state.insc_nombre)):
        nombre = st.session_state.insc_nombre[i]
        dni = st.session_state.insc_dni[i]
        cat = st.session_state.insc_cat[i]
        estado = st.session_state.insc_estado_pago[i]
        tel = st.session_state.insc_tel[i]
        origen = f"{st.session_state.insc_loc[i]}, {st.session_state.insc_prov[i]}"
        monto_txt = f" | Monto: ${st.session_state.insc_monto_pago[i]:,.2f}" if st.session_state.insc_monto_pago[i] > 0 else ""

        linea1 = f"{i + 1}. {nombre} | DNI: {dni} | Cat: {cat}"
        linea2 = f"   Pago: {estado}{monto_txt} | Tel: {tel} | Origen: {origen}"

        pdf.cell(0, 6, linea1.encode("latin-1", "replace").decode("latin-1"), ln=True)
        pdf.cell(0, 6, linea2.encode("latin-1", "replace").decode("latin-1"), ln=True)
        if st.session_state.insc_moto[i] != "":
            linea_moto = f"   Moto: {st.session_state.insc_moto[i]}"
            pdf.cell(0, 6, linea_moto.encode("latin-1", "replace").decode("latin-1"), ln=True)
        pdf.ln(2)

    salida = pdf.output(dest="S")
    if isinstance(salida, str):
        return salida.encode("latin-1")
    return bytes(salida)


def importar_csv_inscriptos(supabase: Client | None, archivo_csv):
    try:
        contenido = archivo_csv.getvalue().decode("utf-8-sig")
        lector = csv.reader(io.StringIO(contenido))
        next(lector, None)

        cargados = 0
        for fila in lector:
            if len(fila) >= 11:
                nombre = fila[1].strip()
                dni = fila[2].strip()
                tel = fila[3].strip()
                prov = fila[4].strip()
                loc = fila[5].strip()
                nac = fila[6].strip()
                cat = fila[7].strip()
                moto = fila[8].strip()
                estado_pago = fila[9].strip()
                archivo = fila[10].strip()
                monto = 0.0
                if len(fila) >= 12 and fila[11].strip() != "":
                    try:
                        monto = float(fila[11].strip())
                    except ValueError:
                        monto = 0.0

                if dni not in st.session_state.insc_dni:
                    nuevo_id = None
                    if supabase is not None:
                        res = (
                            supabase.table("inscripciones")
                            .insert({
                                "nombre": nombre,
                                "dni": dni,
                                "telefono": tel,
                                "provincia": prov,
                                "localidad": loc,
                                "fecha_nacimiento": nac,
                                "categoria": cat,
                                "moto": moto,
                                "estado_pago": estado_pago,
                                "monto_pago": monto,
                                "comprobante_path": archivo,
                            })
                            .execute()
                        )
                        if res.data:
                            nuevo_id = res.data[0]["id"]

                    st.session_state.insc_id.append(nuevo_id)
                    st.session_state.insc_nombre.append(nombre)
                    st.session_state.insc_dni.append(dni)
                    st.session_state.insc_tel.append(tel)
                    st.session_state.insc_prov.append(prov)
                    st.session_state.insc_loc.append(loc)
                    st.session_state.insc_nac.append(nac)
                    st.session_state.insc_cat.append(cat)
                    st.session_state.insc_moto.append(moto)
                    st.session_state.insc_estado_pago.append(estado_pago)
                    st.session_state.insc_archivo.append(archivo)
                    st.session_state.insc_monto_pago.append(monto)
                    cargados = cargados + 1
        return True, cargados
    except Exception as e:
        return False, str(e)


# ---------------------------------------------------------
# PANTALLA 1: FORMULARIO PÚBLICO DE INSCRIPCIÓN
# ---------------------------------------------------------
def mostrar_inscripcion(supabase: Client | None):
    logo_b64, logo_mime = obtener_logo_base64()
    if logo_b64 is not None:
        html_logo = f'<div class="hero-logo-wrap"><img src="data:{logo_mime};base64,{logo_b64}" alt="Logo Enduro Catamarca"></div>'
    else:
        html_logo = ""

    st.markdown(
        f"""
        <div class="hero-racing">
            {html_logo}
            <div class="hero-textos">
                <div class="linea-blanca">Inscripción Online</div>
                <div class="linea-roja">Campeonato de Enduro Catamarca</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.subheader("Datos del Piloto")

    indices_activos = []
    nombres_activos = []
    for i in range(len(st.session_state.cat_nombres)):
        if st.session_state.cat_activas[i]:
            indices_activos.append(i)
            nombres_activos.append(st.session_state.cat_nombres[i])

    cat_elegida_nombre = st.selectbox("Categoría a inscribirse", nombres_activos)
    indice_real = indices_activos[nombres_activos.index(cat_elegida_nombre)]

    st.markdown(
        f"""
        <div class="cat-card">
            <div class="titulo-cat">{cat_elegida_nombre}</div>
            <div class="texto-cat">{st.session_state.cat_descripciones[indice_real]}</div>
            <div class="restriccion-cat">Restricción: {st.session_state.cat_restricciones[indice_real]}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    es_enduro_calle = "enduro calle" in cat_elegida_nombre.lower()

    with st.form("form_inscripcion", clear_on_submit=True):
        nombre = st.text_input("Nombre y Apellido")

        col_dni, col_tel = st.columns(2)
        with col_dni:
            dni = st.text_input("DNI (sin puntos)")
        with col_tel:
            telefono = st.text_input("Teléfono / WhatsApp")

        col_prov, col_loc = st.columns(2)
        with col_prov:
            provincia = st.text_input("Provincia", value="Catamarca")
        with col_loc:
            localidad = st.text_input("Localidad")

        st.write("Fecha de nacimiento")
        col_d, col_m, col_a = st.columns(3)
        with col_d:
            dia_nac = st.selectbox("Día", list(range(1, 32)), index=0)
        with col_m:
            mes_nac = st.selectbox("Mes", list(range(1, 13)), index=0)
        with col_a:
            anios_disponibles = list(range(date.today().year, 1939, -1))
            anio_nac = st.selectbox("Año", anios_disponibles, index=25)
        try:
            fecha_nac = date(anio_nac, mes_nac, dia_nac)
        except ValueError:
            fecha_nac = date(anio_nac, mes_nac, 1)

        moto = ""
        if es_enduro_calle:
            moto = st.text_input(
                "Moto (opcional si ya corrías en la categoría Enduro Calle)"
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
        if not validar_texto_basico(provincia, 2) or not validar_texto_basico(localidad, 2):
            errores.append("Completá provincia y localidad.")

        ok_cat, msg_cat = validar_regla_categoria(indice_real, fecha_nac)
        if not ok_cat:
            errores.append(msg_cat)

        datos_arch = None
        nombre_seguro = "Sin comprobante"
        estado_pago = "Pendiente de pago"

        if comprobante is not None:
            ok_arch, msg_arch, datos_arch, nombre_seguro = validar_comprobante(comprobante)
            if not ok_arch:
                errores.append(msg_arch)
            else:
                estado_pago = "Comprobante enviado"

        if len(errores) > 0:
            for e in errores:
                st.error(e)
        else:
            if datos_arch is not None and supabase is not None:
                try:
                    supabase.storage.from_(BUCKET_COMPROBANTES).upload(
                        path=nombre_seguro,
                        file=datos_arch,
                    )
                except Exception as e:
                    st.error(f"Error al subir comprobante a la nube: {e}")
                    return

            nuevo_id = None
            if supabase is not None:
                res = (
                    supabase.table("inscripciones")
                    .insert({
                        "nombre": nombre.strip(),
                        "dni": dni.strip(),
                        "telefono": telefono.strip(),
                        "provincia": provincia.strip(),
                        "localidad": localidad.strip(),
                        "fecha_nacimiento": str(fecha_nac),
                        "categoria": cat_elegida_nombre,
                        "moto": moto.strip(),
                        "estado_pago": estado_pago,
                        "monto_pago": 0.0,
                        "comprobante_path": nombre_seguro,
                    })
                    .execute()
                )
                if res.data:
                    nuevo_id = res.data[0]["id"]

            st.session_state.insc_id.append(nuevo_id)
            st.session_state.insc_nombre.append(nombre.strip())
            st.session_state.insc_dni.append(dni.strip())
            st.session_state.insc_tel.append(telefono.strip())
            st.session_state.insc_prov.append(provincia.strip())
            st.session_state.insc_loc.append(localidad.strip())
            st.session_state.insc_nac.append(str(fecha_nac))
            st.session_state.insc_cat.append(cat_elegida_nombre)
            st.session_state.insc_moto.append(moto.strip())
            st.session_state.insc_archivo.append(nombre_seguro)
            st.session_state.insc_estado_pago.append(estado_pago)
            st.session_state.insc_monto_pago.append(0.0)

            if estado_pago == "Pendiente de pago":
                st.success(f"Inscripción registrada en {cat_elegida_nombre}. Quedó como Pendiente de pago.")
            else:
                st.success(f"Inscripción registrada en {cat_elegida_nombre} con comprobante enviado.")

    st.markdown(
        """
        <div class="aviso-contacto" style="margin-top: 1.2rem;">
            <strong>IMPORTANTE:</strong> Aunque hayas realizado la inscripción online, debes pasar personalmente por la mesa de inscripción a firmar el deslinde y completar el seguro médico antes de la carrera.
        </div>
        <div class="aviso-contacto">
            ¿Te equivocaste en algún dato? Ponete en contacto con la organización al <strong>3834233625 / 3834579756</strong>.
        </div>
        """,
        unsafe_allow_html=True,
    )


# ---------------------------------------------------------
# PANTALLA 2: PANEL PRIVADO (SOLO ADMINISTRADOR)
# ---------------------------------------------------------
def mostrar_panel_privado(supabase: Client | None):
    st.markdown(
        """
        <div class="admin-racing">
            <h2>Panel de Administración</h2>
            <p>Gestión de categorías, control de pagos, reportes y respaldo en la nube.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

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

    col_estado, col_salir = st.columns([4, 1.3])
    with col_estado:
        if supabase is not None:
            st.success("Conectado a Supabase (respaldo en la nube activo)")
        else:
            st.warning("Sin conexión a Supabase. Configurá SUPABASE_URL y SUPABASE_SERVICE_KEY en Secrets.")
    with col_salir:
        if st.button("Cerrar sesión"):
            st.session_state.admin_logueado = False
            st.rerun()

    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "Categorías y Restricciones",
        "Ver / Exportar Inscriptos",
        "Editar / Eliminar Inscripción",
        "Confirmar Pagos",
        "Historial de Ediciones",
    ])

    with tab1:
        st.subheader("Modificar categoría existente")
        indice = st.selectbox(
            "Seleccioná la categoría",
            range(len(st.session_state.cat_nombres)),
            format_func=lambda i: st.session_state.cat_nombres[i],
        )

        nuevo_min = st.number_input("Edad mínima (año calendario, 0 = sin límite)", 0, 99, st.session_state.cat_edad_min[indice])
        nuevo_max = st.number_input("Edad máxima (año calendario, 99 = sin límite)", 0, 99, st.session_state.cat_edad_max[indice])
        nueva_desc = st.text_area("Descripción guía para el piloto", st.session_state.cat_descripciones[indice])
        nuevas_restricciones = st.text_area("Restricciones editables de la categoría", st.session_state.cat_restricciones[indice])
        activa = st.checkbox("Categoría visible/activa", st.session_state.cat_activas[indice])

        if st.button("Guardar cambios de categoría"):
            st.session_state.cat_edad_min[indice] = nuevo_min
            st.session_state.cat_edad_max[indice] = nuevo_max
            st.session_state.cat_descripciones[indice] = nueva_desc
            st.session_state.cat_restricciones[indice] = nuevas_restricciones
            st.session_state.cat_activas[indice] = activa
            st.success("Reglas y restricciones actualizadas correctamente.")

    with tab2:
        st.subheader("Respaldo de seguridad (Importar CSV)")
        archivo_respaldo = st.file_uploader(
            "Subir archivo de respaldo (inscriptos_enduro.csv) para restaurar pilotos",
            type=["csv"],
            key="upload_respaldo_csv",
        )
        if archivo_respaldo is not None:
            if st.button("Importar respaldo"):
                ok, resultado = importar_csv_inscriptos(supabase, archivo_respaldo)
                if ok:
                    st.success(f"Respaldo importado. Se agregaron {resultado} pilotos.")
                    st.rerun()
                else:
                    st.error(f"Error al leer el archivo: {resultado}")

        st.write("---")
        st.subheader("Pilotos inscriptos")
        total = len(st.session_state.insc_nombre)
        if total == 0:
            st.write("Todavía no hay inscripciones cargadas.")
        else:
            formato = st.selectbox(
                "Elegí el formato para descargar el reporte:",
                ["CSV (Excel)", "TXT (Resumen)", "PDF (Imprimible)", "JSON (Respaldo)"],
                key="selector_formato_export",
            )

            if formato == "CSV (Excel)":
                st.download_button("Descargar CSV (Excel)", generar_csv_inscriptos(), "inscriptos_enduro.csv", "text/csv")
            elif formato == "TXT (Resumen)":
                st.download_button("Descargar TXT (Resumen)", generar_txt_inscriptos(), "inscriptos_enduro.txt", "text/plain")
            elif formato == "PDF (Imprimible)":
                st.download_button("Descargar PDF", generar_pdf_inscriptos(), "inscriptos_enduro.pdf", "application/pdf")
            elif formato == "JSON (Respaldo)":
                st.download_button("Descargar JSON", generar_json_inscriptos(), "inscriptos_enduro.json", "application/json")

            st.write("---")
            for i in range(total):
                moto_txt = f" | Moto: {st.session_state.insc_moto[i]}" if st.session_state.insc_moto[i] != "" else ""
                monto_txt = f" (${st.session_state.insc_monto_pago[i]:,.2f})" if st.session_state.insc_monto_pago[i] > 0 else ""
                st.write(
                    f"**{i + 1}. {st.session_state.insc_nombre[i]}** | "
                    f"DNI: {st.session_state.insc_dni[i]} | "
                    f"Cat: {st.session_state.insc_cat[i]}{moto_txt} | "
                    f"Estado: **{st.session_state.insc_estado_pago[i]}{monto_txt}** | "
                    f"Tel: {st.session_state.insc_tel[i]} | "
                    f"{st.session_state.insc_loc[i]}, {st.session_state.insc_prov[i]}"
                )

    with tab3:
        st.subheader("Editar datos de una inscripción")
        total = len(st.session_state.insc_nombre)
        if total == 0:
            st.write("No hay pilotos para editar o eliminar.")
        else:
            idx_edit = st.selectbox(
                "Seleccioná el piloto a modificar",
                range(total),
                format_func=lambda i: f"{i + 1}. {st.session_state.insc_nombre[i]} (DNI: {st.session_state.insc_dni[i]})",
            )

            id_db = st.session_state.insc_id[idx_edit]
            nom_actual = st.session_state.insc_nombre[idx_edit]
            dni_actual = st.session_state.insc_dni[idx_edit]
            tel_actual = st.session_state.insc_tel[idx_edit]
            prov_actual = st.session_state.insc_prov[idx_edit]
            loc_actual = st.session_state.insc_loc[idx_edit]
            cat_actual = st.session_state.insc_cat[idx_edit]
            moto_actual = st.session_state.insc_moto[idx_edit]

            indice_cat_actual = st.session_state.cat_nombres.index(cat_actual) if cat_actual in st.session_state.cat_nombres else 0

            nuevo_nom = st.text_input("Nombre y Apellido", value=nom_actual, key=f"ed_nom_{idx_edit}")
            nuevo_dni = st.text_input("DNI", value=dni_actual, key=f"ed_dni_{idx_edit}")
            nuevo_tel = st.text_input("Teléfono", value=tel_actual, key=f"ed_tel_{idx_edit}")
            nueva_prov = st.text_input("Provincia", value=prov_actual, key=f"ed_prov_{idx_edit}")
            nueva_loc = st.text_input("Localidad", value=loc_actual, key=f"ed_loc_{idx_edit}")
            nueva_cat = st.selectbox("Categoría", st.session_state.cat_nombres, index=indice_cat_actual, key=f"ed_cat_{idx_edit}")
            nueva_moto = st.text_input("Moto (si corresponde)", value=moto_actual, key=f"ed_moto_{idx_edit}")

            if st.button("Guardar cambios del piloto"):
                registrar_cambio(supabase, nom_actual, "Nombre", nom_actual, nuevo_nom.strip())
                registrar_cambio(supabase, nom_actual, "DNI", dni_actual, nuevo_dni.strip())
                registrar_cambio(supabase, nom_actual, "Teléfono", tel_actual, nuevo_tel.strip())
                registrar_cambio(supabase, nom_actual, "Provincia", prov_actual, nueva_prov.strip())
                registrar_cambio(supabase, nom_actual, "Localidad", loc_actual, nueva_loc.strip())
                registrar_cambio(supabase, nom_actual, "Categoría", cat_actual, nueva_cat)
                registrar_cambio(supabase, nom_actual, "Moto", moto_actual, nueva_moto.strip())

                if supabase is not None and id_db is not None:
                    supabase.table("inscripciones").update({
                        "nombre": nuevo_nom.strip(),
                        "dni": nuevo_dni.strip(),
                        "telefono": nuevo_tel.strip(),
                        "provincia": nueva_prov.strip(),
                        "localidad": nueva_loc.strip(),
                        "categoria": nueva_cat,
                        "moto": nueva_moto.strip(),
                    }).eq("id", id_db).execute()

                st.session_state.insc_nombre[idx_edit] = nuevo_nom.strip()
                st.session_state.insc_dni[idx_edit] = nuevo_dni.strip()
                st.session_state.insc_tel[idx_edit] = nuevo_tel.strip()
                st.session_state.insc_prov[idx_edit] = nueva_prov.strip()
                st.session_state.insc_loc[idx_edit] = nueva_loc.strip()
                st.session_state.insc_cat[idx_edit] = nueva_cat
                st.session_state.insc_moto[idx_edit] = nueva_moto.strip()

                st.success("Inscripción actualizada en la nube y registrada en el historial.")
                st.rerun()

            st.write("---")
            st.subheader("Eliminar inscripción")
            confirmar_borrado = st.checkbox(
                f"Confirmo que quiero eliminar a {nom_actual} (DNI: {dni_actual})",
                key=f"chk_del_{idx_edit}",
            )
            if st.button("Eliminar piloto", key=f"btn_del_{idx_edit}"):
                if confirmar_borrado:
                    eliminar_piloto(supabase, idx_edit)
                    st.success(f"Piloto {nom_actual} eliminado correctamente.")
                    st.rerun()
                else:
                    st.warning("Marcá la casilla de confirmación antes de eliminar el piloto.")

    with tab4:
        st.subheader("Gestión y confirmación de pagos")
        total = len(st.session_state.insc_nombre)
        if total == 0:
            st.write("No hay inscripciones cargadas.")
        else:
            for i in range(total):
                id_db = st.session_state.insc_id[i]
                estado = st.session_state.insc_estado_pago[i]
                monto_actual = st.session_state.insc_monto_pago[i]
                with st.expander(f"{i + 1}. {st.session_state.insc_nombre[i]} — {estado}"):
                    st.write(f"**DNI:** {st.session_state.insc_dni[i]}")
                    st.write(f"**Categoría:** {st.session_state.insc_cat[i]}")
                    st.write(f"**Comprobante actual:** {st.session_state.insc_archivo[i]}")

                    nombre_comp = st.session_state.insc_archivo[i]
                    if nombre_comp != "Sin comprobante":
                        datos_comp = obtener_archivo_comprobante(supabase, nombre_comp)
                        if datos_comp is not None:
                            if nombre_comp.lower().endswith((".jpg", ".jpeg", ".png")):
                                st.image(datos_comp, caption=nombre_comp, width=300)
                            st.download_button(
                                label="Descargar comprobante",
                                data=datos_comp,
                                file_name=nombre_comp,
                                key=f"dl_comp_{i}",
                            )
                        else:
                            st.caption("No se pudo cargar el archivo desde Storage (verificá que el bucket 'comprobantes' exista).")

                    if monto_actual > 0:
                        st.write(f"**Monto registrado:** ${monto_actual:,.2f}")

                    if estado == "Pendiente de pago":
                        monto_ingresado = st.number_input("Monto del pago ($)", min_value=0.0, value=float(monto_actual), step=1000.0, key=f"monto_admin_{i}")
                        nuevo_comp = st.file_uploader("Adjuntar comprobante (opcional)", type=["jpg", "jpeg", "png", "pdf"], key=f"comp_admin_{i}")
                        if st.button("Confirmar pago recibido", key=f"btn_conf_pend_{i}"):
                            if nuevo_comp is None and monto_ingresado <= 0:
                                st.error("Como no hay comprobante adjunto, ingresá el monto del pago mayor a 0.")
                                continue

                            nombre_seguro = st.session_state.insc_archivo[i]
                            if nuevo_comp is not None:
                                ok_arch, msg_arch, datos_arch, nombre_seguro = validar_comprobante(nuevo_comp)
                                if not ok_arch:
                                    st.error(msg_arch)
                                    continue
                                if supabase is not None:
                                    supabase.storage.from_(BUCKET_COMPROBANTES).upload(path=nombre_seguro, file=datos_arch)
                                registrar_cambio(supabase, st.session_state.insc_nombre[i], "Comprobante", st.session_state.insc_archivo[i], nombre_seguro)
                                st.session_state.insc_archivo[i] = nombre_seguro

                            registrar_cambio(supabase, st.session_state.insc_nombre[i], "Monto Pago", monto_actual, monto_ingresado)
                            registrar_cambio(supabase, st.session_state.insc_nombre[i], "Estado Pago", estado, "Pago confirmado")

                            if supabase is not None and id_db is not None:
                                supabase.table("inscripciones").update({
                                    "comprobante_path": nombre_seguro,
                                    "monto_pago": monto_ingresado,
                                    "estado_pago": "Pago confirmado",
                                }).eq("id", id_db).execute()

                            st.session_state.insc_monto_pago[i] = monto_ingresado
                            st.session_state.insc_estado_pago[i] = "Pago confirmado"
                            st.success("Pago confirmado.")
                            st.rerun()

                    elif estado == "Comprobante enviado":
                        if st.button("Confirmar comprobante y marcar como PAGADO", key=f"btn_conf_env_{i}"):
                            registrar_cambio(supabase, st.session_state.insc_nombre[i], "Estado Pago", estado, "Pago confirmado")
                            if supabase is not None and id_db is not None:
                                supabase.table("inscripciones").update({"estado_pago": "Pago confirmado"}).eq("id", id_db).execute()
                            st.session_state.insc_estado_pago[i] = "Pago confirmado"
                            st.success("Pago confirmado.")
                            st.rerun()
                    else:
                        st.success("Este piloto ya tiene el pago confirmado.")
                        st.write("¿Lo confirmaste por error? Podés cambiar su estado:")
                        col_rev1, col_rev2 = st.columns(2)
                        with col_rev1:
                            if st.button("Volver a Pendiente de pago", key=f"btn_rev_pend_{i}"):
                                registrar_cambio(supabase, st.session_state.insc_nombre[i], "Estado Pago", estado, "Pendiente de pago")
                                if supabase is not None and id_db is not None:
                                    supabase.table("inscripciones").update({"estado_pago": "Pendiente de pago"}).eq("id", id_db).execute()
                                st.session_state.insc_estado_pago[i] = "Pendiente de pago"
                                st.warning("Estado cambiado a Pendiente de pago.")
                                st.rerun()
                        with col_rev2:
                            if st.button("Volver a Comprobante enviado", key=f"btn_rev_env_{i}"):
                                registrar_cambio(supabase, st.session_state.insc_nombre[i], "Estado Pago", estado, "Comprobante enviado")
                                if supabase is not None and id_db is not None:
                                    supabase.table("inscripciones").update({"estado_pago": "Comprobante enviado"}).eq("id", id_db).execute()
                                st.session_state.insc_estado_pago[i] = "Comprobante enviado"
                                st.info("Estado cambiado a Comprobante enviado.")
                                st.rerun()

    with tab5:
        st.subheader("Registro de cambios (Antes y Después)")
        total_hist = len(st.session_state.hist_fecha)
        if total_hist == 0:
            st.write("Todavía no se realizaron ediciones.")
        else:
            for i in range(total_hist - 1, -1, -1):
                st.write(
                    f"**{st.session_state.hist_fecha[i]}** | "
                    f"Piloto: **{st.session_state.hist_piloto[i]}** | "
                    f"Campo: `{st.session_state.hist_campo[i]}` | "
                    f"Antes: **{st.session_state.hist_antes[i]}** → "
                    f"Después: **{st.session_state.hist_despues[i]}**"
                )


# ---------------------------------------------------------
# MENÚ PRINCIPAL
# ---------------------------------------------------------
def principal():
    st.set_page_config(
        page_title="Inscripciones Enduro Catamarca",
        layout="centered",
    )
    aplicar_estilos()

    supabase = obtener_supabase()
    inicializar_datos(supabase)

    st.sidebar.markdown(
        """
        <div class="sidebar-brand">
            <div class="brand-title">Enduro Catamarca</div>
            <div class="brand-sub">Sistema de Inscripciones</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    opcion = st.sidebar.radio(
        "Menú", ["Formulario de Inscripción", "Panel Privado (Admin)"]
    )
    if opcion == "Formulario de Inscripción":
        mostrar_inscripcion(supabase)
    else:
        mostrar_panel_privado(supabase)


principal()