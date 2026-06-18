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

from ui.widgets import (
    BG, SURF, TEXT, TEXT_MUT, BORDE,
    PRIMARY, PRIMARY_D, SECUNDARY, REC_BTN, REC_ACT,
    COLOR_EXCELENTE, COLOR_BUENO, COLOR_MEDIO, COLOR_BAJO,
    BarraProgreso, GaugeCircular, TarjetaMetrica, SeccionColapsable,
    color_por_valor, badge, fila_resaltada,
)
from ui.historial import PestanaHistorial


class BotonPlano(tk.Frame):
    # Botón con fondo de color sólido, texto en negrita y padding generoso.
    def __init__(self, parent, text, command, bg=PRIMARY, fg="white", **kw):
        super().__init__(parent, bg=bg, cursor="hand2", highlightthickness=0, **kw)
        self.cmd = command
        color_texto = TEXT if bg == SECUNDARY else fg
        self.lbl = tk.Label(self, text=text, bg=bg, fg=color_texto,
                            font=("Segoe UI", 11, "bold"), cursor="hand2")
        self.lbl.pack(padx=26, pady=11)
        self.lbl.bind("<Button-1>", lambda e: self.cmd())
        self.bind("<Button-1>", lambda e: self.cmd())

    def config_texto(self, texto, bg=None):
        self.lbl.config(text=texto)
        if bg:
            self.config(bg=bg)
            self.lbl.config(bg=bg)
            self.lbl.config(fg="white" if bg != SECUNDARY else TEXT)


class ExpresaMinimal:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("EXPRESA")
        self.root.geometry("950x750")
        self.root.configure(bg=BG)

        style = ttk.Style()
        style.theme_use("default")
        style.configure("TNotebook", background=BG, borderwidth=0)
        style.configure(
            "TNotebook.Tab",
            background=SECUNDARY, foreground=TEXT,
            padding=[22, 10], font=("Segoe UI", 10, "bold"), borderwidth=0
        )
        style.map(
            "TNotebook.Tab",
            background=[("selected", PRIMARY)],
            foreground=[("selected", "white")],
        )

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

    # ─── CONSTRUCCIÓN GENERAL ───────────────────────────────────────────────
    def _construir_ui(self):
        # Construye la ventana principal y el notebook con las pestañas.
        header = tk.Frame(self.root, bg=BG)
        header.pack(fill="x", padx=30, pady=(20, 10))
        tk.Label(header, text="EXPRESA", font=("Segoe UI", 22, "bold"), bg=BG, fg=TEXT).pack(anchor="w")
        tk.Label(header, text="Analisis de comunicacion verbal y escrita",
                 font=("Segoe UI", 11, "bold"), bg=BG, fg=PRIMARY_D).pack(anchor="w")

        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill="both", expand=True, padx=30, pady=10)

        self._construir_tab_audio()
        self._construir_tab_texto()
        self._construir_tab_historial()

    # ─── PESTAÑA AUDIO ──────────────────────────────────────────────────────
    def _construir_tab_audio(self):
        # Crea la pestaña de análisis de audio con sus controles y panel de resultados.
        tab_audio = tk.Frame(self.notebook, bg=SURF)
        self.notebook.add(tab_audio, text="Analisis de Audio")

        cont_audio = tk.Frame(tab_audio, bg=SURF)
        cont_audio.pack(padx=30, pady=30, fill="both", expand=True)

        tk.Label(cont_audio, text="Graba o selecciona un archivo de audio",
                 font=("Segoe UI", 13, "bold"), bg=SURF, fg=PRIMARY_D).pack(anchor="w", pady=(0, 15))

        fila_btns = tk.Frame(cont_audio, bg=SURF)
        fila_btns.pack(anchor="w", fill="x")

        self.btn_grabar = BotonPlano(fila_btns, "Iniciar Grabacion", self._toggle_grabacion, bg=REC_BTN)
        self.btn_grabar.pack(side="left", padx=(0, 10))

        BotonPlano(fila_btns, "Seleccionar Archivo", self._seleccionar_archivo, bg=SECUNDARY).pack(side="left")

        self.lbl_estado_audio = tk.Label(cont_audio, text="Ningun archivo seleccionado",
                                           font=("Segoe UI", 10, "bold"), bg=SURF, fg=TEXT_MUT)
        self.lbl_estado_audio.pack(anchor="w", pady=15)

        BotonPlano(cont_audio, "Analizar Audio", self._analizar_audio, bg=PRIMARY).pack(anchor="w")

        self._resultados_audio = self._construir_panel_resultados(cont_audio)

    # ─── PESTAÑA TEXTO ──────────────────────────────────────────────────────
    def _construir_tab_texto(self):
        # Crea la pestaña de análisis de texto con un área de entrada y panel de resultados.
        tab_texto = tk.Frame(self.notebook, bg=SURF)
        self.notebook.add(tab_texto, text="Analisis de Texto")

        cont_texto = tk.Frame(tab_texto, bg=SURF)
        cont_texto.pack(padx=30, pady=30, fill="both", expand=True)

        tk.Label(cont_texto, text="Ingresa el texto a analizar",
                 font=("Segoe UI", 13, "bold"), bg=SURF, fg=PRIMARY_D).pack(anchor="w", pady=(0, 10))

        marco_txt = tk.Frame(cont_texto, bg=SECUNDARY, padx=2, pady=2)
        marco_txt.pack(fill="x", pady=(0, 15))
        self.txt_entrada = tk.Text(marco_txt, height=6, bg=BG, fg=TEXT, font=("Segoe UI", 11),
                                   relief="flat", padx=15, pady=15, bd=0)
        self.txt_entrada.pack(fill="both", expand=True)

        BotonPlano(cont_texto, "Analizar Texto", self._analizar_texto, bg=PRIMARY).pack(anchor="w")

        self._resultados_texto = self._construir_panel_resultados(cont_texto)

    # ─── PESTAÑA HISTORIAL ──────────────────────────────────────────────────
    def _construir_tab_historial(self):
        # Crea la pestaña de historial usando el widget PestanaHistorial.
        tab_historial = tk.Frame(self.notebook, bg=SURF)
        self.notebook.add(tab_historial, text="Historial")
        self.pestana_historial = PestanaHistorial(tab_historial, bg=SURF)
        self.pestana_historial.pack(fill="both", expand=True)

    # ─── PANEL DE RESULTADOS REUTILIZABLE (scrollable) ─────────────────────
    def _construir_panel_resultados(self, parent):
        # Construye un panel desplazable donde se mostrarán los resultados del análisis.
        self.lbl_estado_general = getattr(self, "lbl_estado_general", None)
        if self.lbl_estado_general is None:
            self.lbl_estado_general = tk.Label(self.root, text="", font=("Segoe UI", 11, "bold"),
                                                 bg=BG, fg=PRIMARY_D)
            self.lbl_estado_general.pack(anchor="w", padx=30)

        # Marco exterior con color BORDE: actúa como borde visible de 2px
        marco_borde = tk.Frame(parent, bg=BORDE)
        marco_borde.pack(fill="both", expand=True, pady=(10, 0))

        marco = tk.Frame(marco_borde, bg=SURF)
        marco.pack(fill="both", expand=True, padx=2, pady=2)

        sb = tk.Scrollbar(marco)
        sb.pack(side="right", fill="y")

        canvas = tk.Canvas(marco, bg=SURF, highlightthickness=0, yscrollcommand=sb.set)
        canvas.pack(side="left", fill="both", expand=True)
        sb.config(command=canvas.yview)

        frame_interior = tk.Frame(canvas, bg=SURF)
        id_frame = canvas.create_window((0, 0), window=frame_interior, anchor="nw")

        frame_interior.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        canvas.bind(
            "<Configure>",
            lambda e: canvas.itemconfig(id_frame, width=e.width)
        )

        tk.Label(frame_interior, text="Aún no hay un análisis para mostrar.",
                  font=("Segoe UI", 10), bg=SURF, fg=TEXT_MUT).pack(pady=40)

        return frame_interior

    # ─── LOGICA DE GRABACIÓN ────────────────────────────────────────────────
    def _toggle_grabacion(self):
        # Inicia o detiene la grabación de audio.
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
        # Actualiza el cronómetro mientras se graba.
        if self.grabando:
            segs = int(time.time() - self.inicio_grabacion)
            self.lbl_estado_audio.config(text=f"Grabando... {segs//60:02d}:{segs%60:02d}", fg=REC_ACT)
            self.id_crono = self.root.after(1000, self._actualizar_crono)

    def _seleccionar_archivo(self):
        # Abre un diálogo para seleccionar un archivo de audio.
        ruta = filedialog.askopenfilename(filetypes=[("Audio", "*.wav *.mp3 *.m4a *.ogg *.flac")])
        if ruta:
            self.ruta_audio = ruta
            self.lbl_estado_audio.config(text=f"Archivo seleccionado: {os.path.basename(ruta)}", fg=PRIMARY_D)

    def _analizar_audio(self):
        # Dispara el análisis del audio seleccionado.
        if not self.ruta_audio:
            messagebox.showwarning("Atencion", "Selecciona o graba un audio primero.")
            return
        try:
            import soundfile as sf
            duracion = sf.info(self.ruta_audio).duration
        except Exception:
            duracion = 60
        self._procesar_analisis(lambda: self._flujo_audio(duracion), self._resultados_audio)

    def _analizar_texto(self):
        # Dispara el análisis del texto ingresado.
        texto = self.txt_entrada.get("1.0", "end").strip()
        if len(texto.split()) < 5:
            messagebox.showwarning("Atencion", "Ingresa al menos 5 palabras.")
            return
        duracion = (len(texto.split()) / 130) * 60
        self._procesar_analisis(lambda: self._flujo_texto(texto, duracion), self._resultados_texto)

    # ─── FLUJO DE TRABAJO (THREADS) ─────────────────────────────────────────
    def _procesar_analisis(self, tarea, panel_destino):
        # Ejecuta el análisis en un hilo separado y muestra los resultados en el panel.
        self.lbl_estado_general.config(text="Procesando analisis, por favor espera...", fg=PRIMARY_D)
        for w in panel_destino.winfo_children():
            w.destroy()
        tk.Label(panel_destino, text="Analizando, esto puede tardar unos segundos...",
                  font=("Segoe UI", 10), bg=SURF, fg=TEXT_MUT).pack(pady=40)

        def worker():
            try:
                rep = tarea()
                self.root.after(0, lambda: self._mostrar_resultados(rep, panel_destino))
            except Exception as e:
                mensaje_error = str(e)
                self.root.after(0, lambda msg=mensaje_error: messagebox.showerror("Error", msg))
            finally:
                self.root.after(0, lambda: self.lbl_estado_general.config(text="Analisis completado.", fg=TEXT_MUT))
                self.root.after(0, self.pestana_historial.recargar)
        threading.Thread(target=worker, daemon=True).start()

    def _flujo_audio(self, duracion):
        # Flujo de trabajo para audio: transcripción, análisis NLP y tono, generación de reporte.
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
        self.gen_reporte.guardar(rep, formato="txt")
        return rep

    def _flujo_texto(self, texto, duracion):
        # Flujo de trabajo para texto: análisis NLP, generación de reporte.
        nlp = self.analizador.analizar(texto, duracion)
        rep = self.gen_reporte.generar(nlp, {"disponible": False}, "Analisis de Texto")
        rep["texto_analizado"] = texto
        self.gen_reporte.guardar(rep, formato="txt")
        return rep

    # ─── RENDERIZADO VISUAL DE RESULTADOS ───────────────────────────────────
    def _mostrar_resultados(self, rep: dict, panel: tk.Frame):
        # Construye dinámicamente el reporte visual dentro de `panel`.
        for w in panel.winfo_children():
            w.destroy()

        bg = SURF
        punt = rep.get("puntuacion", 0)
        nivel = rep.get("nivel", "")
        subs = rep.get("subpuntuaciones", {})
        stats = rep.get("estadisticas", {})
        muls = rep.get("muletillas", {})
        div = rep.get("diversidad", {})
        cla = rep.get("claridad", {})
        coh = rep.get("coherencia", {})
        aser = rep.get("asertividad", {})
        sent = rep.get("sentimiento", {})
        tono = rep.get("tono", {})
        pausas = rep.get("pausas", {})

        # ── Bloque superior: Gauge + mensaje + texto transcrito ──
        bloque_top = tk.Frame(panel, bg=bg)
        bloque_top.pack(fill="x", pady=(6, 0))

        GaugeCircular(bloque_top, punt, nivel, diametro=140, bg=bg).pack(side="left", padx=(0, 24))

        info = tk.Frame(bloque_top, bg=bg)
        info.pack(side="left", fill="both", expand=True, anchor="n", pady=14)
        tk.Label(info, text=rep.get("mensaje_general", ""), font=("Segoe UI", 11, "bold"),
                  bg=bg, fg=TEXT, anchor="w", justify="left", wraplength=560).pack(anchor="w")

        texto_analizado = rep.get("texto_analizado", "")
        if texto_analizado:
            tk.Label(info, text="Texto analizado:", font=("Segoe UI", 9, "bold"),
                      bg=bg, fg=TEXT_MUT, anchor="w").pack(anchor="w", pady=(12, 2))
            tk.Label(info, text=f"\u201c{texto_analizado}\u201d", font=("Segoe UI", 9, "italic"),
                      bg=bg, fg=TEXT, anchor="w", justify="left", wraplength=560).pack(anchor="w")

        # ── Tarjetas de métricas clave ──
        SeccionColapsable(panel, "Métricas clave", bg=bg).pack(fill="x")
        fila_tarjetas = tk.Frame(panel, bg=bg)
        fila_tarjetas.pack(fill="x", anchor="w")

        ttr = div.get("ttr", 0)
        ppm = stats.get("palabras_por_min", 0)
        cat_vel = stats.get("categoria_velocidad", "N/A")
        nivel_legib = cla.get("nivel_legibilidad", "N/A")

        TarjetaMetrica(
            fila_tarjetas, "Velocidad", f"{ppm:.0f} ppm", cat_vel,
            nivel_color=color_por_valor(100 if "Normal" in cat_vel else 55)
        ).pack(side="left", padx=(0, 10), pady=6)

        TarjetaMetrica(
            fila_tarjetas, "Diversidad léxica", f"{ttr:.2f}", div.get("nivel", "N/A"),
            nivel_color=color_por_valor(ttr * 100)
        ).pack(side="left", padx=10, pady=6)

        TarjetaMetrica(
            fila_tarjetas, "Claridad", nivel_legib, "Índice de legibilidad",
            nivel_color=color_por_valor(subs.get("claridad", 50) or 50)
        ).pack(side="left", padx=10, pady=6)

        TarjetaMetrica(
            fila_tarjetas, "Muletillas", f"{muls.get('total', 0)}",
            f"{muls.get('porcentaje', 0):.1f}% del discurso",
            nivel_color=color_por_valor(100 - min(muls.get('porcentaje', 0), 100))
        ).pack(side="left", padx=(10, 0), pady=6)

        # ── Subpuntuaciones como barras de progreso ──
        SeccionColapsable(panel, "Subpuntuaciones", bg=bg).pack(fill="x")
        cont_barras = tk.Frame(panel, bg=bg)
        cont_barras.pack(fill="x", anchor="w")
        for k, v in subs.items():
            if v is not None:
                BarraProgreso(cont_barras, k.capitalize(), v, bg=bg).pack(anchor="w", pady=3)

        # ── Análisis vectorial TF-IDF ──
        SeccionColapsable(panel, "Análisis vectorial de muletillas (TF-IDF)", bg=bg).pack(fill="x")
        cont_tfidf = tk.Frame(panel, bg=bg)
        cont_tfidf.pack(fill="x", anchor="w")

        diag = muls.get("diagnostico_mat", "N/A")
        es_alto = "Alta densidad" in diag
        color_diag = COLOR_BAJO if es_alto else COLOR_EXCELENTE

        fila_resaltada(cont_tfidf, [
            ("Diagnóstico: ", None),
            (diag, color_diag if es_alto else PRIMARY_D),
        ]).pack(anchor="w", pady=2)

        fila_resaltada(cont_tfidf, [
            ("Similitud coseno: ", None),
            (f"{muls.get('similitud_maxima', 0)}", PRIMARY_D),
            ("   ·   Patrón más cercano: ", None),
            (f"'{muls.get('patron_cercano', '')}'", PRIMARY_D),
        ]).pack(anchor="w", pady=(0, 4))

        if muls.get("todas"):
            cont_detalle = tk.Frame(cont_tfidf, bg=bg)
            cont_detalle.pack(fill="x", anchor="w", pady=(8, 0))
            for m, c in list(muls["todas"].items())[:8]:
                fila_resaltada(cont_detalle, [
                    (f"'{m}'", PRIMARY_D),
                    (f"  ·  {c} repetición(es)", None),
                ]).pack(anchor="w", pady=1)

        # ── Tono, asertividad y coherencia ──
        SeccionColapsable(panel, "Tono, asertividad y coherencia", bg=bg).pack(fill="x")
        cont_tac = tk.Frame(panel, bg=bg)
        cont_tac.pack(fill="x", anchor="w")
        fila_badges = tk.Frame(cont_tac, bg=bg)
        fila_badges.pack(anchor="w")
        badge(fila_badges, f"Asertividad: {aser.get('nivel_asertividad', 'N/A')}",
               color_por_valor(subs.get('asertividad', 50) or 50), bg=bg).pack(side="left", padx=(0, 6))
        badge(fila_badges, f"Tono: {sent.get('tono_general', 'N/A')}",
               COLOR_BUENO, bg=bg).pack(side="left", padx=6)
        badge(fila_badges, f"Coherencia: {coh.get('nivel_coherencia', 'N/A').split(' —')[0]}",
               color_por_valor(subs.get('coherencia', 50) or 50), bg=bg).pack(side="left", padx=6)

        # ── Acústica de la voz (solo si hay audio) ──
        if tono.get("disponible"):
            SeccionColapsable(panel, "Acústica de la voz", bg=bg).pack(fill="x")
            cont_acust = tk.Frame(panel, bg=bg)
            cont_acust.pack(fill="x", anchor="w")
            fila_acust = tk.Frame(cont_acust, bg=bg)
            fila_acust.pack(anchor="w")
            badge(fila_acust, f"Voz: {tono.get('pitch', {}).get('tipo', 'N/A')}",
                   COLOR_BUENO, bg=bg).pack(side="left", padx=(0, 6))
            badge(fila_acust, f"Expresividad: {tono.get('expresividad', {}).get('nivel', 'N/A')}",
                   COLOR_MEDIO, bg=bg).pack(side="left", padx=6)
            badge(fila_acust, f"Ritmo: {tono.get('ritmo', {}).get('tipo', 'N/A')}",
                   COLOR_BUENO, bg=bg).pack(side="left", padx=6)

        # ── Pausas y silencios ──
        if pausas:
            SeccionColapsable(panel, "Pausas y silencios", bg=bg).pack(fill="x")
            fila_resaltada(panel, [
                ("Total: ", None), (f"{pausas.get('total', 0)}", PRIMARY_D),
                ("   ·   Pausas largas (>2s): ", None),
                (f"{pausas.get('largas', 0)}", COLOR_BAJO if pausas.get('largas', 0) > 2 else PRIMARY_D),
                ("   ·   Promedio: ", None), (f"{pausas.get('promedio', 0)} seg", PRIMARY_D),
            ]).pack(anchor="w")

        # ── Recomendaciones ──
        recs = rep.get("recomendaciones", [])
        if recs:
            SeccionColapsable(panel, "Recomendaciones", bg=bg).pack(fill="x")
            for r in recs:
                fila = tk.Frame(panel, bg=bg)
                fila.pack(fill="x", anchor="w", pady=3)
                color_prior = {"alta": COLOR_BAJO, "media": COLOR_MEDIO, "info": COLOR_BUENO}.get(
                    r.get("prioridad", "info"), COLOR_BUENO
                )
                badge(fila, r.get("categoria", ""), color_prior, bg=bg).pack(side="left", anchor="n", padx=(0, 8))
                tk.Label(fila, text=r.get("texto", ""), font=("Segoe UI", 9), bg=bg, fg=TEXT,
                          wraplength=580, justify="left", anchor="w").pack(side="left", fill="x", expand=True)

        # ── Plan de ejercicios sugerido ──
        ejs = rep.get("ejercicios", [])
        if ejs:
            SeccionColapsable(panel, "Plan de ejercicios sugerido", bg=bg).pack(fill="x")
            for i, ej in enumerate(ejs, 1):
                tarjeta_ej = tk.Frame(panel, bg=BORDE, pady=1)
                tarjeta_ej.pack(fill="x", anchor="w", pady=4)
                interior_ej = tk.Frame(tarjeta_ej, bg=bg)
                interior_ej.pack(fill="x", padx=1, pady=1)
                cont_ej = tk.Frame(interior_ej, bg=bg)
                cont_ej.pack(fill="x", padx=14, pady=10)

                cabecera_ej = tk.Frame(cont_ej, bg=bg)
                cabecera_ej.pack(fill="x", anchor="w")
                tk.Label(cabecera_ej, text=f"{i}. {ej.get('nombre', '')}",
                          font=("Segoe UI", 10, "bold"), bg=bg, fg=TEXT).pack(side="left")
                badge(cabecera_ej, ej.get("nivel", ""), PRIMARY, bg=bg).pack(side="left", padx=(8, 0))
                tk.Label(cabecera_ej, text=ej.get("duracion", ""), font=("Segoe UI", 8),
                          bg=bg, fg=TEXT_MUT).pack(side="right")

                tk.Label(cont_ej, text=f"Objetivo: {ej.get('objetivo', '')}",
                          font=("Segoe UI", 9, "italic"), bg=bg, fg=TEXT_MUT, anchor="w",
                          wraplength=600, justify="left").pack(anchor="w", pady=(4, 0))
                tk.Label(cont_ej, text=ej.get("descripcion", ""), font=("Segoe UI", 9),
                          bg=bg, fg=TEXT, anchor="w", wraplength=600, justify="left"
                          ).pack(anchor="w", pady=(4, 0))

        tk.Frame(panel, bg=bg, height=20).pack()


if __name__ == "__main__":
    app = ExpresaMinimal()
    app.root.mainloop()