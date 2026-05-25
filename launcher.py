import tkinter as tk
import webbrowser
import subprocess
import sys
import os
import threading
import time

APP_URL = "http://localhost:8000"
BACKEND_DIR = os.path.join(os.path.dirname(__file__), "backend")
UV_PATH = os.path.expanduser(r"~\.local\bin\uv.exe")

server_process = None


def is_server_running():
    try:
        import urllib.request
        urllib.request.urlopen(APP_URL, timeout=1)
        return True
    except Exception:
        return False


def start_server():
    global server_process
    if is_server_running():
        return
    server_process = subprocess.Popen(
        [UV_PATH, "run", "uvicorn", "app:app", "--port", "8000"],
        cwd=BACKEND_DIR,
        creationflags=subprocess.CREATE_NO_WINDOW
    )


def open_app(button, status_label):
    if not is_server_running():
        status_label.config(text="Iniciando...", fg="#f0a500")
        button.config(state="disabled")
        threading.Thread(target=_start_and_open, args=(button, status_label), daemon=True).start()
    else:
        webbrowser.open(APP_URL)


def _start_and_open(button, status_label):
    start_server()
    for _ in range(20):
        time.sleep(1)
        if is_server_running():
            break
    button.config(state="normal")
    status_label.config(text="Abierto ✓", fg="#4caf50")
    webbrowser.open(APP_URL)
    time.sleep(2)
    status_label.config(text="Servidor activo", fg="#4caf50")


def make_draggable(widget, root):
    def on_press(e):
        widget._drag_x = e.x
        widget._drag_y = e.y

    def on_drag(e):
        x = root.winfo_x() + e.x - widget._drag_x
        y = root.winfo_y() + e.y - widget._drag_y
        root.geometry(f"+{x}+{y}")

    widget.bind("<ButtonPress-1>", on_press)
    widget.bind("<B1-Motion>", on_drag)


def build_ui():
    root = tk.Tk()
    root.title("")
    root.overrideredirect(True)       # No title bar
    root.attributes("-topmost", True) # Always on top
    root.attributes("-alpha", 0.92)
    root.configure(bg="#1a1a2e")

    # Position bottom-right corner
    sw = root.winfo_screenwidth()
    sh = root.winfo_screenheight()
    root.geometry(f"160x90+{sw - 180}+{sh - 130}")

    frame = tk.Frame(root, bg="#1a1a2e", padx=8, pady=8)
    frame.pack(fill="both", expand=True)

    status_label = tk.Label(
        frame, text="RAG Chatbot", fg="#a0a0c0", bg="#1a1a2e",
        font=("Segoe UI", 8)
    )
    status_label.pack()

    btn = tk.Button(
        frame,
        text="Abrir Chat ▶",
        bg="#5c6bc0",
        fg="white",
        activebackground="#3949ab",
        activeforeground="white",
        font=("Segoe UI", 10, "bold"),
        relief="flat",
        bd=0,
        padx=10,
        pady=6,
        cursor="hand2",
        command=lambda: open_app(btn, status_label)
    )
    btn.pack(fill="x", pady=(4, 2))

    close_btn = tk.Button(
        frame, text="✕ Cerrar",
        bg="#1a1a2e", fg="#606080",
        activebackground="#2a2a4e", activeforeground="#a0a0c0",
        font=("Segoe UI", 7), relief="flat", bd=0,
        cursor="hand2",
        command=root.destroy
    )
    close_btn.pack()

    # Check server status on startup
    if is_server_running():
        status_label.config(text="Servidor activo", fg="#4caf50")

    make_draggable(frame, root)
    make_draggable(btn, root)

    root.mainloop()


if __name__ == "__main__":
    build_ui()
