#!/usr/bin/env python3
"""
EXPRESA – Interfaz Minimalista (Audio y Texto)
Tonos pasteles suaves, sin emojis, moderna, ligera y con reporte detallado.
"""

import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import threading
import time
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.recorder import Grabador
from core.transcriptor import Transcriptor
from core.analizador import Analizador
from core.tono import AnalizadorTono
from core.reporte import GeneradorReporte

# ─── PALETA PASTEL SUAVE ───────────────────────────────────────────────────────
BG        = "#faf9f6"  # Fondo base (Blanco roto cálido / Alabastro)
SURF      = "#ffffff"  # Paneles y tarjetas (Blanco puro)
PRIMARY   = "#a7c7e7"  # Azul pastel suave
PRIMARY_D = "#92b4d6"  # Azul pastel un poco más oscuro (hover o énfasis)
SECUNDARY = "#eef2f5"  # Gris-azul muy suave para botones secundarios
TEXT      = "#4a4a4a"  # Gris oscuro cálido (más suave que el negro puro)
TEXT_MUT  = "#9e9e9e"  # Gris medio suave para subtítulos
REC_BTN   = "#ffb3ba"  # Rosa pastel (Botón grabar)
REC_ACT   = "#ff9aa2"  # Rosa pastel oscuro (Botón detener)


class BotonPlano(tk.Frame):
    """Botón minimalista personalizado con colores suaves"""
    def __init__(self, parent, text, command, bg=PRIMARY, fg="white", **kw):
        super().__init__(parent, bg=bg, cursor="hand2", **kw)
        self.cmd = command
        # Si el fondo es muy claro (como SECUNDARY), usamos texto oscuro
        color_texto = TEXT if bg == SECUNDARY else fg
        self.lbl = tk.Label(self, text=text, bg=bg, fg=color_texto, 
                            font=("Segoe UI", 10, "bold"), cursor="hand2")
        self.lbl.pack(padx=20, pady=8)
        self.lbl.bind("<Button-1>", lambda e: self.cmd())
        self.bind("<Button-1>", lambda e: self.cmd())
        
    def config_texto(self, texto, bg=None):
        self.lbl.config(text=texto)
        if bg:
            self.config(bg=bg)
            self.lbl.config(bg=bg)
            # Ajustar color de texto si cambia a colores claros/oscuros
            self.lbl.config(fg="white" if bg != SECUNDARY else TEXT)


class ExpresaMinimal:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("EXPRESA")
        self.root.geometry("850x700")
        self.root.configure(bg=BG)

        # Configurar estilos de Tkinter
        style = ttk.Style()
        style.theme_use("default")
        style.configure("TNotebook", background=BG, borderwidth=0)
        style.configure("TNotebook.Tab", background=SECUNDARY, foreground=TEXT_MUT, 
                        padding=[20, 8], font=("Segoe UI", 10, "bold"), borderwidth=0)
        style.map("TNotebook.Tab", background=[("selected", SURF)], foreground=[("selected", PRIMARY_D)])

        # Instancias del backend
        self.grabador = Grabador()
        self.transcriptor = Transcriptor()
        self.analizador = Analizador()
        self.analizador_tono = AnalizadorTono()
        self.gen_reporte = GeneradorReporte()

        self.ruta_audio = None
        self.grabando = False
        self.inicio_grabacion = 0
        self.id_crono = None

        self._construir_ui()

    def _construir_ui(self):
        # Cabecera
        header = tk.Frame(self.root, bg=BG)
        header.pack(fill="x", padx=30, pady=(20, 10))
        tk.Label(header, text="EXPRESA", font=("Segoe UI", 22, "bold"), bg=BG, fg=TEXT).pack(anchor="w")
        tk.Label(header, text="Analisis de comunicacion verbal y escrita", 
                 font=("Segoe UI", 10), bg=BG, fg=TEXT_MUT).pack(anchor="w")

        # Pestañas
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill="both", expand=True, padx=30, pady=10)

        # ---- PESTAÑA AUDIO ----
        tab_audio = tk.Frame(self.notebook, bg=SURF)
        self.notebook.add(tab_audio, text="Analisis de Audio")
        
        cont_audio = tk.Frame(tab_audio, bg=SURF)
        cont_audio.pack(padx=30, pady=30, fill="both", expand=True)

        tk.Label(cont_audio, text="Graba o selecciona un archivo de audio", 
                 font=("Segoe UI", 12, "bold"), bg=SURF, fg=TEXT).pack(anchor="w", pady=(0, 15))

        fila_btns = tk.Frame(cont_audio, bg=SURF)
        fila_btns.pack(anchor="w", fill="x")

        self.btn_grabar = BotonPlano(fila_btns, "Iniciar Grabacion", self._toggle_grabacion, bg=REC_BTN)
        self.btn_grabar.pack(side="left", padx=(0, 10))

        BotonPlano(fila_btns, "Seleccionar Archivo", self._seleccionar_archivo, bg=SECUNDARY).pack(side="left")

        self.lbl_estado_audio = tk.Label(cont_audio, text="Ningun archivo seleccionado", font=("Segoe UI", 10), bg=SURF, fg=TEXT_MUT)
        self.lbl_estado_audio.pack(anchor="w", pady=15)

        BotonPlano(cont_audio, "Analizar Audio", self._analizar_audio, bg=PRIMARY).pack(anchor="w")

        # ---- PESTAÑA TEXTO ----
        tab_texto = tk.Frame(self.notebook, bg=SURF)
        self.notebook.add(tab_texto, text="Analisis de Texto")

        cont_texto = tk.Frame(tab_texto, bg=SURF)
        cont_texto.pack(padx=30, pady=30, fill="both", expand=True)

        tk.Label(cont_texto, text="Ingresa el texto a analizar", 
                 font=("Segoe UI", 12, "bold"), bg=SURF, fg=TEXT).pack(anchor="w", pady=(0, 10))

        # Un borde sutil para el área de texto
        marco_txt = tk.Frame(cont_texto, bg=SECUNDARY, padx=2, pady=2)
        marco_txt.pack(fill="both", expand=True, pady=(0, 15))
        self.txt_entrada = tk.Text(marco_txt, height=6, bg=BG, fg=TEXT, font=("Segoe UI", 11), 
                                   relief="flat", padx=15, pady=15, bd=0)
        self.txt_entrada.pack(fill="both", expand=True)

        BotonPlano(cont_texto, "Analizar Texto", self._analizar_texto, bg=PRIMARY).pack(anchor="w")

        # ---- RESULTADOS (Global con Scrollbar) ----
        self.lbl_estado_general = tk.Label(self.root, text="", font=("Segoe UI", 10, "bold"), bg=BG, fg=PRIMARY_D)
        self.lbl_estado_general.pack(anchor="w", padx=30)

        marco_res = tk.Frame(self.root, bg=SURF)
        marco_res.pack(fill="both", expand=True, padx=30, pady=(0, 20))
        
        sb = tk.Scrollbar(marco_res)
        sb.pack(side="right", fill="y")

        self.txt_resultados = tk.Text(marco_res, bg=SURF, fg=TEXT, font=("Consolas", 10), 
                                      relief="flat", padx=15, pady=15, bd=0, state="disabled",
                                      yscrollcommand=sb.set, wrap="word")
        self.txt_resultados.pack(side="left", fill="both", expand=True)
        sb.config(command=self.txt_resultados.yview)

    # ─── LOGICA DE INTERFAZ ────────────────────────────────────────────────────
    def _toggle_grabacion(self):
        if not self.grabando:
            ok, _ = self.grabador.verificar_microfono()
            if not ok:
                messagebox.showerror("Error", "No se detecto microfono.")
                return
            self.grabando = True
            self.inicio_grabacion = time.time()
            self.grabador.iniciar()
            self.btn_grabar.config_texto("Detener Grabacion", bg=REC_ACT)
            self._actualizar_crono()
        else:
            if self.id_crono: self.root.after_cancel(self.id_crono)
            self.grabando = False
            self.ruta_audio = self.grabador.detener()
            self.btn_grabar.config_texto("Iniciar Grabacion", bg=REC_BTN)
            if self.ruta_audio:
                self.lbl_estado_audio.config(text=f"Grabacion lista ({int(time.time() - self.inicio_grabacion)}s)", fg=PRIMARY_D)
            else:
                self.lbl_estado_audio.config(text="Error al guardar la grabacion", fg=REC_ACT)

    def _actualizar_crono(self):
        if self.grabando:
            segs = int(time.time() - self.inicio_grabacion)
            self.lbl_estado_audio.config(text=f"Grabando... {segs//60:02d}:{segs%60:02d}", fg=REC_ACT)
            self.id_crono = self.root.after(1000, self._actualizar_crono)

    def _seleccionar_archivo(self):
        ruta = filedialog.askopenfilename(filetypes=[("Audio", "*.wav *.mp3 *.m4a *.ogg *.flac")])
        if ruta:
            self.ruta_audio = ruta
            self.lbl_estado_audio.config(text=f"Archivo seleccionado: {os.path.basename(ruta)}", fg=PRIMARY_D)

    def _analizar_audio(self):
        if not self.ruta_audio:
            messagebox.showwarning("Atencion", "Selecciona o graba un audio primero.")
            return
        print(f"[DEBUG] Ruta: {self.ruta_audio}")
        try:
            import soundfile as sf
            duracion = sf.info(self.ruta_audio).duration
            print(f"[DEBUG] Duracion: {duracion}")
        except Exception as e:
            print(f"[DEBUG] Error soundfile: {e}")
            duracion = 60
        self._procesar_analisis(lambda: self._flujo_audio(duracion))


    def _analizar_texto(self):
        texto = self.txt_entrada.get("1.0", "end").strip()
        if len(texto.split()) < 5:
            messagebox.showwarning("Atencion", "Ingresa al menos 5 palabras.")
            return
        duracion = (len(texto.split()) / 130) * 60
        self._procesar_analisis(lambda: self._flujo_texto(texto, duracion))

    # ─── FLUJO DE TRABAJO (THREADS) ────────────────────────────────────────────
    def _procesar_analisis(self, tarea):
        self.lbl_estado_general.config(text="Procesando analisis, por favor espera...", fg=PRIMARY_D)
        self.txt_resultados.config(state="normal")
        self.txt_resultados.delete("1.0", "end")
        self.txt_resultados.config(state="disabled")

        def worker():
            try:
                rep = tarea()
                self.root.after(0, lambda: self._mostrar_resultados(rep))
            except Exception as e:
                self.root.after(0, lambda: messagebox.showerror("Error", str(e)))
            finally:
                self.root.after(0, lambda: self.lbl_estado_general.config(text="Analisis completado.", fg=TEXT_MUT))
        threading.Thread(target=worker, daemon=True).start()

    def _flujo_audio(self, duracion):
        if self.transcriptor.modelo is None:
            self.root.after(0, lambda: self.lbl_estado_general.config(text="Cargando modelo de transcripcion..."))
            self.transcriptor.cargar_modelo()
        self.root.after(0, lambda: self.lbl_estado_general.config(text="Transcribiendo y analizando..."))
        tr = self.transcriptor.transcribir(self.ruta_audio)
        texto = tr.get("texto", "")
        nlp = self.analizador.analizar(texto, duracion, tr.get("segmentos", []))
        tono = self.analizador_tono.analizar(self.ruta_audio)
        rep = self.gen_reporte.generar(nlp, tono, "Analisis de Audio")
        rep["texto_analizado"] = texto  
        return rep

    def _flujo_texto(self, texto, duracion):
        nlp = self.analizador.analizar(texto, duracion)
        rep = self.gen_reporte.generar(nlp, {"disponible": False}, "Analisis de Texto")
        rep["texto_analizado"] = texto  
        return rep

    def _mostrar_resultados(self, rep):
        stats = rep.get("estadisticas", {})
        muls = rep.get("muletillas", {})
        subs = rep.get("subpuntuaciones", {})
        div = rep.get("diversidad", {})
        cla = rep.get("claridad", {})
        coh = rep.get("coherencia", {})
        aser = rep.get("asertividad", {})
        sent = rep.get("sentimiento", {})
        tono = rep.get("tono", {})
        pausas = rep.get("pausas", {})
        
        salida = [
            f"=== RESULTADO GENERAL: {rep.get('puntuacion', 0)}/100 | NIVEL: {rep.get('nivel', '')} ===",
            rep.get("mensaje_general", ""),
            "",
            "--- TEXTO ANALIZADO / TRANSCRIPCION ---",
            rep.get("texto_analizado", "No se detecto texto."),
            "",
            "--- SUBPUNTUACIONES ---"
        ]

        for k, v in subs.items():
            if v is not None:
                salida.append(f" * {k.capitalize()}: {v}/100")

        salida.extend([
            "",
            "--- ANÁLISIS VECTORIAL Y MULETILLAS (TF-IDF) ---",
            f" * Diagnóstico Matemático: {muls.get('diagnostico_mat', 'N/A')}",
            f" * Similitud Coseno      : {muls.get('similitud_maxima', 0)}",
            f" * Patrón más cercano    : '{muls.get('patron_cercano', '')}'",
            "",
            "--- ESTADÍSTICAS LÉXICAS ---",
            f" * Total detectadas      : {muls.get('total', 0)} ({muls.get('porcentaje', 0):.1f}% del discurso)",
        ])

        if muls.get("todas"):
            salida.append(" * Detalle:")
            for m, c in list(muls["todas"].items())[:10]:
                salida.append(f"   - '{m}': {c} repeticiones")
        else:
            salida.append(" * Ninguna muletilla significativa.")

        salida.extend([
            "",
            "--- LENGUAJE Y VOCABULARIO ---",
            f" * Diversidad lexica (TTR) : {div.get('ttr', 0):.3f}",
            f" * Nivel de claridad       : {cla.get('nivel_legibilidad', 'N/A')}",
            f" * Promedio palabras/frase : {cla.get('palabras_por_oracion', 0)}",
            "",
            "--- TONO, ASERTIVIDAD Y COHERENCIA ---",
            f" * Asertividad : {aser.get('nivel_asertividad', 'N/A')}",
            f" * Tono General: {sent.get('tono_general', 'N/A')}",
            f" * Coherencia  : {coh.get('nivel_coherencia', 'N/A')}",
        ])

        if tono.get("disponible"):
            salida.extend([
                "",
                "--- ACUSTICA DE LA VOZ ---",
                f" * Tipo de voz : {tono.get('pitch', {}).get('tipo', 'N/A')}",
                f" * Expresividad: {tono.get('expresividad', {}).get('nivel', 'N/A')}",
                f" * Ritmo       : {tono.get('ritmo', {}).get('tipo', 'N/A')}",
            ])

        if pausas:
            salida.extend([
                "",
                "--- PAUSAS Y SILENCIOS ---",
                f" * Total de pausas   : {pausas.get('total', 0)}",
                f" * Pausas largas(>2s): {pausas.get('largas', 0)}",
                f" * Promedio duracion : {pausas.get('promedio', 0)} seg",
            ])

        salida.extend([
            "",
            "--- RECOMENDACIONES ---"
        ])
        for r in rep.get("recomendaciones", []):
            salida.append(f" * [{r.get('categoria', '')}] {r.get('texto', '')}")

        ejs = rep.get("ejercicios", [])
        if ejs:
            salida.extend([
                "",
                "--- PLAN DE EJERCICIOS SUGERIDO ---"
            ])
            for i, ej in enumerate(ejs, 1):
                salida.append(f" {i}. {ej.get('nombre', '')} [{ej.get('nivel', '')}] ({ej.get('duracion', '')})")
                salida.append(f"    Objetivo: {ej.get('objetivo', '')}")
                salida.append(f"    {ej.get('descripcion', '')}")
                salida.append("")

        self.txt_resultados.config(state="normal")
        self.txt_resultados.delete("1.0", "end")
        self.txt_resultados.insert("1.0", "\n".join(salida))
        self.txt_resultados.config(state="disabled")

if __name__ == "__main__":
    app = ExpresaMinimal()
    app.root.mainloop()
