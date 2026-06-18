# ============================================================
# config.py - Configuración global de EXPRESA
# ============================================================

# --- Audio ---
SAMPLE_RATE  = 16000
CANALES      = 1
CHUNK_SIZE   = 1024

# --- Análisis de pausas ---
PAUSA_MINIMA_SEG = 0.5
PAUSA_LARGA_SEG  = 2.0

# --- Velocidad del habla ---
PALABRAS_POR_MIN_LENTO  = 100
PALABRAS_POR_MIN_NORMAL = 160
PALABRAS_POR_MIN_RAPIDO = 200

# --- Umbrales de muletillas ---
MULETILLA_FRECUENCIA_ALTA  = 5
MULETILLA_FRECUENCIA_MEDIA = 3

# --- Análisis de repeticiones ---
PALABRA_REPETIDA_VENTANA = 10

# --- Diversidad léxica ---
DIVERSIDAD_LEXICA_BUENA = 0.6

# --- Tonalidad ---
PITCH_MIN_HZ = 75
PITCH_MAX_HZ = 400

# --- Rutas ---
AUDIO_TEMP       = "temp_audio.wav"
CARPETA_REPORTES = "reportes"

# --- Modelo Whisper ---
# Opciones: tiny | base | small | medium | large
WHISPER_MODELO = "medium"
