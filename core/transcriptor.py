import os
import sys
import subprocess
import whisper
import soundfile as sf
import numpy as np
from config import WHISPER_MODELO


def _asegurar_ffmpeg_windows():
    import shutil
    if shutil.which("ffmpeg"):
        return True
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
            os.environ["PATH"] = ruta + os.pathsep + os.environ.get("PATH", "")
            return True
    return _descargar_ffmpeg_portatil()


def _descargar_ffmpeg_portatil():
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
    url = "https://github.com/BtbN/ffmpeg-builds/releases/download/latest/ffmpeg-master-latest-win64-gpl-shared.zip"
    try:
        zip_path = os.path.join(destino_dir, "ffmpeg_temp.zip")
        print("[EXPRESA] Descargando ffmpeg portátil, por favor espera...")
        urllib.request.urlretrieve(url, zip_path)
        with zipfile.ZipFile(zip_path, 'r') as z:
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
    def __init__(self):
        self.modelo = None
        self.modelo_nombre = WHISPER_MODELO
        self._ffmpeg_listo = False

    def _preparar_ffmpeg(self):
        if not self._ffmpeg_listo:
            if sys.platform == "win32":
                _asegurar_ffmpeg_windows()
            self._ffmpeg_listo = True

    def cargar_modelo(self, callback=None):
        self._preparar_ffmpeg()
        if callback:
            callback(f"Cargando modelo '{self.modelo_nombre}'...")
        self.modelo = whisper.load_model(self.modelo_nombre)
        if callback:
            callback("Modelo listo.")

    def transcribir(self, ruta_audio: str) -> dict:
        self._preparar_ffmpeg()
        if self.modelo is None:
            self.cargar_modelo()

        prompt_muletillas = "Hola, eh, um, ah, este, o sea, bueno, mhm. Sí, ehhh, mm."

        ffmpeg_path = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            "ffmpeg", "bin", "ffmpeg.exe"
        )
        if not os.path.exists(ffmpeg_path):
            ffmpeg_path = "ffmpeg"

        print(f"🔍 ffmpeg_path = {ffmpeg_path}")
        print(f"🔍 ¿Existe ffmpeg? {os.path.exists(ffmpeg_path) if ffmpeg_path != 'ffmpeg' else 'No se verifica (PATH)'}")

        ext = os.path.splitext(ruta_audio)[1].lower()
        if ext != '.wav':
            ruta_wav = ruta_audio + "_temp.wav"
            print("🔄 Convirtiendo a WAV con ffmpeg...")
            try:
                cmd = [
                    ffmpeg_path,
                    "-i", ruta_audio,
                    "-acodec", "pcm_s16le",
                    "-ar", "16000",
                    "-ac", "1",
                    ruta_wav,
                    "-y"
                ]
                subprocess.run(cmd, check=True, capture_output=True)
                print("✅ Conversión completada.")
                audio, sr = sf.read(ruta_wav)
                os.remove(ruta_wav)
            except subprocess.CalledProcessError as e:
                raise RuntimeError(f"Error al convertir con ffmpeg: {e.stderr.decode()}")
            except Exception as e:
                raise RuntimeError(f"Error al leer el WAV convertido: {e}")
        else:
            try:
                audio, sr = sf.read(ruta_audio)
            except Exception as e:
                raise RuntimeError(f"Error al leer WAV con soundfile: {e}")

        audio = audio.astype(np.float32)
        if audio.ndim > 1:
            audio = audio[:, 0]

        print(f"🔊 Audio: {len(audio)/sr:.2f}s, SR={sr} Hz, amplitud máxima={np.max(np.abs(audio)):.4f}")

        print(f"⏳ Iniciando transcripción con Whisper (modelo: {self.modelo_nombre})...")
        try:
            # Llamada simplificada con argumentos compatibles
            resultado = self.modelo.transcribe(
                audio,
                language='es',
                verbose=True,
                initial_prompt=prompt_muletillas,
                fp16=False,
                task='transcribe',
                temperature=0.0
            )
            print("✅ Transcripción completada.")
        except Exception as e:
            print(f"❌ Error en transcripción: {e}")
            raise

        segmentos = []
        for seg in resultado.get("segments", []):
            segmentos.append({
                "inicio": seg["start"],
                "fin": seg["end"],
                "texto": seg["text"].strip(),
            })

        texto_final = resultado["text"].strip()
        print(f"📝 Texto transcrito: '{texto_final}'")
        return {
            "texto": texto_final,
            "segmentos": segmentos,
        }