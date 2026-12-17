Importación re
Importación UUID Importación tipo de archivo # instalar en requirements.txt

MAX_MB = 5
EXTENSIONES_PERMITIDAS = {"jpg", "jpeg", "PNG", "pdf"}
MIME_PERMITIDOS = {"image/jpeg", "image/png", "Application/PDF"}


def validar_dni(dni: str) -> bool:
  Regreso Bool(re.fullmatch(r"\d{7,8}", dni.strip()))


def validar_telefono(tel: str) -> bool:
  limpio = re.sub(r"[\s\-\+\(\)]", "", tel)
  Regreso Bool(re.fullmatch(r"\d{8,15}", limpio))


def validar_comprobante(uploaded_file) -> tuple[bool, str, bytes | Ninguno, str]:
  si uploaded_file es Ninguno:
    Regreso Falso, "Falta adjuntar el comprobante.", Ninguno, ""

  # 1. Validar tamaño máximo
  data = uploaded_file.getvalue()
  si len(datos) > MAX_MB * 1024 * 1024:
    Regreso Falso, f"El archivo supera el máximo de {MAX_MB} MB.", Ninguno, ""

  # 2. Validar tipo real por bytes internos (no por el nombre)
  kind = filetype.guess(data)
  si (
 amable es Ninguno
      o kind.extension no en EXTENSIONES_PERMITIDAS
      o kind.mime no en MIME_PERMITIDOS
  ):
    Regreso (
        Falso,
        "Formato no válido. Solo se permiten JPG, PNG o PDF reales.",
        Ninguno,
        "",
    )

  # 3. Renombrar con UUID para evitar inyección de rutas o sobrescrituras
  nombre_seguro = f"{uuid.uuid4().Hex}. {kind.extension}"
  Regreso Cierto, "OK", datos, nombre_seguro
