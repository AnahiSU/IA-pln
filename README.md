# 🎙️ EXPRESA
## Sistema de Apoyo para Mejorar Habilidades de Comunicación

Interfaz gráfica en Python puro (Tkinter + ttkbootstrap) para analizar tu forma de hablar.

### ¿Qué analiza?
- **Muletillas** — detecta ~60 muletillas comunes en español, clasificadas por severidad
- **Velocidad** — palabras por minuto comparadas con el rango ideal (100–160 ppm)
- **Diversidad léxica** — qué tan variado es tu vocabulario (ratio Type-Token)
- **Repeticiones** — palabras de contenido que aparecen con exceso o muy seguidas
- **Pausas** — silencios cortos y largos entre segmentos de habla
- **Tono y voz** — pitch, expresividad, ritmo y energía vocal
- **Recomendaciones y ejercicios** personalizados según tus resultados

---

## 📦 Instalación

### 1. Requisitos del sistema

**Ubuntu/Debian:**
```bash
sudo apt install portaudio19-dev python3-dev python3-tk ffmpeg
```

**macOS:**
```bash
brew install portaudio ffmpeg
```

**Windows:**
- Instalar [ffmpeg](https://ffmpeg.org/download.html) y agregar al PATH
- Tkinter viene incluido con Python en Windows

### 2. Instalar dependencias Python

```bash
pip install -r requirements.txt
```

> ⚠️ Primera instalación: descarga PyTorch (~1GB) y el modelo Whisper base (~150MB).
> Solo ocurre una vez.

---

## 🚀 Ejecutar

```bash
python main.py
```

Se abre la ventana gráfica de EXPRESA.

---

## 🖥️ Pantallas de la aplicación

| Sección | Descripción |
|---------|-------------|
| 🎙️ Grabar y analizar | Graba desde el micrófono con un clic |
| 📁 Analizar archivo | Carga un .wav / .mp3 / .m4a existente |
| 📝 Ingresar texto | Pega o escribe texto para análisis NLP |
| 📊 Historial | Ver reportes guardados anteriores |
| ⚙️ Configuración | Cambiar modelo Whisper |

---

## 📁 Estructura del proyecto

```
expresa/
├── main.py               # Punto de entrada
├── config.py             # Parámetros configurables
├── requirements.txt
├── core/
│   ├── recorder.py       # Grabación de audio
│   ├── transcriptor.py   # Whisper: voz → texto
│   ├── analizador.py     # NLP: análisis del texto
│   ├── tono.py           # Librosa: análisis acústico
│   └── reporte.py        # Generación de reportes
├── ui/
│   └── app.py            # Interfaz gráfica (Tkinter + ttkbootstrap)
├── data/
│   └── muletillas.py     # Diccionario de muletillas en español
└── reportes/             # Reportes guardados (se crea automáticamente)
```

---

## 🔧 Solución de problemas

**"No module named 'tkinter'"** (Linux):
```bash
sudo apt install python3-tk
```

**Error de micrófono:**
```bash
python -c "import sounddevice; print(sounddevice.query_devices())"
```

**Torch lento (solo CPU):** Es normal. El modelo `tiny` es el más rápido si necesitas velocidad.

**Cambiar modelo Whisper:** Usa la sección ⚙️ Configuración en la app, o edita `config.py` directamente.
