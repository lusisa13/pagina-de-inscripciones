import re
import uuid
import filetype  # instalar en requirements.txt

MAX_MB = 5
EXTENSIONES_PERMITIDAS = {"jpg", "jpeg", "png", "pdf"}
MIME_PERMITIDOS = {"image/jpeg", "image/png", "application/pdf"}


def validar_texto_basico(texto, minimo=2):
  # Verifica que no esté vacío ni sea demasiado corto
  limpio = texto.strip()
  if len(limpio) < minimo:
    return False
  return True


def validar_dni(dni):
  # Solo números, entre 7 y 8 dígitos
  limpio = dni.strip()
  return bool(re.fullmatch(r"\d{7,8}", limpio))


def validar_telefono(telefono):
  # Permite números, espacios, +, - y paréntesis
  limpio = re.sub(r"[\s\-\+\(\)]", "", telefono)
  return bool(re.fullmatch(r"\d{8,15}", limpio))


def validar_comprobante(uploaded_file):
  # 1. Verifica que haya archivo
  if uploaded_file is None:
    return False, "Falta adjuntar el comprobante de pago.", None, ""

  # 2. Verifica tamaño máximo (5 MB)
  datos = uploaded_file.getvalue()
  if len(datos) > MAX_MB * 1024 * 1024:
    return False, f"El archivo supera el máximo de {MAX_MB} MB.", None, ""

  # 3. Verifica el tipo REAL leyendo los bytes internos (evita virus renombrados a .jpg)
  kind = filetype.guess(datos)
  if (
      kind is None
      or kind.extension not in EXTENSIONES_PERMITIDAS
      or kind.mime not in MIME_PERMITIDOS
  ):
    return (
        False,
        "Formato no válido. Solo se permiten JPG, PNG o PDF reales.",
        None,
        "",
    )

  # 4. Renombra el archivo con un código aleatorio para seguridad
  nombre_seguro = f"{uuid.uuid4().hex}.{kind.extension}"
  return True, "OK", datos, nombre_seguro
