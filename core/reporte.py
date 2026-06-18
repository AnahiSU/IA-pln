import os
import json
from datetime import datetime
from config import CARPETA_REPORTES
from data.ejercicios import BANCO_EJERCICIOS, RECOMENDACIONES_POR_PROBLEMA


class GeneradorReporte:

    def generar(self, nlp: dict, tono: dict, nombre: str = None) -> dict:
        """Construye el diccionario completo del reporte a partir del análisis NLP y de tono."""
        ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        punt = nlp.get("puntuacion", 0)
        subs = nlp.get("subpuntuaciones", {})
        reporte = {
            "sesion":          nombre or f"Sesion {ts}",
            "timestamp":       ts,
            "puntuacion":      punt,
            "nivel":           self._nivel(punt),
            "mensaje_general": self._mensaje(punt),
            "subpuntuaciones": subs,
            "estadisticas":    nlp.get("estadisticas", {}),
            "muletillas":      nlp.get("muletillas", {}),
            "diversidad":      nlp.get("diversidad", {}),
            "repeticiones":    nlp.get("repeticiones", {}),
            "pausas":          nlp.get("pausas", {}),
            "claridad":        nlp.get("claridad", {}),
            "coherencia":      nlp.get("coherencia", {}),
            "sentimiento":     nlp.get("sentimiento", {}),
            "asertividad":     nlp.get("asertividad", {}),
            "complejidad":     nlp.get("complejidad", {}),
            "tono":            tono,
            "recomendaciones": self._recomendaciones(nlp, tono),
            "ejercicios":      self._ejercicios(nlp, tono),
            "resumen_ejecutivo": self._resumen_ejecutivo(nlp, tono, punt),
        }
        return reporte

    def _nivel(self, p):
        """Convierte la puntuación numérica en una etiqueta de nivel."""
        if p >= 85: return "Excelente"
        if p >= 70: return "Muy bueno"
        if p >= 55: return "Bueno"
        if p >= 40: return "En desarrollo"
        return "Requiere practica"

    def _mensaje(self, p):
        """Genera el mensaje general según el rango de puntuación."""
        if p >= 85:
            return "Comunicacion excelente. Tus habilidades estan muy bien desarrolladas."
        if p >= 70:
            return "Muy buen desempeno. Tienes bases solidas con pequenos aspectos a pulir."
        if p >= 55:
            return "Buen comienzo. Con practica constante alcanzaras un nivel excelente."
        if p >= 40:
            return "Hay aspectos importantes por mejorar. La practica diaria hara la diferencia."
        return "Con practica constante y los ejercicios correctos, tu comunicacion mejorara significativamente."

    def _recomendaciones(self, nlp: dict, tono: dict) -> list:
        """Genera recomendaciones priorizadas a partir de las métricas del análisis."""
        recs = []
        muls = nlp.get("muletillas", {})
        subs = nlp.get("subpuntuaciones", {})
        # Muletillas criticas
        if muls.get("criticas"):
            top = list(muls["criticas"].keys())[:3]
            recs.append({
                "prioridad": "alta",
                "texto": f"Elimina el uso frecuente de: {', '.join(repr(m) for m in top)}. "
                         f"Son tus muletillas mas repetidas. Reemplazalas con una pausa de silencio.",
                "categoria": "Muletillas",
            })

        if muls.get("moderadas"):
            top = list(muls["moderadas"].keys())[:2]
            recs.append({
                "prioridad": "media",
                "texto": f"Reduce: {', '.join(repr(m) for m in top)}. Cada vez que las sientas venir, "
                         f"detente 1 segundo antes de hablar.",
                "categoria": "Muletillas",
            })

        # Velocidad
        cat = nlp.get("estadisticas", {}).get("categoria_velocidad", "")
        if "rapido" in cat.lower():
            recs.append({
                "prioridad": "alta",
                "texto": "Hablas muy rapido. Practica leer en voz alta a un ritmo deliberado. "
                         "Recuerda: las pausas no son debilidad, son poder.",
                "categoria": "Velocidad",
            })
        elif cat == "Lento":
            recs.append({
                "prioridad": "media",
                "texto": "Tu ritmo es lento. Un ritmo mas dinamico mantiene la atencion de la audiencia.",
                "categoria": "Velocidad",
            })

        # Vocabulario
        ttr = nlp.get("diversidad", {}).get("ttr", 0.5)
        if ttr < 0.35:
            recs.append({
                "prioridad": "alta",
                "texto": "Vocabulario limitado detectado. Lee mas variado (articulos, literatura, ciencia) "
                         "y practica el ejercicio 'Una palabra nueva por dia'.",
                "categoria": "Vocabulario",
            })
        elif ttr < 0.5:
            recs.append({
                "prioridad": "media",
                "texto": "Puedes enriquecer tu vocabulario. Busca sinonimos para tus palabras mas repetidas.",
                "categoria": "Vocabulario",
            })

        # Coherencia
        if subs.get("coherencia", 100) < 50:
            recs.append({
                "prioridad": "media",
                "texto": "Tu discurso podria ganar coherencia. Usa conectores como 'sin embargo', "
                         "'por lo tanto', 'en consecuencia' para articular mejor las ideas.",
                "categoria": "Coherencia",
            })

        # Asertividad
        if nlp.get("asertividad", {}).get("nivel_asertividad") == "Baja":
            recs.append({
                "prioridad": "media",
                "texto": "Tu discurso tiene muchas expresiones de duda. Habla con mas conviccion: "
                         "en lugar de 'creo que podria ser', di 'es necesario' o 'considero que'.",
                "categoria": "Asertividad",
            })

        # Claridad
        if nlp.get("claridad", {}).get("indice_legibilidad", 60) < 40:
            recs.append({
                "prioridad": "media",
                "texto": "Tu lenguaje es complejo. Usa frases mas cortas (max. 15 palabras) "
                         "y palabras mas sencillas cuando sea posible.",
                "categoria": "Claridad",
            })

        # Tono de voz
        if tono.get("disponible"):
            expr = tono.get("expresividad", {}).get("nivel", "")
            if "Baja" in expr:
                recs.append({
                    "prioridad": "media",
                    "texto": "Voz monotona detectada. Practica 'Teatro de entonacion': "
                             "lee textos con emociones exageradas para ampliar tu rango tonal.",
                    "categoria": "Expresividad",
                })

        if not recs:
            recs.append({
                "prioridad": "info",
                "texto": "Excelente comunicacion en general. Continua practicando para mantener este nivel.",
                "categoria": "General",
            })

        return recs

    def _ejercicios(self, nlp: dict, tono: dict) -> list:
        """Selecciona ejercicios del banco según los problemas detectados en el análisis."""
        claves_ejercicios = []
        muls = nlp.get("muletillas", {})
        subs = nlp.get("subpuntuaciones", {})
        cat = nlp.get("estadisticas", {}).get("categoria_velocidad", "")
        ttr = nlp.get("diversidad", {}).get("ttr", 0.5)

        if muls.get("criticas"):
            claves_ejercicios += RECOMENDACIONES_POR_PROBLEMA["muletillas_alta"]
        elif muls.get("moderadas"):
            claves_ejercicios += RECOMENDACIONES_POR_PROBLEMA["muletillas_media"]

        if "rapido" in cat.lower():
            claves_ejercicios += RECOMENDACIONES_POR_PROBLEMA["velocidad_alta"]
        elif cat == "Lento":
            claves_ejercicios += RECOMENDACIONES_POR_PROBLEMA["velocidad_baja"]

        if ttr < 0.4:
            claves_ejercicios += RECOMENDACIONES_POR_PROBLEMA["vocabulario_bajo"]
        elif ttr < 0.55:
            claves_ejercicios += RECOMENDACIONES_POR_PROBLEMA["vocabulario_medio"]

        if tono.get("disponible"):
            if "Baja" in tono.get("expresividad", {}).get("nivel", ""):
                claves_ejercicios += RECOMENDACIONES_POR_PROBLEMA["expresividad_baja"]

        if subs.get("coherencia", 100) < 50:
            claves_ejercicios += RECOMENDACIONES_POR_PROBLEMA["fluidez_baja"]

        if nlp.get("asertividad", {}).get("nivel_asertividad") == "Baja":
            claves_ejercicios += RECOMENDACIONES_POR_PROBLEMA["claridad_baja"]

        claves_ejercicios.append("grabacion_semanal")

        vistos = set()
        unicas = []
        for c in claves_ejercicios:
            if c not in vistos and c in BANCO_EJERCICIOS:
                vistos.add(c)
                unicas.append(c)

        return [BANCO_EJERCICIOS[c] for c in unicas[:5]]

    def _resumen_ejecutivo(self, nlp: dict, tono: dict, punt: int) -> dict:
        """Construye un resumen compacto de las métricas clave del reporte."""
        subs = nlp.get("subpuntuaciones", {})
        muls = nlp.get("muletillas", {})
        ttr = nlp.get("diversidad", {}).get("ttr", 0)
        cat = nlp.get("estadisticas", {}).get("categoria_velocidad", "-")

        return {
            "puntuacion":   punt,
            "nivel":        self._nivel(punt),
            "fluidez":      subs.get("fluidez", 0),
            "vocabulario":  subs.get("vocabulario", 0),
            "claridad":     subs.get("claridad", 0),
            "coherencia":   subs.get("coherencia", 0),
            "asertividad":  subs.get("asertividad", 0),
            "muletillas_total": muls.get("total", 0),
            "ttr":          round(ttr, 3),
            "velocidad":    cat,
            "tono_voz":     tono.get("pitch", {}).get("tipo", "-") if tono.get("disponible") else "-",
        }

    def guardar(self, reporte: dict, formato: str = "txt") -> str:
        """Guarda el reporte en disco; si formato es 'txt', también guarda una copia .json con el mismo timestamp para que el Historial siempre tenga datos."""
        os.makedirs(CARPETA_REPORTES, exist_ok=True)
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")

        if formato == "json":
            ruta = os.path.join(CARPETA_REPORTES, f"reporte_{ts}.json")
            with open(ruta, "w", encoding="utf-8") as f:
                json.dump(reporte, f, ensure_ascii=False, indent=2)
            return ruta

        # formato == "txt": comportamiento original + copia JSON para el historial
        ruta = os.path.join(CARPETA_REPORTES, f"reporte_{ts}.txt")
        with open(ruta, "w", encoding="utf-8") as f:
            f.write("=" * 60 + "\n")
            f.write("      REPORTE EXPRESA - ANALISIS DE COMUNICACION\n")
            f.write("=" * 60 + "\n\n")
            f.write(f"Sesion    : {reporte.get('sesion', '')}\n")
            f.write(f"Fecha     : {reporte.get('timestamp', '')}\n")
            f.write(f"Puntuacion: {reporte.get('puntuacion', 0)}/100 - {reporte.get('nivel', '')}\n")
            f.write(f"\n{reporte.get('mensaje_general', '')}\n")
            f.write("\n" + "-" * 40 + "\n")
            f.write("SUBPUNTUACIONES:\n")
            for k, v in reporte.get("subpuntuaciones", {}).items():
                if v is not None:
                    f.write(f"  {k.capitalize():15}: {v}/100\n")
            f.write("\n" + "-" * 40 + "\n")
            f.write("MULETILLAS DETECTADAS:\n")
            muls = reporte.get("muletillas", {})
            if muls.get("todas"):
                for m, c in list(muls["todas"].items())[:10]:
                    f.write(f"  '{m}': {c} veces\n")
            else:
                f.write("  Ninguna significativa\n")
            f.write("\n" + "-" * 40 + "\n")
            f.write("RECOMENDACIONES:\n")
            for r in reporte.get("recomendaciones", []):
                f.write(f"  [{r.get('categoria','')}] {r.get('texto','')}\n\n")
            f.write("-" * 40 + "\n")
            f.write("EJERCICIOS SUGERIDOS:\n")
            for e in reporte.get("ejercicios", []):
                f.write(f"\n  [{e.get('nivel','')} | {e.get('duracion','')}] {e.get('nombre','')}\n")
                f.write(f"  Objetivo: {e.get('objetivo','')}\n")
                f.write(f"  {e.get('descripcion','')}\n")

        # Copia automática en JSON con el mismo timestamp, para el historial
        ruta_json = os.path.join(CARPETA_REPORTES, f"reporte_{ts}.json")
        try:
            with open(ruta_json, "w", encoding="utf-8") as f:
                json.dump(reporte, f, ensure_ascii=False, indent=2)
        except OSError:
            pass  # si falla la copia JSON, el .txt ya quedó guardado igual

        return ruta