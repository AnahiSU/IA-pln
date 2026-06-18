import os
import json
import tkinter as tk

from config import CARPETA_REPORTES
from ui.widgets import (
    BG, SURF, TEXT, TEXT_MUT, BORDE, PRIMARY, PRIMARY_D, SECUNDARY,
    GaugeCircular, BarraProgreso, SeccionColapsable, color_por_valor,
    fila_resaltada, badge,
)


class TarjetaReporte(tk.Frame):
    # Fila seleccionable con badge de puntuación, nombre de sesión y fecha.
    def __init__(self, parent, data: dict, on_click, bg=SURF, **kw):
        # Inicializa la tarjeta con colores y enlace al evento de clic.
        super().__init__(parent, bg=BORDE, cursor="hand2", **kw)
        self.bg_normal = bg
        self.bg_hover = SECUNDARY
        self.bg_activa = "#dce8f3"  # azul muy claro, variante de PRIMARY
        self.seleccionada = False
        self.on_click = on_click
        self.interior = tk.Frame(self, bg=bg, cursor="hand2")
        self.interior.pack(fill="both", expand=True, padx=1, pady=1)
        cont = tk.Frame(self.interior, bg=bg, cursor="hand2")
        cont.pack(fill="x", padx=10, pady=8)
        # Badge de puntuación con color semántico.
        punt = data.get("puntuacion", 0)
        color_punt = color_por_valor(punt)
        badge_punt = tk.Frame(cont, bg=color_punt, width=42, height=32)
        badge_punt.pack(side="left", padx=(0, 10))
        badge_punt.pack_propagate(False)
        tk.Label(badge_punt, text=f"{punt:.0f}", font=("Segoe UI", 12, "bold"),bg=color_punt, fg=TEXT).place(relx=0.5, rely=0.5, anchor="center")
        self._badge_punt = badge_punt  # referencia para evitar recolorear
        # Información de sesión y fecha.
        info = tk.Frame(cont, bg=bg)
        info.pack(side="left", fill="x", expand=True)
        tk.Label(info, text=data.get("sesion", "Sesión"), font=("Segoe UI", 10, "bold"),bg=bg, fg=TEXT, anchor="w").pack(anchor="w")
        tk.Label(info, text=data.get("timestamp", ""), font=("Segoe UI", 8),bg=bg, fg=TEXT_MUT, anchor="w").pack(anchor="w")
        # Propagar el evento de click a todos los widgets hijos.
        for widget in (self, self.interior, cont, info, badge_punt):
            widget.bind("<Button-1>", lambda e: self.on_click(self))
        for hijo in info.winfo_children():
            hijo.bind("<Button-1>", lambda e: self.on_click(self))
        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)

    def _on_enter(self, event):
        # Cambia a color hover si no está seleccionada.
        if not self.seleccionada:
            self._set_bg(self.bg_hover)

    def _on_leave(self, event):
        # Restaura color normal si no está seleccionada.
        if not self.seleccionada:
            self._set_bg(self.bg_normal)

    def set_seleccionada(self, valor: bool):
        # Marca la tarjeta como seleccionada y actualiza el fondo.
        self.seleccionada = valor
        self._set_bg(self.bg_activa if valor else self.bg_normal)

    def _set_bg(self, color):
        # Cambia el fondo de todos los widgets internos excepto el badge de puntuación.
        self.interior.config(bg=color)
        for widget in self.interior.winfo_children():
            self._set_bg_recursivo(widget, color)

    def _set_bg_recursivo(self, widget, color):
        # Recursión para cambiar fondo, evitando el badge de puntuación.
        if widget is self._badge_punt:
            return
        try:
            widget.config(bg=color)
        except tk.TclError:
            pass
        for hijo in widget.winfo_children():
            self._set_bg_recursivo(hijo, color)


class PestanaHistorial(tk.Frame):
    # Pestaña con lista de tarjetas a la izquierda y detalle a la derecha.
    def __init__(self, parent, bg=SURF, **kw):
        # Inicializa la pestaña y construye la UI.
        super().__init__(parent, bg=bg, **kw)
        self.bg = bg
        self.reportes = []
        self.tarjetas = []
        self.tarjeta_activa = None
        self._construir_ui()
        self.recargar()

    # ─── CONSTRUCCIÓN DE LA UI ─────────────────────────────────────────────
    def _construir_ui(self):
        # Crea el layout con lista a la izquierda y detalle a la derecha.
        contenedor = tk.Frame(self, bg=self.bg)
        contenedor.pack(fill="both", expand=True, padx=20, pady=20)
        header = tk.Frame(contenedor, bg=self.bg)
        header.pack(fill="x", pady=(0, 12))
        tk.Label(header, text="Historial de análisis", font=("Segoe UI", 13, "bold"),
                  bg=self.bg, fg=TEXT).pack(side="left")
        btn_recargar = tk.Label(header, text="↻  Actualizar", font=("Segoe UI", 9, "bold"),
                                  bg=self.bg, fg=PRIMARY_D, cursor="hand2")
        btn_recargar.pack(side="right")
        btn_recargar.bind("<Button-1>", lambda e: self.recargar())

        cuerpo = tk.Frame(contenedor, bg=self.bg)
        cuerpo.pack(fill="both", expand=True)

        # ── Panel izquierdo: lista de tarjetas ──
        panel_izq = tk.Frame(cuerpo, bg=self.bg, width=270)
        panel_izq.pack(side="left", fill="y", padx=(0, 16))
        panel_izq.pack_propagate(False)
        sb = tk.Scrollbar(panel_izq)
        sb.pack(side="right", fill="y")
        self.canvas_lista = tk.Canvas(panel_izq, bg=self.bg, highlightthickness=0,
                                        yscrollcommand=sb.set)
        self.canvas_lista.pack(side="left", fill="both", expand=True)
        sb.config(command=self.canvas_lista.yview)

        self.frame_lista = tk.Frame(self.canvas_lista, bg=self.bg)
        self._id_frame_lista = self.canvas_lista.create_window(
            (0, 0), window=self.frame_lista, anchor="nw"
        )
        self.frame_lista.bind(
            "<Configure>",
            lambda e: self.canvas_lista.configure(scrollregion=self.canvas_lista.bbox("all"))
        )
        self.canvas_lista.bind(
            "<Configure>",
            lambda e: self.canvas_lista.itemconfig(self._id_frame_lista, width=e.width)
        )
        self.lbl_vacio = tk.Label(
            self.frame_lista,
            text="Aún no hay reportes\nguardados.\n\nAnaliza un audio o\ntexto para comenzar.",
            font=("Segoe UI", 9), bg=self.bg, fg=TEXT_MUT, justify="center"
        )
        # ── Panel derecho: detalle, con encabezado de fondo SECUNDARY ──
        marco_detalle = tk.Frame(cuerpo, bg=BORDE)
        marco_detalle.pack(side="left", fill="both", expand=True)

        interior_detalle = tk.Frame(marco_detalle, bg=SECUNDARY)
        interior_detalle.pack(fill="both", expand=True, padx=1, pady=1)

        sb2 = tk.Scrollbar(interior_detalle)
        sb2.pack(side="right", fill="y")

        self.canvas_detalle = tk.Canvas(interior_detalle, bg=SECUNDARY, highlightthickness=0,
                                          yscrollcommand=sb2.set)
        self.canvas_detalle.pack(side="left", fill="both", expand=True)
        sb2.config(command=self.canvas_detalle.yview)

        self.frame_detalle = tk.Frame(self.canvas_detalle, bg=SECUNDARY)
        self._id_frame = self.canvas_detalle.create_window(
            (0, 0), window=self.frame_detalle, anchor="nw"
        )
        self.frame_detalle.bind(
            "<Configure>",
            lambda e: self.canvas_detalle.configure(scrollregion=self.canvas_detalle.bbox("all"))
        )
        self.canvas_detalle.bind(
            "<Configure>",
            lambda e: self.canvas_detalle.itemconfig(self._id_frame, width=e.width)
        )

        self._mensaje_vacio_detalle()

    def _mensaje_vacio_detalle(self):
        # Muestra mensaje cuando no hay reporte seleccionado.
        for w in self.frame_detalle.winfo_children():
            w.destroy()
        tk.Label(
            self.frame_detalle,
            text="Selecciona un reporte de la lista para ver su detalle.",
            font=("Segoe UI", 10), bg=SECUNDARY, fg=TEXT_MUT
        ).pack(pady=40)

    # ─── CARGA DE DATOS ─────────────────────────────────────────────────────
    def recargar(self):
        # Relee la carpeta de reportes y refresca la lista de tarjetas.
        self.reportes = []
        for t in self.tarjetas:
            t.destroy()
        self.tarjetas = []
        self.tarjeta_activa = None
        self.lbl_vacio.pack_forget()

        if not os.path.isdir(CARPETA_REPORTES):
            self.lbl_vacio.pack(pady=30)
            return

        archivos = [f for f in os.listdir(CARPETA_REPORTES) if f.lower().endswith(".json")]
        archivos.sort(reverse=True)

        if not archivos:
            self.lbl_vacio.pack(pady=30)
            return

        for nombre in archivos:
            ruta = os.path.join(CARPETA_REPORTES, nombre)
            try:
                with open(ruta, "r", encoding="utf-8") as f:
                    data = json.load(f)
            except (json.JSONDecodeError, OSError):
                continue

            self.reportes.append(data)
            tarjeta = TarjetaReporte(
                self.frame_lista, data, on_click=self._seleccionar_tarjeta, bg=self.bg
            )
            tarjeta.pack(fill="x", pady=3)
            tarjeta._data_ref = data  # referencia para recuperar al hacer click
            self.tarjetas.append(tarjeta)

        self._mensaje_vacio_detalle()

    # ─── INTERACCIÓN ────────────────────────────────────────────────────────
    def _seleccionar_tarjeta(self, tarjeta: TarjetaReporte):
        # Maneja la selección de una tarjeta y muestra el detalle.
        if self.tarjeta_activa is not None:
            self.tarjeta_activa.set_seleccionada(False)
        tarjeta.set_seleccionada(True)
        self.tarjeta_activa = tarjeta
        self._mostrar_detalle(tarjeta._data_ref)

    def _mostrar_detalle(self, rep: dict):
        # Renderiza el contenido detallado del reporte seleccionado.
        for w in self.frame_detalle.winfo_children():
            w.destroy()

        bg = SECUNDARY
        punt = rep.get("puntuacion", 0)
        nivel = rep.get("nivel", "")
        subs = rep.get("subpuntuaciones", {})

        marco_card = tk.Frame(self.frame_detalle, bg=SURF)
        marco_card.pack(fill="x", padx=4, pady=4)

        # ── Encabezado: gauge + mensaje general ──
        encabezado = tk.Frame(marco_card, bg=SURF)
        encabezado.pack(fill="x", padx=16, pady=16)

        GaugeCircular(encabezado, punt, nivel, diametro=110, bg=SURF).pack(side="left", padx=(0, 20))

        info = tk.Frame(encabezado, bg=SURF)
        info.pack(side="left", fill="both", expand=True, anchor="n", pady=6)
        tk.Label(info, text=rep.get("sesion", "Sesión"), font=("Segoe UI", 13, "bold"),
                  bg=SURF, fg=TEXT, anchor="w", justify="left").pack(anchor="w")
        tk.Label(info, text=rep.get("timestamp", ""), font=("Segoe UI", 9),
                  bg=SURF, fg=TEXT_MUT, anchor="w").pack(anchor="w")
        tk.Label(info, text=rep.get("mensaje_general", ""), font=("Segoe UI", 10),
                  bg=SURF, fg=TEXT, anchor="w", justify="left", wraplength=420
                  ).pack(anchor="w", pady=(8, 0))

        texto_analizado = rep.get("texto_analizado", "")
        if texto_analizado:
            SeccionColapsable(self.frame_detalle, "Texto analizado", bg=bg).pack(fill="x", padx=4)
            tk.Label(
                self.frame_detalle, text=f"\u201c{texto_analizado}\u201d",
                font=("Segoe UI", 9, "italic"),
                bg=bg, fg=TEXT, wraplength=480, justify="left", anchor="w"
            ).pack(fill="x", anchor="w", padx=4)

        # ── Subpuntuaciones como barras ──
        if subs:
            SeccionColapsable(self.frame_detalle, "Subpuntuaciones", bg=bg).pack(fill="x", padx=4)
            cont_barras = tk.Frame(self.frame_detalle, bg=bg)
            cont_barras.pack(fill="x", anchor="w", padx=4)
            for k, v in subs.items():
                if v is not None:
                    BarraProgreso(cont_barras, k.capitalize(), v, bg=bg).pack(
                        anchor="w", pady=3
                    )

        # ── Muletillas más frecuentes ──
        muls = rep.get("muletillas", {})
        if muls.get("todas"):
            SeccionColapsable(self.frame_detalle, "Muletillas detectadas", bg=bg).pack(fill="x", padx=4)
            cont_mul = tk.Frame(self.frame_detalle, bg=bg)
            cont_mul.pack(fill="x", anchor="w", padx=4)
            for m, c in list(muls["todas"].items())[:6]:
                fila_resaltada(cont_mul, [
                    (f"'{m}'", PRIMARY_D),
                    (f"  ·  {c} repetición(es)", None),
                ], bg=bg).pack(anchor="w", pady=1)

        # ── Recomendaciones ──
        recs = rep.get("recomendaciones", [])
        if recs:
            SeccionColapsable(self.frame_detalle, "Recomendaciones", bg=bg).pack(fill="x", padx=4)
            for r in recs:
                fila = tk.Frame(self.frame_detalle, bg=bg)
                fila.pack(fill="x", anchor="w", pady=2, padx=4)
                badge(fila, r.get("categoria", ""), PRIMARY, bg=bg).pack(side="left", anchor="n", padx=(0, 8))
                tk.Label(fila, text=r.get("texto", ""), font=("Segoe UI", 9), bg=bg, fg=TEXT,
                          wraplength=460, justify="left", anchor="w").pack(side="left", fill="x", expand=True)

        tk.Frame(self.frame_detalle, bg=bg, height=20).pack()