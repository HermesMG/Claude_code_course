"""
install_shortcut.py
───────────────────
Crea un ícono .ico para el RAG Chatbot y un acceso directo
en el Escritorio del usuario (Windows).

Uso:
    uv run python install_shortcut.py
    (o simplemente doble-clic si Python está en el PATH)
"""

import os
import sys
import subprocess
import textwrap
import tkinter as tk
from tkinter import messagebox
from pathlib import Path

# Forzar UTF-8 en la consola Windows para que los emojis no causen error
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")


# ── Rutas ──────────────────────────────────────────────────────────────────────
PROJECT_DIR = Path(__file__).parent.resolve()
ASSETS_DIR  = PROJECT_DIR / "assets"
ICON_PATH   = ASSETS_DIR  / "ragchatbot.ico"
LAUNCHER    = PROJECT_DIR / "launcher.py"
PYTHONW     = PROJECT_DIR / ".venv" / "Scripts" / "pythonw.exe"
DESKTOP     = Path.home() / "Desktop"
SHORTCUT    = DESKTOP / "RAG Chatbot.lnk"

# ── Paleta (igual que launcher.py) ─────────────────────────────────────────────
BG_COLOR     = (26,  26,  46,  255)   # #1a1a2e
BUBBLE_COLOR = (92,  107, 192, 255)   # #5c6bc0
WHITE        = (255, 255, 255, 255)
TAIL_COLOR   = (70,  84,  170, 255)   # ligeramente más oscuro para el triángulo


# ══════════════════════════════════════════════════════════════════════════════
# 1.  Creación del ícono
# ══════════════════════════════════════════════════════════════════════════════

def _draw_frame(size: int):
    """Dibuja un frame del ícono para una resolución dada."""
    from PIL import Image, ImageDraw, ImageFont

    img  = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # --- fondo circular -------------------------------------------------------
    pad = max(1, size // 16)
    draw.ellipse([pad, pad, size - pad - 1, size - pad - 1], fill=BG_COLOR)

    # --- burbuja de chat (rectángulo redondeado) ------------------------------
    bm   = size // 6          # margen burbuja
    br   = size // 7          # radio de esquinas
    btop = bm
    bbot = size * 11 // 16    # parte inferior de la burbuja

    draw.rounded_rectangle(
        [bm, btop, size - bm, bbot],
        radius=br,
        fill=BUBBLE_COLOR,
    )

    # --- cola de la burbuja (triángulo) ----------------------------------------
    tx   = size // 3
    ty0  = bbot - 2
    ty1  = bbot + size // 9
    draw.polygon(
        [(tx - size // 14, ty0), (tx + size // 10, ty0), (tx, ty1)],
        fill=TAIL_COLOR,
    )

    # --- texto "AI" (solo en tamaños ≥ 32 px) ---------------------------------
    if size >= 32:
        font_size = max(8, size // 3)
        font = _load_font(font_size)

        text = "AI"
        bbox = draw.textbbox((0, 0), text, font=font)
        tw   = bbox[2] - bbox[0]
        th   = bbox[3] - bbox[1]
        tx_  = (size - tw) // 2 - bbox[0]
        ty_  = btop + (bbot - btop - th) // 2 - bbox[1]
        draw.text((tx_, ty_), text, fill=WHITE, font=font)

    return img


def _load_font(size: int):
    """Intenta cargar Segoe UI Bold; cae en la fuente por defecto de PIL."""
    from PIL import ImageFont

    candidates = [
        r"C:\Windows\Fonts\segoeuib.ttf",   # Segoe UI Bold
        r"C:\Windows\Fonts\segoeui.ttf",    # Segoe UI
        r"C:\Windows\Fonts\arialbd.ttf",    # Arial Bold
        r"C:\Windows\Fonts\arial.ttf",      # Arial
    ]
    for path in candidates:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size=size)
            except Exception:
                continue
    return ImageFont.load_default()


def create_icon() -> bool:
    """Genera ragchatbot.ico con múltiples resoluciones. Devuelve True si ok."""
    try:
        from PIL import Image  # noqa: F401 – verificamos disponibilidad
    except ImportError:
        print("  ⚠ Pillow no está disponible; se usará el ícono de Python.")
        return False

    ASSETS_DIR.mkdir(exist_ok=True)

    sizes  = [256, 128, 64, 48, 32, 16]
    frames = [_draw_frame(s) for s in sizes]

    frames[0].save(
        ICON_PATH,
        format="ICO",
        append_images=frames[1:],
    )
    print(f"  ✓ Ícono creado → {ICON_PATH}")
    return True


# ══════════════════════════════════════════════════════════════════════════════
# 2.  Creación del acceso directo (.lnk) via PowerShell / COM
# ══════════════════════════════════════════════════════════════════════════════

def _find_pythonw() -> str:
    """Devuelve la ruta a pythonw.exe (prioriza la del venv del proyecto)."""
    if PYTHONW.exists():
        return str(PYTHONW)
    # Fallback: pythonw junto al intérprete actual
    candidate = Path(sys.executable).with_name("pythonw.exe")
    if candidate.exists():
        return str(candidate)
    return sys.executable   # último recurso (mostrará consola)


def create_shortcut() -> bool:
    """
    Crea RAG Chatbot.lnk en el Escritorio usando WScript.Shell vía PowerShell.
    Devuelve True si se creó correctamente.
    """
    pythonw     = _find_pythonw()
    icon_loc    = str(ICON_PATH) if ICON_PATH.exists() else f"{pythonw},0"

    # Escapar barras invertidas para el here-string de PowerShell
    def ps(p: str) -> str:
        return p.replace("'", "''")   # escapado para string PS con comillas simples

    ps_script = textwrap.dedent(f"""\
        $WshShell            = New-Object -ComObject WScript.Shell
        $Shortcut            = $WshShell.CreateShortcut('{ps(str(SHORTCUT))}')
        $Shortcut.TargetPath       = '{ps(pythonw)}'
        $Shortcut.Arguments        = '"{ps(str(LAUNCHER))}"'
        $Shortcut.WorkingDirectory = '{ps(str(PROJECT_DIR))}'
        $Shortcut.Description      = 'RAG Chatbot - Asistente de IA'
        $Shortcut.IconLocation     = '{ps(icon_loc)}'
        $Shortcut.WindowStyle      = 1
        $Shortcut.Save()
        Write-Output 'OK'
    """)

    result = subprocess.run(
        ["powershell", "-NoProfile", "-Command", ps_script],
        capture_output=True,
        text=True,
    )

    if result.returncode == 0 and "OK" in result.stdout:
        print(f"  ✓ Acceso directo creado → {SHORTCUT}")
        return True
    else:
        print(f"  ✗ Error al crear el acceso directo:\n{result.stderr}")
        return False


# ══════════════════════════════════════════════════════════════════════════════
# 3.  Punto de entrada
# ══════════════════════════════════════════════════════════════════════════════

def _show_result(ok_icon: bool, ok_link: bool) -> None:
    """Muestra un diálogo Tkinter con el resultado de la instalación."""
    root = tk.Tk()
    root.withdraw()   # ocultamos la ventana principal

    if ok_link:
        title = "Instalación completada ✓"
        msg   = (
            "El acceso directo «RAG Chatbot» fue creado en el Escritorio.\n\n"
            "Haz doble clic en él para iniciar la aplicación."
        )
        if not ok_icon:
            msg += "\n\n(El ícono personalizado no pudo generarse; se usó el ícono de Python.)"
        messagebox.showinfo(title, msg)
    else:
        messagebox.showerror(
            "Error de instalación",
            "No se pudo crear el acceso directo.\n"
            "Consulta la consola para ver el detalle del error.",
        )

    root.destroy()


def main() -> None:
    print("\n🔧 Instalando acceso directo de RAG Chatbot…\n")

    print("Paso 1/2 – Generando ícono…")
    ok_icon = create_icon()

    print("Paso 2/2 – Creando acceso directo en el Escritorio…")
    ok_link = create_shortcut()

    print()
    if ok_link:
        print("✅ ¡Listo! Busca «RAG Chatbot» en tu Escritorio.")
    else:
        print("❌ La instalación falló. Revisa los mensajes anteriores.")

    _show_result(ok_icon, ok_link)


if __name__ == "__main__":
    main()
