import numpy as np

try:
    import librosa
    LIBROSA_OK = True
except ImportError:
    LIBROSA_OK = False

from config import SAMPLE_RATE, PITCH_MIN_HZ, PITCH_MAX_HZ


class AnalizadorTono:
    """Extrae características acústicas: pitch, energía, expresividad, ritmo."""

    def analizar(self, ruta_audio: str) -> dict:
        """Carga el audio y ejecuta todos los sub-análisis acústicos."""
        if not LIBROSA_OK:
            return {"disponible": False, "msg": "librosa no instalado"}
        try:
            audio, sr = librosa.load(ruta_audio, sr=SAMPLE_RATE, mono=True)
            res = {
                "disponible": True,
                "pitch":    self._pitch(audio, sr),
                "energia":  self._energia(audio, sr),
                "expresividad": self._expresividad(audio, sr),
                "ritmo":    self._ritmo(audio, sr),
            }
            res["perfil"] = self._perfil(res)
            return res
        except Exception as e:
            return {"disponible": False, "msg": str(e)}

    def _pitch(self, audio, sr):
        """Estima el tono fundamental (f0) y lo clasifica como grave, media o aguda."""
        f0, voiced, _ = librosa.pyin(audio, fmin=PITCH_MIN_HZ, fmax=PITCH_MAX_HZ, sr=sr)
        f0v = f0[voiced & ~np.isnan(f0)]
        if len(f0v) == 0:
            return {"error": "Sin voz detectada"}
        prom = float(np.mean(f0v))
        if prom < 130:
            tipo = "Grave"
        elif prom < 200:
            tipo = "Media"
        else:
            tipo = "Aguda"
        return {
            "promedio_hz": round(prom, 1),
            "std_hz": round(float(np.std(f0v)), 1),
            "tipo": tipo,
            "voz_activa_pct": round(len(f0v) / max(len(f0), 1) * 100, 1),
        }

    def _energia(self, audio, sr):
        """Mide el volumen (RMS en dB) y su consistencia a lo largo del audio."""
        rms = librosa.feature.rms(y=audio)[0]
        rms_db = librosa.amplitude_to_db(rms, ref=np.max)
        std = float(np.std(rms_db))
        if std < 5:
            desc = "Muy uniforme"
        elif std < 12:
            desc = "Consistente ✓"
        else:
            desc = "Variable"
        return {"promedio_db": round(float(np.mean(rms_db)), 1),
                "variacion_db": round(std, 1), "descripcion": desc}

    def _expresividad(self, audio, sr):
        """Mide la variación del centroide espectral como indicador de expresividad tonal."""
        centroid = librosa.feature.spectral_centroid(y=audio, sr=sr)[0]
        std = float(np.std(centroid))
        if std < 500:
            nivel = "Baja (monótono)"
        elif std < 1200:
            nivel = "Media ✓"
        else:
            nivel = "Alta (muy expresivo)"
        return {"variacion": round(std, 1), "nivel": nivel}

    def _ritmo(self, audio, sr):
        """Detecta onsets para evaluar la regularidad del ritmo del habla."""
        onsets = librosa.onset.onset_detect(y=audio, sr=sr, units='time')
        if len(onsets) < 2:
            return {"msg": "Audio muy corto"}
        intervalos = np.diff(onsets)
        std = float(np.std(intervalos))
        if std < 0.1:
            tipo = "Muy regular"
        elif std < 0.25:
            tipo = "Natural ✓"
        else:
            tipo = "Irregular"
        return {"onsets": len(onsets),
                "intervalo_prom": round(float(np.mean(intervalos)), 3),
                "tipo": tipo}

    def _perfil(self, r):
        """Resume fortalezas y aspectos a mejorar a partir de los demás sub-análisis."""
        fortalezas, mejoras = [], []
        expr = r.get("expresividad", {}).get("nivel", "")
        if "Alta" in expr or "Media" in expr:
            fortalezas.append("Buena variación tonal")
        elif "Baja" in expr:
            mejoras.append("Trabajar variación de tono para evitar monotonía")

        cons = r.get("energia", {}).get("descripcion", "")
        if "Consistente" in cons:
            fortalezas.append("Volumen uniforme y controlado")
        elif "Variable" in cons:
            mejoras.append("Mantener volumen más constante")

        ritmo = r.get("ritmo", {}).get("tipo", "")
        if "Natural" in ritmo:
            fortalezas.append("Ritmo natural y fluido")
        elif "Irregular" in ritmo:
            mejoras.append("Practicar fluidez rítmica")
        return {"fortalezas": fortalezas, "mejoras": mejoras}