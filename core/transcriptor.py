import os
import sys
import whisper
from config import WHISPER_MODELO


def _asegurar_ffmpeg_windows():
    """
    En Windows, busca ffmpeg en rutas comunes y lo agrega al PATH
    automáticamente si no está disponible. También descarga una
    versión portátil si no se encuentra ninguna.
    """
    import shutil
    import subprocess

    # Si ya está en el PATH, no hay nada que hacer
    if shutil.which("ffmpeg"):
        return True

    # Rutas comunes donde suele instalarse ffmpeg en Windows
    rutas_comunes = [
        r"C:\ffmpeg\bin",
        r"C:\Program Files\ffmpeg\bin",
        r"C:\Program Files (x86)\ffmpeg\bin",
        os.path.join(os.environ.get("LOCALAPPDATA", ""), "ffmpeg", "bin"),
        os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "ffmpeg", "bin"),
    ]

    for ruta in rutas_comunes:
        ffmpeg_exe = os.path.join(ruta, "ffmpeg.exe")
        if os.path.exists(ffmpeg_exe):
            # Agregar al PATH de esta sesión
            os.environ["PATH"] = ruta + os.pathsep + os.environ.get("PATH", "")
            return True

    # No se encontró: intentar descargar versión portátil pequeña
    return _descargar_ffmpeg_portatil()


def _descargar_ffmpeg_portatil():
    """
    Descarga ffmpeg.exe portátil (versión mínima) directamente
    desde GitHub releases y lo guarda junto al proyecto.
    """
    import urllib.request
    import zipfile

    destino_dir = os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "ffmpeg", "bin"
    )
    destino_exe = os.path.join(destino_dir, "ffmpeg.exe")

    if os.path.exists(destino_exe):
        os.environ["PATH"] = destino_dir + os.pathsep + os.environ.get("PATH", "")
        return True

    os.makedirs(destino_dir, exist_ok=True)

    # URL de ffmpeg estático para Windows (binario pequeño ~70MB)
    url = "https://github.com/BtbN/ffmpeg-builds/releases/download/latest/ffmpeg-master-latest-win64-gpl-shared.zip"

    try:
        zip_path = os.path.join(destino_dir, "ffmpeg_temp.zip")
        print("[EXPRESA] Descargando ffmpeg portátil, por favor espera...")
        urllib.request.urlretrieve(url, zip_path)

        with zipfile.ZipFile(zip_path, 'r') as z:
            # Extraer solo ffmpeg.exe
            for nombre in z.namelist():
                if nombre.endswith("bin/ffmpeg.exe"):
                    data = z.read(nombre)
                    with open(destino_exe, 'wb') as f:
                        f.write(data)
                    break

        os.remove(zip_path)
        os.environ["PATH"] = destino_dir + os.pathsep + os.environ.get("PATH", "")
        return True

    except Exception as e:
        print(f"[EXPRESA] No se pudo descargar ffmpeg: {e}")
        return False


class Transcriptor:
    """Transcribe audio a texto usando Whisper local."""

    def __init__(self):
        self.modelo = None
        self.modelo_nombre = WHISPER_MODELO
        self._ffmpeg_listo = False

    def _preparar_ffmpeg(self):
        """Asegura que ffmpeg esté disponible antes de transcribir."""
        if not self._ffmpeg_listo:
            if sys.platform == "win32":
                _asegurar_ffmpeg_windows()
            self._ffmpeg_listo = True

    def cargar_modelo(self, callback=None):
        """Carga el modelo Whisper en memoria."""
        self._preparar_ffmpeg()
        if callback:
            callback(f"Cargando modelo '{self.modelo_nombre}'...")
        self.modelo = whisper.load_model(self.modelo_nombre)
        if callback:
            callback("Modelo listo.")

    def transcribir(self, ruta_audio: str) -> dict:
        """Transcribe el archivo de audio y retorna texto + segmentos."""
        self._preparar_ffmpeg()

        if self.modelo is None:
            self.cargar_modelo()

        # Prompt que fuerza a Whisper a mantener las muletillas y hesitaciones
        prompt_muletillas = "Hola, eh, um, ah, este, o sea, bueno, mhm. Sí, ehhh, mm."

        resultado = self.modelo.transcribe(
            ruta_audio,
            language='es',
            verbose=False,
            initial_prompt=prompt_muletillas # <-- Parámetro agregado
        )

        segmentos = []
        for seg in resultado.get("segments", []):
            segmentos.append({
                "inicio": seg["start"],
                "fin": seg["end"],
                "texto": seg["text"].strip(),
            })

        return {
            "texto": resultado["text"].strip(),
            "segmentos": segmentos,
        }
