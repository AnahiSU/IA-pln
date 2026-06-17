#!/usr/bin/env python3
# ============================================================
# main.py - Punto de entrada de EXPRESA
# ============================================================

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def verificar_dependencias():
    faltantes = []
    for mod, pkg in [
        ("ttkbootstrap", "ttkbootstrap"),
        ("whisper",      "openai-whisper"),
        ("sounddevice",  "sounddevice"),
        ("soundfile",    "soundfile"),
    ]:
        try:
            __import__(mod)
        except ImportError:
            faltantes.append(pkg)

    if faltantes:
        print("ERROR: Faltan las siguientes librerías:")
        for f in faltantes:
            print(f"  pip install {f}")
        sys.exit(1)


if __name__ == "__main__":
    verificar_dependencias()
    from ui.app import ExpresaMinimal    # CAMBIADO: ExpresaMinimal -> ExpresaModern
    app = ExpresaMinimal()               # CAMBIADO: ExpresaMinimal -> ExpresaModern
    app.root.mainloop()