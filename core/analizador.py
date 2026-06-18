import re
import math
import numpy as np
from collections import Counter

from config import (
    MULETILLA_FRECUENCIA_ALTA, MULETILLA_FRECUENCIA_MEDIA,
    PALABRA_REPETIDA_VENTANA, DIVERSIDAD_LEXICA_BUENA,
    PALABRAS_POR_MIN_LENTO, PALABRAS_POR_MIN_NORMAL, PALABRAS_POR_MIN_RAPIDO,
    PAUSA_MINIMA_SEG, PAUSA_LARGA_SEG,
)
from data.muletillas import (
    TODAS_LAS_MULETILLAS, CATEGORIAS_MULETILLAS, DESCRIPCION_CATEGORIAS
)


STOPWORDS_ES = {
    "de", "la", "el", "en", "y", "a", "los", "las", "un", "una", "que", "con", "se",
    "por", "su", "es", "son", "del", "al", "lo", "le", "más", "pero", "como", "ya",
    "sus", "me", "mi", "no", "si", "este", "esta", "esto", "ese", "eso", "para",
    "fue", "ser", "hay", "muy", "bien", "también", "cuando", "tiene", "han", "ha",
    "era", "él", "ella", "ellos", "ellas", "nos", "les", "te", "tu", "tus", "mis",
    "al", "del", "ante", "bajo", "cabe", "con", "contra", "de", "desde", "durante",
    "en", "entre", "hacia", "hasta", "mediante", "para", "por", "según", "sin",
    "sobre", "tras", "versus", "vía", "que", "quien", "cuyo", "donde", "cuando",
    "como", "aunque", "si", "porque", "pues", "sino", "mas", "ya", "aun", "ni",
}

CONECTORES_LOGICOS = {
    "sin embargo", "no obstante", "aunque", "a pesar de", "por lo tanto",
    "en consecuencia", "dado que", "puesto que", "debido a", "ya que",
    "con el fin de", "para que", "de modo que", "de manera que",
    "mientras que", "siempre que", "a menos que", "salvo que",
}

PALABRAS_POSITIVAS = {
    "bien", "bueno", "buena", "excelente", "genial", "fantástico", "maravilloso",
    "positivo", "éxito", "logro", "avance", "mejora", "beneficio", "oportunidad",
    "solución", "efectivo", "eficiente", "claro", "seguro", "confianza",
    "alegre", "feliz", "satisfecho", "orgulloso", "motivado", "inspirado",
    "innovador", "creativo", "productivo", "valioso", "importante", "necesario",
    "útil", "correcto", "adecuado", "apropiado", "conveniente", "favorable",
}

PALABRAS_NEGATIVAS = {
    "mal", "malo", "mala", "terrible", "horrible", "pésimo", "negativo",
    "problema", "error", "fallo", "fracaso", "dificultad", "obstáculo",
    "preocupante", "grave", "crítico", "urgente", "difícil", "complicado",
    "imposible", "inútil", "incorrecto", "inadecuado", "inapropiado",
    "insuficiente", "deficiente", "escaso", "limitado", "incompleto",
    "confuso", "ambiguo", "vago", "impreciso", "incertidumbre", "riesgo",
}

PALABRAS_DUDA = {
    "quizás", "quizá", "tal vez", "acaso", "puede que", "puede ser",
    "no sé", "creo que", "me parece", "supongo", "imagino", "asumo",
    "probablemente", "posiblemente", "seguramente", "a lo mejor",
    "no estoy seguro", "no sé si", "podría ser", "parece que",
}

PALABRAS_ASERTIVAS = {
    "definitivamente", "sin duda", "claramente", "es evidente", "es obvio",
    "estoy convencido", "es necesario", "es fundamental", "es esencial",
    "hay que", "debemos", "es imprescindible", "sin lugar a dudas",
    "afirmo", "aseguro", "garantizo", "confirmo", "demuestro",
}


def tokenizar(texto):
    """Limpia puntuación y separa el texto en palabras."""
    puntuacion = ",.;:!?¿¡\"'()"
    texto = texto.lower()
    for p in puntuacion:
        texto = texto.replace(p, "")
    return texto.split()


def construir_vocabulario(corpus):
    """Crea el espacio vectorial (vocabulario ordenado) a partir del corpus."""
    vocabulario = set()
    for documento in corpus:
        vocabulario.update(tokenizar(documento))
    return list(sorted(vocabulario))


def calcular_tf_idf(corpus, vocabulario):
    """Calcula la matriz TF-IDF del corpus y el vector IDF global."""
    N = len(corpus)
    d = len(vocabulario)
    TF = np.zeros((N, d))

    for i, doc in enumerate(corpus):
        tokens = tokenizar(doc)
        total_terminos = len(tokens)
        if total_terminos == 0:
            continue
        for token in tokens:
            if token in vocabulario:
                j = vocabulario.index(token)
                TF[i, j] += 1 / total_terminos

    IDF = np.zeros(d)
    for j, termino in enumerate(vocabulario):
        doc_count = sum(1 for i in range(N) if TF[i, j] > 0)
        IDF[j] = math.log(N / (1 + doc_count))

    return TF * IDF, IDF


def vectorizar_texto(texto, vocabulario, IDF):
    """Convierte un texto nuevo a vector TF-IDF usando el IDF global del corpus."""
    d = len(vocabulario)
    vector_tf = np.zeros(d)
    tokens = tokenizar(texto)
    total_terminos = len(tokens)

    if total_terminos == 0:
        return np.zeros(d)

    for token in tokens:
        if token in vocabulario:
            j = vocabulario.index(token)
            vector_tf[j] += 1 / total_terminos

    return vector_tf * IDF


def similitud_coseno(vecA, vecB):
    """Mide el ángulo geométrico (similitud) entre dos vectores."""
    producto_punto = np.dot(vecA, vecB)
    normaA = np.linalg.norm(vecA)
    normaB = np.linalg.norm(vecB)
    if normaA == 0 or normaB == 0:
        return 0.0
    return producto_punto / (normaA * normaB)


def texto_a_oraciones_count(palabras: list) -> int:
    """Estima el número de oraciones a partir del conteo de palabras."""
    return max(1, len(palabras) // 15)


class Analizador:
    """Analiza un texto o transcripción y genera el reporte de métricas de comunicación."""

    def analizar(self, texto: str, duracion_segundos: float, segmentos: list = None) -> dict:
        if not texto or len(texto.strip()) < 5:
            return {"error": "Texto muy corto para analizar"}

        texto_limpio = self._normalizar(texto)
        palabras = self._tokenizar(texto_limpio)

        if len(palabras) < 3:
            return {"error": "Texto muy corto"}

        resultados = {
            "texto_original":  texto,
            "texto_limpio":    texto_limpio,
            "estadisticas":    self._estadisticas(palabras, duracion_segundos),
            "muletillas":      self._analizar_muletillas(texto_limpio, palabras),
            "repeticiones":    self._analizar_repeticiones(palabras),
            "diversidad":      self._analizar_diversidad(palabras),
            "pausas":          self._analizar_pausas(segmentos) if segmentos else {},
            "claridad":        self._analizar_claridad(palabras, texto_limpio),
            "coherencia":      self._analizar_coherencia(texto_limpio, palabras),
            "sentimiento":     self._analizar_sentimiento(palabras),
            "asertividad":     self._analizar_asertividad(palabras),
            "complejidad":     self._analizar_complejidad(texto_limpio, palabras),
            "puntuacion":      0,
            "subpuntuaciones": {},
        }

        resultados["subpuntuaciones"] = self._subpuntuaciones(resultados)
        resultados["puntuacion"] = self._puntuacion_global(resultados["subpuntuaciones"])

        return resultados

    def _normalizar(self, texto: str) -> str:
        """Normaliza muletillas alargadas (eeeh, aaah, mmm) y limpia caracteres extraños."""
        texto = texto.lower()
        texto = re.sub(r'\be{2,}h*\b|\beh+\b', 'eh', texto)
        texto = re.sub(r'\ba{2,}h*\b|\bah+\b', 'ah', texto)
        texto = re.sub(r'\bu+m+\b', 'um', texto)
        texto = re.sub(r'\be+m+\b', 'em', texto)
        texto = re.sub(r'\bm{2,}\b', 'mm', texto)
        texto = re.sub(r'[^\w\s¿?¡!áéíóúüñ\-]', ' ', texto)
        texto = re.sub(r'\s+', ' ', texto).strip()
        return texto

    def _tokenizar(self, texto: str) -> list:
        return [p for p in texto.split() if len(p) > 1]

    def _estadisticas(self, palabras: list, duracion: float) -> dict:
        """Calcula velocidad del habla (palabras por minuto) y su categoría."""
        total = len(palabras)
        mins = max(duracion / 60, 0.01)
        ppm = total / mins
        oraciones = max(1, texto_a_oraciones_count(palabras))

        if ppm < PALABRAS_POR_MIN_LENTO:
            cat_vel = "Lento"
            vel_color = "warning"
        elif ppm <= PALABRAS_POR_MIN_NORMAL:
            cat_vel = "Normal ✓"
            vel_color = "success"
        elif ppm <= PALABRAS_POR_MIN_RAPIDO:
            cat_vel = "Rápido"
            vel_color = "warning"
        else:
            cat_vel = "Muy rápido"
            vel_color = "danger"

        return {
            "total_palabras":      total,
            "duracion_seg":        round(duracion, 1),
            "palabras_por_min":    round(ppm, 1),
            "categoria_velocidad": cat_vel,
            "color_velocidad":     vel_color,
            "rango_ideal":         f"{PALABRAS_POR_MIN_LENTO}–{PALABRAS_POR_MIN_NORMAL} ppm",
        }

    def _analizar_muletillas(self, texto: str, palabras: list) -> dict:
        """Detecta muletillas por conteo de patrones y por similitud vectorial TF-IDF."""
        base_datos_muletillas = []
        nombres_patrones = []

        # Corpus de referencia: un "documento" por cada categoría de muletillas
        for nombre_cat, conjunto in CATEGORIAS_MULETILLAS.items():
            base_datos_muletillas.append(" ".join(conjunto))
            nombres_patrones.append(nombre_cat)

        vocabulario = construir_vocabulario(base_datos_muletillas)
        matriz_base_tfidf, vector_idf = calcular_tf_idf(base_datos_muletillas, vocabulario)
        vector_discurso = vectorizar_texto(texto, vocabulario, vector_idf)

        similitudes = [similitud_coseno(vector_discurso, vec_base) for vec_base in matriz_base_tfidf]

        idx_max = np.argmax(similitudes) if similitudes else 0
        max_sim = similitudes[idx_max] if similitudes else 0.0
        patron_detectado = nombres_patrones[idx_max]

        umbral_similitud = 0.15  # reducido porque el corpus por categorías diluye el vector
        if max_sim > umbral_similitud:
            diagnostico_vectorial = "Alta densidad de muletillas (Vectores alineados)"
        else:
            diagnostico_vectorial = "Discurso limpio (Vectores ortogonales)"

        conteo = Counter()
        MULETILLAS_CONTEXTUALES = {"bueno", "pues", "este", "como", "claro", "total", "mira", "viste"}

        for muletilla in TODAS_LAS_MULETILLAS:
            m_lower = muletilla.lower()
            if m_lower in MULETILLAS_CONTEXTUALES:
                patron_inicio = r'(?:^|[.!?¿¡]\s*)\b' + re.escape(m_lower) + r'\b'
                patron_pausa = r'\b' + re.escape(m_lower) + r'\b(?=\s*,)|(?:,\s*)\b' + re.escape(m_lower) + r'\b'
                n = len(re.findall(patron_inicio, texto, flags=re.IGNORECASE)) + \
                    len(re.findall(patron_pausa, texto, flags=re.IGNORECASE))
            else:
                if ' ' in m_lower:
                    n = len(re.findall(re.escape(m_lower), texto, flags=re.IGNORECASE))
                else:
                    n = len(re.findall(r'\b' + re.escape(m_lower) + r'\b', texto, flags=re.IGNORECASE))

            if n > 0:
                conteo[muletilla] = n

        criticas = {m: c for m, c in conteo.items() if c >= MULETILLA_FRECUENCIA_ALTA}
        moderadas = {m: c for m, c in conteo.items() if MULETILLA_FRECUENCIA_MEDIA <= c < MULETILLA_FRECUENCIA_ALTA}
        leves = {m: c for m, c in conteo.items() if c < MULETILLA_FRECUENCIA_MEDIA}

        total = sum(conteo.values())
        ratio = total / max(len(palabras), 1)

        por_categoria = {}
        for cat_nombre, cat_set in CATEGORIAS_MULETILLAS.items():
            encontradas = {m: c for m, c in conteo.items() if m in cat_set}
            if encontradas:
                por_categoria[cat_nombre] = {
                    "items": encontradas,
                    "descripcion": DESCRIPCION_CATEGORIAS.get(cat_nombre, ""),
                    "total_cat": sum(encontradas.values()),
                }

        impacto = f"1 muletilla cada {round(len(palabras) / total, 1)} palabras" if total > 0 else "Sin muletillas detectadas"

        return {
            "total":         total,
            "ratio":         round(ratio, 4),
            "porcentaje":    round(ratio * 100, 2),
            "criticas":      dict(sorted(criticas.items(), key=lambda x: -x[1])),
            "moderadas":     dict(sorted(moderadas.items(), key=lambda x: -x[1])),
            "leves":         dict(sorted(leves.items(), key=lambda x: -x[1])),
            "por_categoria": por_categoria,
            "top5":          dict(conteo.most_common(5)),
            "impacto":       impacto,
            "todas":         dict(conteo.most_common()),
            "similitud_maxima": round(max_sim, 4),
            "patron_cercano":   patron_detectado,
            "diagnostico_mat":  diagnostico_vectorial,
        }

    def _analizar_repeticiones(self, palabras: list) -> dict:
        """Detecta palabras de contenido sobreutilizadas y repeticiones cercanas entre sí."""
        contenido = [p for p in palabras if p not in STOPWORDS_ES and len(p) > 3]
        conteo = Counter(contenido)
        total = len(contenido)

        umbral = max(3, total * 0.05)
        en_exceso = {p: c for p, c in conteo.items() if c >= umbral}

        proximas = []
        ventana = PALABRA_REPETIDA_VENTANA
        for i, palabra in enumerate(palabras):
            if palabra in STOPWORDS_ES or len(palabra) < 4:
                continue
            siguiente = palabras[i + 1:i + ventana + 1]
            if palabra in siguiente:
                dist = siguiente.index(palabra) + 1
                proximas.append({
                    "palabra":  palabra,
                    "posicion": i,
                    "distancia_palabras": dist,
                })

        total_repetidas = sum(c - 1 for c in en_exceso.values())
        indice_redundancia = total_repetidas / max(total, 1)

        return {
            "en_exceso":          en_exceso,
            "proximas":           proximas[:10],
            "top10":              dict(conteo.most_common(10)),
            "indice_redundancia": round(indice_redundancia, 3),
            "total_contenido":    total,
        }

    def _analizar_diversidad(self, palabras: list) -> dict:
        """Calcula diversidad léxica (TTR, MATTR, ratio de hapax)."""
        contenido = [p for p in palabras if p not in STOPWORDS_ES]
        total = len(contenido)
        unicos = len(set(contenido))

        if total == 0:
            return {"ttr": 0, "nivel": "Sin datos", "total": 0, "unicos": 0}

        ttr = unicos / total
        mattr = self._calcular_mattr(contenido, ventana=50)

        conteo = Counter(contenido)
        hapax = sum(1 for c in conteo.values() if c == 1)
        ratio_h = hapax / max(total, 1)

        if ttr >= DIVERSIDAD_LEXICA_BUENA:
            nivel = "Alta"
        elif ttr >= 0.4:
            nivel = "Media"
        else:
            nivel = "Baja"

        return {
            "ttr":            round(ttr, 3),
            "mattr":          round(mattr, 3),
            "ratio_hapax":    round(ratio_h, 3),
            "nivel":          nivel,
            "total":          total,
            "unicos":         unicos,
            "hapax_count":    hapax,
            "palabras_clave": [p for p, c in conteo.most_common(8) if c >= 2],
        }

    def _calcular_mattr(self, palabras: list, ventana: int = 50) -> float:
        """TTR promediado por ventana móvil, más estable que el TTR simple en textos largos."""
        if len(palabras) < ventana:
            return len(set(palabras)) / max(len(palabras), 1)
        ttrs = []
        for i in range(len(palabras) - ventana + 1):
            w = palabras[i:i + ventana]
            ttrs.append(len(set(w)) / ventana)
        return sum(ttrs) / len(ttrs) if ttrs else 0

    def _analizar_pausas(self, segmentos: list) -> dict:
        """Calcula pausas entre segmentos de la transcripción (requiere timestamps)."""
        if not segmentos or len(segmentos) < 2:
            return {}

        pausas = []
        for i in range(1, len(segmentos)):
            gap = segmentos[i]["inicio"] - segmentos[i - 1]["fin"]
            if gap >= PAUSA_MINIMA_SEG:
                pausas.append({
                    "duracion": round(gap, 2),
                    "tipo":     "larga" if gap >= PAUSA_LARGA_SEG else "normal",
                    "contexto": segmentos[i]["texto"][:40],
                })

        largas = [p for p in pausas if p["tipo"] == "larga"]
        normales = [p for p in pausas if p["tipo"] == "normal"]
        prom = sum(p["duracion"] for p in pausas) / max(len(pausas), 1)

        if len(largas) == 0:
            eval_pausa = "Pausas bien distribuidas"
        elif len(largas) <= 2:
            eval_pausa = "Algunas pausas largas — pueden ser estratégicas"
        else:
            eval_pausa = "Muchas pausas largas — trabajar fluidez"

        return {
            "total":      len(pausas),
            "largas":     len(largas),
            "normales":   len(normales),
            "promedio":   round(prom, 2),
            "detalle":    pausas[:8],
            "evaluacion": eval_pausa,
        }

    def _analizar_claridad(self, palabras: list, texto: str) -> dict:
        """Estima legibilidad a partir de longitud de oraciones y sílabas por palabra."""
        if not palabras:
            return {}

        long_prom = sum(len(p) for p in palabras) / len(palabras)
        oraciones = [o.strip() for o in re.split(r'[.!?]+', texto) if o.strip()]
        ppo = sum(len(o.split()) for o in oraciones) / max(len(oraciones), 1)

        if ppo <= 12:
            nivel_or = "Muy concisas"
        elif ppo <= 18:
            nivel_or = "Concisas ✓"
        elif ppo <= 25:
            nivel_or = "Moderadas"
        else:
            nivel_or = "Largas"

        silabas_prom = self._estimar_silabas_prom(palabras)
        ilf = max(0, min(100, 206.84 - 0.60 * (silabas_prom * 100) - 1.02 * ppo))

        if ilf >= 75:
            nivel_ilf = "Muy fácil de entender"
        elif ilf >= 60:
            nivel_ilf = "Fácil"
        elif ilf >= 45:
            nivel_ilf = "Moderado"
        elif ilf >= 30:
            nivel_ilf = "Difícil"
        else:
            nivel_ilf = "Muy difícil"

        dobles_neg = len(re.findall(r'\bno\b.{1,30}\bno\b', texto))

        return {
            "long_prom_palabras":   round(long_prom, 1),
            "palabras_por_oracion": round(ppo, 1),
            "nivel_oraciones":      nivel_or,
            "total_oraciones":      len(oraciones),
            "silabas_prom_palabra": round(silabas_prom, 2),
            "indice_legibilidad":   round(ilf, 1),
            "nivel_legibilidad":    nivel_ilf,
            "dobles_negaciones":    dobles_neg,
        }

    def _estimar_silabas_prom(self, palabras: list) -> float:
        """Cuenta sílabas por aproximación de grupos vocálicos."""
        def contar_silabas(palabra):
            vocales = "aeiouáéíóúü"
            count = 0
            prev_vocal = False
            for c in palabra.lower():
                is_v = c in vocales
                if is_v and not prev_vocal:
                    count += 1
                prev_vocal = is_v
            return max(1, count)

        if not palabras:
            return 2.0
        total_sil = sum(contar_silabas(p) for p in palabras)
        return total_sil / len(palabras)

    def _analizar_coherencia(self, texto: str, palabras: list) -> dict:
        """Evalúa uso de conectores lógicos y consistencia temática entre la primera y segunda mitad del texto."""
        conectores_usados = {}
        for conector in CONECTORES_LOGICOS:
            n = len(re.findall(re.escape(conector.lower()), texto))
            if n > 0:
                conectores_usados[conector] = n

        total_conectores = sum(conectores_usados.values())
        ratio_conectores = (total_conectores / max(len(palabras), 1)) * 100

        if ratio_conectores >= 3:
            nivel_coh = "Alta — discurso bien estructurado"
        elif ratio_conectores >= 1:
            nivel_coh = "Media — estructura aceptable"
        else:
            nivel_coh = "Baja — añadir conectores mejoraría la coherencia"

        mitad = len(palabras) // 2
        primeras = set(p for p in palabras[:mitad] if p not in STOPWORDS_ES)
        segundas = set(p for p in palabras[mitad:] if p not in STOPWORDS_ES)
        solapamiento = len(primeras & segundas) / max(len(primeras | segundas), 1)

        if solapamiento > 0.5:
            progresion = "Temáticamente consistente"
        elif solapamiento > 0.3:
            progresion = "Progresión temática moderada"
        else:
            progresion = "Temas muy dispersos — revisar hilo conductor"

        return {
            "conectores_usados":   conectores_usados,
            "total_conectores":    total_conectores,
            "ratio_conectores":    round(ratio_conectores, 2),
            "nivel_coherencia":    nivel_coh,
            "progresion_tematica": progresion,
            "solapamiento_temas":  round(solapamiento, 3),
        }

    def _analizar_sentimiento(self, palabras: list) -> dict:
        """Calcula polaridad (positivo/neutro/negativo) por conteo de palabras de cada categoría."""
        positivas = [p for p in palabras if p in PALABRAS_POSITIVAS]
        negativas = [p for p in palabras if p in PALABRAS_NEGATIVAS]
        dudas = [p for p in palabras if p in PALABRAS_DUDA]

        n_pos = len(positivas)
        n_neg = len(negativas)
        n_dud = len(dudas)
        total = max(n_pos + n_neg, 1)

        ratio_pos = n_pos / max(len(palabras), 1)
        ratio_neg = n_neg / max(len(palabras), 1)

        polaridad = (n_pos - n_neg) / total

        if polaridad > 0.3:
            tono = "Positivo"
        elif polaridad > -0.3:
            tono = "Neutro"
        else:
            tono = "Negativo"

        return {
            "tono_general":   tono,
            "polaridad":      round(polaridad, 3),
            "palabras_pos":   n_pos,
            "palabras_neg":   n_neg,
            "palabras_duda":  n_dud,
            "ratio_positivo": round(ratio_pos * 100, 1),
            "ratio_negativo": round(ratio_neg * 100, 1),
            "ejemplos_pos":   list(set(positivas))[:5],
            "ejemplos_neg":   list(set(negativas))[:5],
        }

    def _analizar_asertividad(self, palabras: list) -> dict:
        """Mide el balance entre lenguaje asertivo y lenguaje de duda."""
        texto_unido = " ".join(palabras)

        asertivas = [p for p in palabras if p in PALABRAS_ASERTIVAS]
        duda_list = [p for p in palabras if p in PALABRAS_DUDA]

        n_asert = len(asertivas)
        n_duda = len(duda_list)
        ratio = (n_asert - n_duda * 0.5) / max(len(palabras), 1)

        diluidores = [
            "creo que", "me parece", "supongo que", "no estoy seguro",
            "podría ser", "quizás", "tal vez", "no sé si",
        ]
        frases_duda = sum(1 for d in diluidores if d in texto_unido)

        if ratio > 0.05 and frases_duda <= 2:
            nivel = "Alta"
        elif ratio > 0 or frases_duda <= 4:
            nivel = "Media"
        else:
            nivel = "Baja"

        return {
            "nivel_asertividad":  nivel,
            "palabras_asertivas": n_asert,
            "palabras_duda":      n_duda,
            "frases_duda":        frases_duda,
            "ratio_asertividad":  round(ratio, 3),
            "ejemplos_asertivos": list(set(asertivas))[:4],
            "ejemplos_duda":      list(set(duda_list))[:4],
        }

    def _analizar_complejidad(self, texto: str, palabras: list) -> dict:
        """Estima la complejidad del discurso por longitud de palabras y oraciones compuestas."""
        largas = [p for p in palabras if len(p) > 10]
        ratio_largas = len(largas) / max(len(palabras), 1)

        oraciones = [o.strip() for o in re.split(r'[.!?]+', texto) if o.strip()]
        oraciones_compuestas = sum(
            1 for o in oraciones
            if any(c in o for c in ["que", "aunque", "porque", "cuando", "si ", "donde"])
        )
        ratio_compuestas = oraciones_compuestas / max(len(oraciones), 1)

        if ratio_largas > 0.15 and ratio_compuestas > 0.4:
            nivel = "Alto — vocabulario y estructura ricos"
        elif ratio_largas > 0.08 or ratio_compuestas > 0.25:
            nivel = "Medio"
        else:
            nivel = "Básico — lenguaje sencillo y directo"

        return {
            "nivel_complejidad":     nivel,
            "palabras_largas_count": len(largas),
            "ratio_palabras_largas": round(ratio_largas * 100, 1),
            "oraciones_compuestas":  oraciones_compuestas,
            "ratio_compuestas":      round(ratio_compuestas * 100, 1),
            "ejemplos_largas":       list(set(largas))[:5],
        }

    def _subpuntuaciones(self, r: dict) -> dict:
        """Calcula la subpuntuación (0-100) de cada dimensión analizada."""
        subs = {}

        ratio_mul = r["muletillas"].get("ratio", 0)
        pen_mul = min(40, ratio_mul * 300)
        cat_vel = r["estadisticas"].get("categoria_velocidad", "")
        pen_vel = 0 if "Normal" in cat_vel else (15 if "Rápido" in cat_vel or cat_vel == "Lento" else 25)
        subs["fluidez"] = max(0, round(100 - pen_mul - pen_vel))

        ttr = r["diversidad"].get("ttr", 0.5)
        red = r["repeticiones"].get("indice_redundancia", 0)
        subs["vocabulario"] = max(0, round(min(100, ttr * 140 - red * 60)))

        ilf = r["claridad"].get("indice_legibilidad", 50)
        dob_n = r["claridad"].get("dobles_negaciones", 0)
        subs["claridad"] = max(0, round(min(100, ilf - dob_n * 10)))

        ratio_c = r["coherencia"].get("ratio_conectores", 0)
        solap = r["coherencia"].get("solapamiento_temas", 0.5)
        subs["coherencia"] = max(0, round(min(100, ratio_c * 20 + solap * 60 + 20)))

        niv_a = r["asertividad"].get("nivel_asertividad", "Media")
        subs["asertividad"] = {"Alta": 90, "Media": 65, "Baja": 35}.get(niv_a, 65)

        if r.get("pausas"):
            largas = r["pausas"].get("largas", 0)
            total_p = r["pausas"].get("total", 1)
            subs["pausas"] = max(0, round(100 - (largas / max(total_p, 1)) * 60))
        else:
            subs["pausas"] = None

        return subs

    def _puntuacion_global(self, subs: dict) -> int:
        """Combina las subpuntuaciones en una puntuación global ponderada."""
        pesos = {
            "fluidez":     0.30,
            "vocabulario": 0.20,
            "claridad":    0.20,
            "coherencia":  0.15,
            "asertividad": 0.15,
        }
        total = sum(
            subs.get(k, 0) * p
            for k, p in pesos.items()
            if subs.get(k) is not None
        )
        return max(0, min(100, round(total)))