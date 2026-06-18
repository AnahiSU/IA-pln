import tkinter as tk

BG        = "#faf9f6"  # Fondo base (Blanco roto cálido / Alabastro)
SURF      = "#ffffff"  # Paneles y tarjetas (Blanco puro)
PRIMARY   = "#a7c7e7"  # Azul pastel suave
PRIMARY_D = "#92b4d6"  # Azul pastel un poco más oscuro
SECUNDARY = "#eef2f5"  # Gris-azul muy suave
TEXT      = "#4a4a4a"  # Gris oscuro cálido
TEXT_MUT  = "#9e9e9e"  # Gris medio suave
REC_BTN   = "#ffb3ba"  # Rosa pastel
REC_ACT   = "#ff9aa2"  # Rosa pastel oscuro
BORDE     = "#e8e6e1"

# Colores semánticos según nivel de desempeño, en versión pastel coherente
COLOR_EXCELENTE = "#8fd9c4"   # verde-azulado pastel (familia fría, como PRIMARY)
COLOR_BUENO     = "#a7c7e7"   # azul pastel (= PRIMARY)
COLOR_MEDIO     = "#f4d9a0"   # durazno/amarillo pastel suave
COLOR_BAJO      = "#ffb3ba"   # rosa pastel (= REC_BTN)


def color_por_valor(valor: float) -> str:
    # Devuelve un color semántico pastel según un valor 0-100.
    if valor >= 80:
        return COLOR_EXCELENTE
    if valor >= 60:
        return COLOR_BUENO
    if valor >= 40:
        return COLOR_MEDIO
    return COLOR_BAJO


def _redondear_rect(canvas, x1, y1, x2, y2, radio=8, **kwargs):
    # Dibuja un rectángulo con esquinas redondeadas en un Canvas.
    puntos = [
        x1 + radio, y1,
        x2 - radio, y1,
        x2, y1,
        x2, y1 + radio,
        x2, y2 - radio,
        x2, y2,
        x2 - radio, y2,
        x1 + radio, y2,
        x1, y2,
        x1, y2 - radio,
        x1, y1 + radio,
        x1, y1,
    ]
    return canvas.create_polygon(puntos, smooth=True, **kwargs)


class BarraProgreso(tk.Frame):
    # Barra horizontal con etiqueta, valor numérico y color dinámico.
    def __init__(self, parent, etiqueta: str, valor: float, max_valor: float = 100,
                 ancho: int = 320, alto: int = 22, bg=SURF, **kw):
        super().__init__(parent, bg=bg, **kw)
        self.ancho = ancho
        self.alto = alto
        self.max_valor = max_valor
        fila = tk.Frame(self, bg=bg)
        fila.pack(fill="x")
        tk.Label(fila, text=etiqueta, font=("Segoe UI", 10), bg=bg, fg=TEXT,width=14, anchor="w").pack(side="left")
        self.canvas = tk.Canvas(fila, width=ancho, height=alto, bg=bg,highlightthickness=0)
        self.canvas.pack(side="left", padx=(6, 8))
        self.lbl_valor = tk.Label(fila, text=f"{valor:.0f}", font=("Segoe UI", 10, "bold"),bg=bg, fg=TEXT, width=4, anchor="w")
        self.lbl_valor.pack(side="left")
        self.set_valor(valor)

    def set_valor(self, valor: float):
        # Actualiza el valor y redibuja la barra con el color correspondiente.
        self.canvas.delete("all")
        valor = max(0, min(valor, self.max_valor))
        color = color_por_valor(valor / self.max_valor * 100)
        _redondear_rect(self.canvas, 1, 1, self.ancho - 1, self.alto - 1,radio=self.alto // 2, fill=BORDE, outline="")
        ancho_relleno = max(self.alto, (valor / self.max_valor) * (self.ancho - 2) + 1)
        if valor > 0:
            _redondear_rect(self.canvas, 1, 1, ancho_relleno, self.alto - 1,radio=self.alto // 2, fill=color, outline="")
        self.lbl_valor.config(text=f"{valor:.0f}", fg=PRIMARY_D)


class GaugeCircular(tk.Frame):
    # Medidor circular (arco) para la puntuación global.
    def __init__(self, parent, valor: float, nivel: str, diametro: int = 150,
                 bg=SURF, **kw):
        super().__init__(parent, bg=bg, **kw)
        self.diametro = diametro
        self.canvas = tk.Canvas(self, width=diametro, height=diametro,bg=bg, highlightthickness=0)
        self.canvas.pack()
        self.lbl_nivel = tk.Label(self, text=nivel, font=("Segoe UI", 11, "bold"),bg=bg, fg=TEXT)
        self.lbl_nivel.pack(pady=(6, 0))
        self.set_valor(valor, nivel)

    def set_valor(self, valor: float, nivel: str):
        # Dibuja el anillo de fondo y el arco de progreso con el color semántico.
        self.canvas.delete("all")
        d = self.diametro
        grosor = max(10, d // 10)
        margen = grosor // 2 + 2
        color = color_por_valor(valor)
        self.canvas.create_arc(
            margen, margen, d - margen, d - margen,
            start=90, extent=359.999, style="arc",
            outline=BORDE, width=grosor
        )
        extent = -(valor / 100) * 360
        if abs(extent) > 0.5:
            self.canvas.create_arc(
                margen, margen, d - margen, d - margen,
                start=90, extent=extent, style="arc",
                outline=color, width=grosor
            )

        self.canvas.create_text(
            d / 2, d / 2 - 6,
            text=f"{valor:.0f}", font=("Segoe UI", int(d * 0.22), "bold"),
            fill=PRIMARY_D
        )
        self.canvas.create_text(
            d / 2, d / 2 + d * 0.18,
            text="/ 100", font=("Segoe UI", int(d * 0.08)),
            fill=TEXT_MUT
        )
        self.lbl_nivel.config(text=nivel, fg=PRIMARY_D)


class TarjetaMetrica(tk.Frame):
    # Tarjeta compacta con título, valor destacado y borde lateral de color.
    def __init__(self, parent, titulo: str, valor_texto: str, descripcion: str = "",
                 nivel_color: str = COLOR_BUENO, bg=SURF, ancho: int = 240, **kw):
        super().__init__(parent, bg=BORDE, **kw)
        interior = tk.Frame(self, bg=bg)
        interior.pack(fill="both", expand=True, padx=(4, 0))
        barra_color = tk.Frame(self, bg=nivel_color, width=4)
        barra_color.place(x=0, y=0, relheight=1)
        contenido = tk.Frame(interior, bg=bg)
        contenido.pack(fill="both", expand=True, padx=14, pady=10)
        tk.Label(contenido, text=titulo.upper(), font=("Segoe UI", 8, "bold"),bg=bg, fg=TEXT_MUT).pack(anchor="w")
        tk.Label(contenido, text=valor_texto, font=("Segoe UI", 16, "bold"),bg=bg, fg=TEXT).pack(anchor="w", pady=(2, 0))
        if descripcion:
            tk.Label(contenido, text=descripcion, font=("Segoe UI", 8),
                      bg=bg, fg=TEXT_MUT, wraplength=ancho - 28, justify="left"
                      ).pack(anchor="w", pady=(2, 0))


class SeccionColapsable(tk.Frame):
    # Encabezado de sección con título y línea divisoria.
    def __init__(self, parent, titulo: str, bg=SURF, **kw):
        super().__init__(parent, bg=bg, **kw)
        fila = tk.Frame(self, bg=bg)
        fila.pack(fill="x", pady=(14, 6))
        tk.Label(fila, text=titulo, font=("Segoe UI", 12, "bold"),bg=bg, fg=PRIMARY_D).pack(side="left")
        linea = tk.Frame(fila, bg=BORDE, height=1)
        linea.pack(side="left", fill="x", expand=True, padx=(10, 0), pady=(8, 0))


def badge(parent, texto: str, color: str, bg=SURF):
    # Crea una pequeña "pastilla" de texto con fondo de color.
    contenedor = tk.Frame(parent, bg=color, bd=0)
    tk.Label(contenedor, text=texto, font=("Segoe UI", 8, "bold"),bg=color, fg=TEXT, padx=8, pady=2).pack()
    return contenedor


def fila_resaltada(parent, segmentos, bg=SURF, font_base=("Segoe UI", 9)):
    # Crea una fila horizontal con segmentos de texto coloreados.
    fila = tk.Frame(parent, bg=bg)
    for segmento, color in segmentos:
        peso = "bold" if color else "normal"
        tk.Label(
            fila, text=segmento, font=(font_base[0], font_base[1], peso),
            bg=bg, fg=(color or TEXT)
        ).pack(side="left")
    return fila