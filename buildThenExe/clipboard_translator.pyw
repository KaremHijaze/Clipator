import time
import threading
import tkinter as tk
from tkinter import ttk, messagebox
import json
import os
import sys
import socket
import pyperclip
from PIL import Image, ImageDraw
import pystray

BASE_DIR = os.path.dirname(sys.executable) if getattr(sys, "frozen", False) else os.path.dirname(os.path.abspath(__file__))
RESOURCE_DIR = sys._MEIPASS if getattr(sys, "frozen", False) else BASE_DIR
SETTINGS_FILE = os.path.join(BASE_DIR, "translator_settings.json")
ICON_FILE = os.path.join(RESOURCE_DIR, "clipator.ico")
LOCK_PORT = 19847

LANGUAGES = {
    "English": "en",
    "Arabic": "ar",
    "Hebrew": "iw",
    "Japanese": "ja",
    "Chinese (Simplified)": "zh-CN",
    "Chinese (Traditional)": "zh-TW",
    "Korean": "ko",
    "Russian": "ru",
    "French": "fr",
    "German": "de",
    "Spanish": "es",
    "Turkish": "tr",
    "Italian": "it",
    "Portuguese": "pt",
}

FONT_SIZES = [8, 9, 10, 11, 12, 13, 14, 16, 18, 20]

def check_single_instance():
    try:
        lock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        lock.bind(("127.0.0.1", LOCK_PORT))
        lock.listen(1)
        return lock
    except OSError:
        root = tk.Tk()
        root.withdraw()
        messagebox.showinfo("Clipator", "Clipator is already running.")
        sys.exit(0)

lock_socket = check_single_instance()

def load_settings():
    try:
        with open(SETTINGS_FILE, "r") as f:
            return json.load(f)
    except Exception:
        return {}

def save_settings():
    try:
        with open(SETTINGS_FILE, "w") as f:
            json.dump({"target_lang_name": target_lang_name, "font_size": font_size}, f, indent=2)
    except Exception:
        pass

settings = load_settings()
target_lang_name = settings.get("target_lang_name", "English")
font_size = settings.get("font_size", 10)

enabled = True
last_clipboard = ""
popup_window = None
tray_icon = None

def get_clipboard_text():
    try:
        text = pyperclip.paste()
        if isinstance(text, str) and len(text.strip()) > 1:
            return text.strip()
    except Exception:
        pass
    return None

def translate(text, target_lang):
    try:
        from deep_translator import GoogleTranslator
        return GoogleTranslator(source="auto", target=target_lang).translate(text)
    except Exception as e:
        return f"Translation error: {e}"

def make_tray_icon(is_enabled):
    color = (34, 197, 94, 255) if is_enabled else (148, 163, 184, 255)
    img = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    draw.ellipse([8, 8, 56, 56], fill=color)
    return img

def show_popup(original, translated):
    global popup_window, target_lang_name, font_size

    if popup_window and tk.Toplevel.winfo_exists(popup_window):
        popup_window.destroy()

    popup_window = tk.Toplevel(root)
    popup_window.title("Clipator")
    popup_window.attributes("-topmost", True)
    popup_window.resizable(True, True)
    popup_window.geometry("440x300")
    try:
        popup_window.iconbitmap(ICON_FILE)
    except Exception:
        pass

    frame = tk.Frame(popup_window, padx=14, pady=12)
    frame.pack(fill="both", expand=True)

    opts_frame = tk.Frame(frame)
    opts_frame.pack(fill="x", pady=(0, 8))

    tk.Label(opts_frame, text="Translate to:", font=("Segoe UI", 9), fg="#888").pack(side="left")
    lang_var = tk.StringVar(value=target_lang_name)
    lang_dropdown = ttk.Combobox(opts_frame, textvariable=lang_var, values=list(LANGUAGES.keys()),
                                  state="readonly", width=18, font=("Segoe UI", 9))
    lang_dropdown.pack(side="left", padx=(4, 16))

    tk.Label(opts_frame, text="Font size:", font=("Segoe UI", 9), fg="#888").pack(side="left")
    size_var = tk.StringVar(value=str(font_size))
    size_dropdown = ttk.Combobox(opts_frame, textvariable=size_var,
                                  values=[str(s) for s in FONT_SIZES],
                                  state="readonly", width=4, font=("Segoe UI", 9))
    size_dropdown.pack(side="left", padx=4)

    tk.Label(frame, text="Original", font=("Segoe UI", 9), fg="#888").pack(anchor="w")
    orig_box = tk.Text(frame, height=3, font=("Segoe UI", font_size), wrap="word",
                       relief="flat", bg="#f5f5f5", fg="#222")
    orig_box.insert("1.0", original)
    orig_box.pack(fill="x", pady=(2, 8))

    tk.Label(frame, text="Translation", font=("Segoe UI", 9), fg="#888").pack(anchor="w")
    trans_box = tk.Text(frame, height=3, font=("Segoe UI", font_size), wrap="word",
                        relief="flat", bg="#eef4ff", fg="#1a1a2e")
    trans_box.insert("1.0", translated)
    trans_box.config(state="disabled")
    trans_box.pack(fill="x", pady=(2, 10))

    typing_timer = [None]

    def do_translate_from_box():
        text = orig_box.get("1.0", "end-1c").strip()
        if not text:
            return
        lang_code = LANGUAGES.get(target_lang_name, "en")
        new_translation = translate(text, lang_code)
        trans_box.config(state="normal")
        trans_box.delete("1.0", "end")
        trans_box.insert("1.0", new_translation)
        trans_box.config(state="disabled")

    def on_orig_keypress(event=None):
        if typing_timer[0]:
            popup_window.after_cancel(typing_timer[0])
        typing_timer[0] = popup_window.after(800, do_translate_from_box)

    orig_box.bind("<Key>", on_orig_keypress)

    def retranslate(event=None):
        global target_lang_name
        target_lang_name = lang_var.get()
        save_settings()
        do_translate_from_box()

    def update_font_size(event=None):
        global font_size
        font_size = int(size_var.get())
        save_settings()
        orig_box.config(font=("Segoe UI", font_size))
        trans_box.config(font=("Segoe UI", font_size))

    lang_dropdown.bind("<<ComboboxSelected>>", retranslate)
    size_dropdown.bind("<<ComboboxSelected>>", update_font_size)

    btn_frame = tk.Frame(frame)
    btn_frame.pack(fill="x")

    def copy_translation():
        text = trans_box.get("1.0", "end-1c")
        root.clipboard_clear()
        root.clipboard_append(text)

    tk.Button(btn_frame, text="Copy translation", command=copy_translation,
              font=("Segoe UI", 9), relief="flat", bg="#dce8ff", fg="#1a3a6e", padx=8).pack(side="left")
    tk.Button(btn_frame, text="Close", command=popup_window.destroy,
              font=("Segoe UI", 9), relief="flat", bg="#eee", fg="#444", padx=8).pack(side="right")

def clipboard_watcher():
    global last_clipboard
    last_clipboard = get_clipboard_text() or ""
    while True:
        if enabled:
            current = get_clipboard_text()
            if current and current != last_clipboard:
                last_clipboard = current
                lang_code = LANGUAGES.get(target_lang_name, "en")
                translated = translate(current, lang_code)
                root.after(0, show_popup, current, translated)
        time.sleep(0.4)

def toggle(icon, item):
    global enabled
    enabled = not enabled
    icon.icon = make_tray_icon(enabled)
    icon.title = "Clipator: ON" if enabled else "Clipator: OFF"

def quit_app(icon, item):
    icon.stop()
    root.after(0, root.quit)

def run_tray():
    global tray_icon
    menu = pystray.Menu(
        pystray.MenuItem("Enable / Disable", toggle, default=True),
        pystray.MenuItem("Quit", quit_app)
    )
    tray_icon = pystray.Icon("clipator", make_tray_icon(True), "Clipator: ON", menu)
    tray_icon.run()

def notify_startup():
    time.sleep(1)
    root.after(0, lambda: messagebox.showinfo("Clipator", "Clipator is running in the background."))

root = tk.Tk()
root.withdraw()

threading.Thread(target=clipboard_watcher, daemon=True).start()
threading.Thread(target=run_tray, daemon=True).start()
threading.Thread(target=notify_startup, daemon=True).start()

root.mainloop()
