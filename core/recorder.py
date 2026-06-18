import sounddevice as sd
import soundfile as sf
import numpy as np
import threading
from config import SAMPLE_RATE, CANALES, CHUNK_SIZE, AUDIO_TEMP


class Grabador:
    def __init__(self):
        self.grabando = False
        self.frames = []
        self.hilo_grabacion = None
        self.duracion_real = 0.0

    def iniciar(self):
        """Inicia la grabación en un hilo separado para no bloquear la UI."""
        self.grabando = True
        self.frames = []
        self.hilo_grabacion = threading.Thread(target=self._grabar_loop, daemon=True)
        self.hilo_grabacion.start()

    def _grabar_loop(self):
        """Bucle que lee chunks del micrófono y los acumula."""
        with sd.InputStream(
            samplerate=SAMPLE_RATE,
            channels=CANALES,
            dtype='float32',
            blocksize=CHUNK_SIZE
        ) as stream:
            while self.grabando:
                chunk, _ = stream.read(CHUNK_SIZE)
                self.frames.append(chunk.copy())

    def detener(self):
        """Detiene la grabación y guarda el audio en disco."""
        self.grabando = False
        if self.hilo_grabacion:
            self.hilo_grabacion.join(timeout=2)

        if not self.frames:
            return None

        audio_completo = np.concatenate(self.frames, axis=0)
        self.duracion_real = len(audio_completo) / SAMPLE_RATE
        import os
        print("Archivo guardado en:", os.path.abspath(AUDIO_TEMP))
        print("Tamaño del archivo:", os.path.getsize(AUDIO_TEMP), "bytes")
        sf.write(AUDIO_TEMP, audio_completo, SAMPLE_RATE)
        return AUDIO_TEMP

    def get_duracion(self):
        """Devuelve la duración en segundos de la última grabación."""
        return self.duracion_real

    def verificar_microfono(self):
        """Prueba rápida para verificar que el micrófono funciona."""
        try:
            test = sd.rec(int(0.3 * SAMPLE_RATE), samplerate=SAMPLE_RATE,
                          channels=CANALES, dtype='float32')
            sd.wait()
            return True, float(np.abs(test).mean())
        except Exception as e:
            return False, str(e)