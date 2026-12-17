Importación re
Importación UUID Importación tipo de archivo # instalar en requirements.txt

MAX_MB = 5
EXTENSIONES_PERMITIDAS = {"jpg", "jpeg", "PNG", "pdf"}
MIME_PERMITIDOS = {"image/jpeg", "image/png", "Application/PDF"}


def validar_texto_basico(texto, minimo=2):
  # Verifica que no esté vacío ni sea demasiado corto
  limpio = texto.strip()
  si len(limpio) < minimo:
    Regreso Falso
  Regreso Cierto


Def validar_dni(DNI):
  # Solo números, entre 7 y 8 dígitos
  limpio = dni.strip()
  Regreso Bool(re.fullmatch(r"\d{7,8}", limpio))


def validar_telefono(teléfono):
  # Permite números, espacios, +, - y paréntesis
  limpio = re.sub(r"[\s\-\+\(\)]", "", teléfono) Regreso Bool(re.fullmatch(r"\d{8,15}", limpio))


Def validar_comprobante(uploaded_file):
  # 1. Verifica que haya archivo
  si uploaded_file es Ninguno:
    Regreso Falso, "Falta adjuntar el comprobante de pago.", Ninguno, ""

  # 2. Verifica tamaño máximo (5 MB)
  datos = uploaded_file.getvalue()
  si len(datos) > MAX_MB * 1024 * 1024:
    Regreso Falso, f"El archivo supera el máximo de {MAX_MB} MB.", Ninguno, ""

  # 3. Verifica el tipo REAL leyendo los bytes internos (evita virus renombrados a .jpg)
  kind = filetype.guess(datos)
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

  # 4. Renombra el archivo con un código aleatorio para seguridad
  nombre_seguro = f"{uuid.uuid4().Hex}. {kind.extension}"
  Regreso Cierto, "OK", datos, nombre_seguro
