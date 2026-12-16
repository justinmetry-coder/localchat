import tkinter as tk
from tkinter import ttk, simpledialog, messagebox
import socket
import threading
import json
import os
import sys
import time
import uuid
import re
import webbrowser
import urllib.parse
from collections import OrderedDict

try:
    from PIL import Image
    Image.MAX_IMAGE_PIXELS = 40_000_000
except ImportError:
    pass

try:
    import pystray
    from PIL import Image, ImageDraw, ImageFont, ImageTk
    Image.MAX_IMAGE_PIXELS = 40_000_000
    import cv2
    HAS_TRAY = True
except ImportError:
    HAS_TRAY = False

AVAILABLE_EMOJIS = [
    "😊", "😂", "🙈", "👍", "👎", "👋", "🙏", "❤️",
    "😉", "😎", "🤔", "😅", "😱", "😴", "🤝", "💪",
    "✅", "❌", "⚠️", "🔨", "🔧", "⚙️", "📦", "☕",
    "🚀", "🔥", "⏱️", "🆗", "👀", "💯", "📍", "📞"
]

class VideoPlayer(tk.Label):
    def __init__(self, master, *args, **kwargs):
        super().__init__(master, *args, **kwargs)
        self.cap = None
        self.playing = False
        self._job = None
        self.on_end = None

    def play_video(self, video_path, loop=False, on_end=None):
        self.stop()
        self.cap = cv2.VideoCapture(video_path)
        self.playing = True
        self.loop = loop
        self.on_end = on_end
        self.fps = self.cap.get(cv2.CAP_PROP_FPS) or 30
        if self.fps <= 0: self.fps = 30
        self.delay = int(1000 / self.fps)
        self._update_frame()

    def stop(self):
        self.playing = False
        if self._job:
            self.after_cancel(self._job)
            self._job = None
        if self.cap:
            self.cap.release()
            self.cap = None
        self.config(image='')

    def destroy(self):
        self.stop()
        super().destroy()

    def _update_frame(self):
        if not self.playing:
            return
        ret, frame = self.cap.read()
        if not ret:
            if self.loop:
                self.cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                ret, frame = self.cap.read()
            else:
                self.playing = False
                if self.on_end:
                    self.on_end()
                return

        if ret:
            frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            h, w = frame.shape[:2]
            # passendes Format für das Eingabefeld (ca 300x120)
            max_w, max_h = 300, 150
            scale = min(max_w/w, max_h/h)
            new_w, new_h = int(w*scale), int(h*scale)
            frame = cv2.resize(frame, (new_w, new_h))
            
            img = Image.fromarray(frame)
            imgtk = ImageTk.PhotoImage(image=img)
            self.imgtk = imgtk
            self.config(image=imgtk)
        
        self._job = self.after(self.delay, self._update_frame)

# Permanenter Config-Pfad im AppData Verzeichnis
APPDATA_DIR = os.path.join(os.environ.get("APPDATA", ""), "LokalerMessenger")
if not os.path.exists(APPDATA_DIR):
    try:
        os.makedirs(APPDATA_DIR)
    except:
        pass
CONFIG_FILE = os.path.join(APPDATA_DIR, "config.json")

PORT = 31415
MAX_TCP_MESSAGE_BYTES = 10 * 1024 * 1024
MAX_IMAGE_B64_BYTES = 8 * 1024 * 1024
MAX_SENDER_LEN = 64
MAX_TEXT_LEN = 5000
MAX_FOLDER_LEN = 1024

def resource_path(relative_path):
    """ Get absolute path to resource, works for dev and for PyInstaller """
    try:
        # PyInstaller creates a temp folder and stores path in _MEIPASS
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base_path, relative_path)

def is_unc_path(path):
    if not path or not isinstance(path, str):
        return False
    p = path.lstrip()
    return len(p) >= 2 and p[0] in ("\\", "/") and p[1] in ("\\", "/")

def resolve_shared_path(path):
    if not path:
        return None
    path = os.path.normpath(path)
    if os.path.exists(path):
        return path
        
    parts = path.split(os.sep)
    onedrive_idx = -1
    for i, p in enumerate(parts):
        if "onedrive" in p.lower():
            onedrive_idx = i
            break
            
    if onedrive_idx != -1:
        rel_subpath = os.sep.join(parts[onedrive_idx + 1:])
        userprofile = os.environ.get("USERPROFILE", "")
        candidates = []
        for env_var in ["OneDriveCommercial", "OneDrive", "OneDriveConsumer"]:
            val = os.environ.get(env_var)
            if val and os.path.exists(val):
                candidates.append(val)
                
        if userprofile and os.path.exists(userprofile):
            try:
                for d in os.listdir(userprofile):
                    if "onedrive" in d.lower():
                        full = os.path.join(userprofile, d)
                        if os.path.isdir(full) and full not in candidates:
                            candidates.append(full)
            except Exception:
                pass
                
        for c in candidates:
            test_path = os.path.join(c, rel_subpath)
            if os.path.exists(test_path):
                return test_path
                
        target_name = parts[onedrive_idx].lower()
        for c in candidates:
            if os.path.basename(c).lower() == target_name:
                test_path = os.path.join(c, rel_subpath)
                if os.path.exists(test_path):
                    return test_path
                    
        if candidates:
            test_path = os.path.join(candidates[0], rel_subpath)
            if os.path.exists(test_path):
                return test_path
            return test_path
            
    return path

class MessengerApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Lokaler Messenger")
        
        # Dynamische Skalierung für 4K Monitore
        self.scale_factor = self.root.winfo_fpixels('1i') / 96.0
        width = int(450 * self.scale_factor)
        height = int(380 * self.scale_factor)
        self.root.geometry(f"{width}x{height}")
        self.root.configure(bg="#f0f0f0")
        
        try:
            self.root.iconbitmap(resource_path("app.ico"))
        except:
            pass
        
        self.config = self.load_config()
        self.name = self.config.get("name", "")
        
        if not self.name:
            self.root.withdraw()
            self.name = simpledialog.askstring("Ersteinrichtung", "Bitte Namen für diesen PC eingeben (z.B. CNC, Werkstatt):", parent=self.root)
            if not self.name:
                sys.exit()
            self.config["name"] = self.name
            self.save_config()
            self.root.deiconify()
            
        self.peers = {}
        self.active_notifications = []
        self.seen_messages = OrderedDict()
        
        self.setup_ui()

        # Setup Networking (vor Tray/Threads binden, damit Port-Konflikte sauber abgefangen werden)
        self.sock = None
        self.tcp_sock = None
        try:
            self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
            if os.name == 'nt':
                self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            self.sock.bind(("", PORT))

            self.tcp_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.tcp_sock.bind(("", PORT))
            self.tcp_sock.listen(5)
        except OSError:
            for s in (self.sock, self.tcp_sock):
                if s is not None:
                    try:
                        s.close()
                    except Exception:
                        pass
            self.root.withdraw()
            if "--autostart" not in sys.argv:
                messagebox.showwarning(
                    "Lokaler Messenger läuft bereits",
                    "Port 31415 ist bereits belegt – vermutlich läuft noch eine ältere oder bereits geöffnete Instanz im Hintergrund (Symbol unten rechts in der Taskleiste).\n\nBitte beenden Sie die alte Instanz über das Tray-Symbol (Rechtsklick → Beenden) und starten Sie den Lokalen Messenger erneut.",
                    parent=self.root,
                )
            self.root.destroy()
            sys.exit(0)

        if HAS_TRAY:
            self.setup_tray()

        self.listen_thread = threading.Thread(target=self.listen_network, daemon=True)
        self.listen_thread.start()

        self.tcp_thread = threading.Thread(target=self.listen_tcp, daemon=True)
        self.tcp_thread.start()

        self.announce_thread = threading.Thread(target=self.announce_presence, daemon=True)
        self.announce_thread.start()

        self.cleanup_thread = threading.Thread(target=self.cleanup_peers, daemon=True)
        self.cleanup_thread.start()
        
        # Autostart - versteckt starten
        if "--autostart" in sys.argv:
            self.root.withdraw()
            
    def create_tray_image(self):
        try:
            return Image.open(resource_path("app.ico"))
        except:
            image = Image.new('RGBA', (64, 64), color=(0, 0, 0, 0))
            d = ImageDraw.Draw(image)
            d.rounded_rectangle((8, 16, 56, 48), radius=8, fill=(0, 120, 215))
            d.polygon([(16, 48), (24, 48), (16, 56)], fill=(0, 120, 215))
            return image
        
    def setup_tray(self):
        # Überschreibe das "X" (Schließen) Event
        self.root.protocol('WM_DELETE_WINDOW', self.hide_window)
        
        image = self.create_tray_image()
        menu = pystray.Menu(
            pystray.MenuItem('Öffnen / Schreiben', self.show_window, default=True),
            pystray.MenuItem('Beenden', self.quit_app)
        )
        self.icon = pystray.Icon("LokalerMessenger", image, "Lokaler Messenger", menu)
        
        # Tray Icon in einem Hintergrund-Thread starten
        threading.Thread(target=self.icon.run, daemon=True).start()

    def hide_window(self):
        # Fenster verstecken statt schließen
        self.root.withdraw()
        
        # Falls es noch keine Benachrichtigung gab, zeige einen Hinweis (nur 1x)
        if not self.config.get("tray_hint_shown", False):
            if hasattr(self, 'icon') and getattr(self.icon, 'HAS_DEFAULT_ACTION', False) == False:
                try:
                    self.icon.notify("Das Programm läuft im Hintergrund weiter. Klicken Sie hier, um es wieder zu öffnen.", "Lokaler Messenger")
                except:
                    pass
            self.config["tray_hint_shown"] = True
            self.save_config()

    def show_window(self, icon=None, item=None):
        # Muss im Haupt-Thread aufgerufen werden
        self.root.after(0, self.root.deiconify)
        
    def quit_app(self, icon, item):
        self.icon.stop()
        self.root.destroy()
        sys.exit()

    def load_config(self):
        if os.path.exists(CONFIG_FILE):
            try:
                with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                pass
        return {}

    def save_config(self):
        try:
            with open(CONFIG_FILE, "w", encoding="utf-8") as f:
                json.dump(self.config, f)
        except Exception as e:
            print(f"Fehler beim Speichern der Config: {e}")

    def setup_ui(self):
        header = tk.Frame(self.root, bg="#005b9f", height=50)
        header.pack(fill="x")
        header.pack_propagate(False)
        
        self.lbl_name = tk.Label(header, text=f"Angemeldet als: {self.name}", bg="#005b9f", fg="white", font=("Segoe UI", 12, "bold"))
        self.lbl_name.pack(side="left", pady=12, padx=15)
        
        self.menu_btn = tk.Label(header, text="⋮", bg="#005b9f", fg="white", font=("Segoe UI", 16, "bold"), cursor="hand2")
        self.menu_btn.pack(side="right", pady=5, padx=15)
        
        self.history_btn = tk.Label(header, text="🕒", bg="#005b9f", fg="white", font=("Segoe UI", 16), cursor="hand2")
        self.history_btn.pack(side="right", pady=5, padx=(0, 5))
        self.history_btn.bind("<Button-1>", lambda e: self.show_history())
        
        self.settings_menu = tk.Menu(self.root, tearoff=0, font=("Segoe UI", 9))
        self.settings_menu.add_command(label="Name ändern", command=self.change_name)
        
        self.sound_menu = tk.Menu(self.settings_menu, tearoff=0, font=("Segoe UI", 9))
        self.sound_menu.add_command(label="Windows Info", command=lambda: self.set_standard_sound(r"C:\Windows\Media\Windows Notify.wav"))
        self.sound_menu.add_command(label="Windows Warnung", command=lambda: self.set_standard_sound(r"C:\Windows\Media\Windows Notify Messaging.wav"))
        self.sound_menu.add_command(label="Windows Fehler", command=lambda: self.set_standard_sound(r"C:\Windows\Media\Windows Error.wav"))
        self.sound_menu.add_separator()
        self.sound_menu.add_command(label="Eigener Ton auswählen...", command=self.select_sound)
        
        self.settings_menu.add_cascade(label="Benachrichtigungston", menu=self.sound_menu)
        self.settings_menu.add_command(label="Gruppen verwalten...", command=self.manage_groups)
        self.settings_menu.add_command(label="Benachrichtigung testen", command=self.test_notification)
        
        self.mute_var = tk.BooleanVar(value=self.config.get("muted", False))
        self.settings_menu.add_checkbutton(label="Stummschalten", variable=self.mute_var, command=self.toggle_mute)
        
        self.flash_var = tk.BooleanVar(value=self.config.get("flash_screen", False))
        self.settings_menu.add_checkbutton(label="Bildschirm flackern", variable=self.flash_var, command=self.toggle_flash)
        
        def show_menu(event):
            self.settings_menu.tk_popup(event.x_root, event.y_root)
            
        self.menu_btn.bind("<Button-1>", show_menu)
        
        container = tk.Frame(self.root, bg="#f0f0f0", padx=20, pady=20)
        container.pack(fill="both", expand=True)
        
        tk.Label(container, text="Empfänger:", bg="#f0f0f0", font=("Segoe UI", 10)).pack(anchor="w")
        
        self.recipient_var = tk.StringVar(value="An Alle")
        self.recipient_dropdown = ttk.Combobox(container, textvariable=self.recipient_var, state="readonly", font=("Segoe UI", 10))
        self.recipient_dropdown['values'] = ["An Alle"]
        self.recipient_dropdown.pack(fill="x", pady=(0, 15))
        
        msg_header = tk.Frame(container, bg="#f0f0f0")
        msg_header.pack(fill="x", pady=(0, 4))
        
        tk.Label(msg_header, text="Nachricht:", bg="#f0f0f0", font=("Segoe UI", 10)).pack(side="left")
        
        try:
            self.emoji_btn_icon = self.get_emoji_image("😊", size=16)
            self.btn_emoji = tk.Button(msg_header, text=" Emojis", image=self.emoji_btn_icon, compound="left", bg="#e4e4e4", fg="#333333", activebackground="#d0d0d0", font=("Segoe UI", 9), relief="flat", padx=6, pady=1, cursor="hand2", command=self.toggle_emoji_picker)
        except Exception:
            self.btn_emoji = tk.Button(msg_header, text="😊 Emojis", bg="#e4e4e4", fg="#333333", activebackground="#d0d0d0", font=("Segoe UI Emoji", 9), relief="flat", padx=6, pady=1, cursor="hand2", command=self.toggle_emoji_picker)
        self.btn_emoji.pack(side="right")
        
        try:
            self.folder_btn_icon = self.get_emoji_image("📁", size=16)
            self.btn_folder = tk.Button(msg_header, text=" Dateipfad senden", image=self.folder_btn_icon, compound="left", bg="#e4e4e4", fg="#333333", activebackground="#d0d0d0", font=("Segoe UI", 9), relief="flat", padx=6, pady=1, cursor="hand2", command=self.select_folder)
        except Exception:
            self.btn_folder = tk.Button(msg_header, text="📁 Dateipfad senden", bg="#e4e4e4", fg="#333333", activebackground="#d0d0d0", font=("Segoe UI Emoji", 9), relief="flat", padx=6, pady=1, cursor="hand2", command=self.select_folder)
        self.btn_folder.pack(side="right", padx=(0, 6))
        
        self.msg_text = tk.Text(container, height=6, font=("Segoe UI Emoji", 10))
        self.msg_text.pack(fill="both", expand=True, pady=(0, 10))
        self.msg_text.bind("<Control-v>", self.handle_paste)
        self.msg_text.bind("<KeyRelease>", self.format_emojis_in_input)
        self.emoji_id_map = {}
        
        self.attachment_bar = tk.Frame(container, bg="#eef4fc", padx=8, pady=3, highlightthickness=1, highlightbackground="#c2d7ef")
        lbl_att = tk.Label(self.attachment_bar, text="📷 Bild angehängt (Klick für Vorschau)", bg="#eef4fc", fg="#1a73e8", font=("Segoe UI", 9, "bold"), cursor="hand2")
        lbl_att.pack(side="left")
        def preview_attached(e=None):
            if getattr(self, 'attached_image', None):
                import base64
                try:
                    self.open_image_fullscreen(base64.b64decode(self.attached_image))
                except Exception:
                    pass
        lbl_att.bind("<Button-1>", preview_attached)
        btn_del_att = tk.Button(self.attachment_bar, text="✕ Entfernen", bg="#eef4fc", fg="#d93025", activebackground="#fce8e6", activeforeground="#d93025", relief="flat", font=("Segoe UI", 8, "bold"), cursor="hand2", command=self.remove_attached_image)
        btn_del_att.pack(side="right")
        
        self.folder_bar = tk.Frame(container, bg="#eef4fc", padx=8, pady=3, highlightthickness=1, highlightbackground="#c2d7ef")
        self.lbl_folder_att = tk.Label(self.folder_bar, text="📁 Ordner angehängt", bg="#eef4fc", fg="#1a73e8", font=("Segoe UI", 9, "bold"), anchor="w")
        self.lbl_folder_att.pack(side="left", fill="x", expand=True)
        btn_del_folder = tk.Button(self.folder_bar, text="✕ Entfernen", bg="#eef4fc", fg="#d93025", activebackground="#fce8e6", activeforeground="#d93025", relief="flat", font=("Segoe UI", 8, "bold"), cursor="hand2", command=self.remove_attached_folder)
        btn_del_folder.pack(side="right")
        self.attached_folder = None
        
        self.btn_send = tk.Button(container, text="Nachricht senden", bg="#0078D7", fg="white", font=("Segoe UI", 10, "bold"), relief="flat", command=self.send_message, cursor="hand2")
        self.btn_send.pack(fill="x", ipady=5)
        
        self.video_player = VideoPlayer(container, bg="#f0f0f0")
        
        self.copyright_lbl = tk.Label(container, text="© 2026 Justin Metry", bg="#f0f0f0", fg="#aaaaaa", font=("Segoe UI", 8))
        self.copyright_lbl.pack(side="bottom", pady=(10, 0))
        
    def select_folder(self):
        from tkinter import filedialog
        folder = filedialog.askdirectory(title="Ordner auswählen")
        if folder:
            self.attached_folder = os.path.normpath(folder)
            folder_name = os.path.basename(self.attached_folder) or self.attached_folder
            self.lbl_folder_att.config(text=f"📁 {folder_name}")
            self.folder_bar.pack(fill="x", pady=(0, 6), before=self.btn_send)

    def remove_attached_folder(self):
        self.attached_folder = None
        if hasattr(self, 'folder_bar'):
            self.folder_bar.pack_forget()

    def remove_attached_image(self):
        self.attached_image = None
        self.attached_image_preview = None
        self.emoji_id_map = {}
        if hasattr(self, 'attachment_bar'):
            self.attachment_bar.pack_forget()
        text_content = self.msg_text.get("1.0", tk.END).strip()
        self.msg_text.delete("1.0", tk.END)
        if text_content and text_content != "[Bild angehängt]":
            self.msg_text.insert("1.0", text_content)

    def get_emoji_image(self, emoji_char, size=18):
        cache_key = (emoji_char, size)
        if not hasattr(self, "_emoji_img_cache"):
            self._emoji_img_cache = {}
        if cache_key in self._emoji_img_cache:
            return self._emoji_img_cache[cache_key]
            
        try:
            font_path = "C:\\Windows\\Fonts\\seguiemj.ttf"
            if os.path.exists(font_path):
                font = ImageFont.truetype(font_path, size)
                img = Image.new("RGBA", (size + 4, size + 4), (255, 255, 255, 0))
                draw = ImageDraw.Draw(img)
                draw.text((1, 1), emoji_char, font=font, embedded_color=True)
                photo = ImageTk.PhotoImage(img)
                self._emoji_img_cache[cache_key] = photo
                return photo
        except Exception:
            pass
        return None

    def format_emojis_in_input(self, event=None):
        try:
            for em in AVAILABLE_EMOJIS:
                while True:
                    pos = self.msg_text.search(em, "1.0", tk.END)
                    if not pos:
                        break
                    end_pos = f"{pos} + {len(em)} chars"
                    self.msg_text.delete(pos, end_pos)
                    img = self.get_emoji_image(em, size=18)
                    if img:
                        img_id = self.msg_text.image_create(pos, image=img)
                        if not hasattr(self, "emoji_id_map"):
                            self.emoji_id_map = {}
                        self.emoji_id_map[img_id] = em
        except Exception:
            pass

    def get_clean_message_text(self):
        parts = []
        for item in self.msg_text.dump("1.0", "end-1c"):
            if item[0] == "text":
                parts.append(item[1])
            elif item[0] == "image":
                img_id = item[1]
                if hasattr(self, "emoji_id_map") and img_id in self.emoji_id_map:
                    parts.append(self.emoji_id_map[img_id])
        return "".join(parts).strip()

    def render_rich_text_with_emojis(self, txt_widget, text, size=18):
        if not hasattr(self, "_emoji_regex"):
            sorted_e = sorted(AVAILABLE_EMOJIS, key=len, reverse=True)
            self._emoji_regex = re.compile("(" + "|".join(re.escape(e) for e in sorted_e) + ")")
            
        parts = self._emoji_regex.split(text)
        if not hasattr(self, "_notif_emoji_refs"):
            self._notif_emoji_refs = []
            
        for p in parts:
            if not p:
                continue
            if p in AVAILABLE_EMOJIS:
                img = self.get_emoji_image(p, size=size)
                if img:
                    txt_widget.image_create(tk.END, image=img)
                    self._notif_emoji_refs.append(img)
                    continue
            txt_widget.insert(tk.END, p)

    def toggle_emoji_picker(self):
        if hasattr(self, 'emoji_popup') and self.emoji_popup:
            try:
                self.emoji_popup.destroy()
            except:
                pass
            self.emoji_popup = None
            return

        self.emoji_popup = tk.Toplevel(self.root)
        self.emoji_popup.overrideredirect(True)
        self.emoji_popup.attributes('-topmost', True)
        
        self.root.update_idletasks()
        try:
            bx = self.btn_emoji.winfo_rootx()
            by = self.btn_emoji.winfo_rooty()
            bw = self.btn_emoji.winfo_width()
            bh = self.btn_emoji.winfo_height()
        except:
            bx, by, bw, bh = 200, 200, 30, 20
        
        popup_w = 260
        popup_h = 160
        pos_x = max(10, bx + bw - popup_w)
        pos_y = by + bh + 4
        
        self.emoji_popup.geometry(f"{popup_w}x{popup_h}+{pos_x}+{pos_y}")
        
        outer_frame = tk.Frame(self.emoji_popup, bg="#b0b0b0", bd=1, relief="solid")
        outer_frame.pack(fill="both", expand=True)
        
        inner_frame = tk.Frame(outer_frame, bg="#ffffff", padx=6, pady=6)
        inner_frame.pack(fill="both", expand=True)
        
        if not hasattr(self, 'emoji_images'):
            self.emoji_images = {}
            try:
                for e in AVAILABLE_EMOJIS:
                    img = self.get_emoji_image(e, size=20)
                    if img:
                        self.emoji_images[e] = img
            except Exception:
                pass

        def insert_emoji(em):
            img = self.get_emoji_image(em, size=18)
            if img:
                img_id = self.msg_text.image_create(tk.INSERT, image=img)
                if not hasattr(self, 'emoji_id_map'):
                    self.emoji_id_map = {}
                self.emoji_id_map[img_id] = em
            else:
                self.msg_text.insert(tk.INSERT, em)
            self.msg_text.focus_set()
            if hasattr(self, 'emoji_popup') and self.emoji_popup:
                try:
                    self.emoji_popup.destroy()
                except:
                    pass
                self.emoji_popup = None
                
        cols = 8
        for idx, em in enumerate(AVAILABLE_EMOJIS):
            r = idx // cols
            c = idx % cols
            if hasattr(self, 'emoji_images') and em in self.emoji_images:
                btn = tk.Button(
                    inner_frame, image=self.emoji_images[em],
                    bg="#ffffff", activebackground="#e8f0fe", relief="flat",
                    bd=0, padx=2, pady=2, cursor="hand2",
                    command=lambda e=em: insert_emoji(e)
                )
            else:
                btn = tk.Button(
                    inner_frame, text=em, font=("Segoe UI Emoji", 11),
                    bg="#ffffff", activebackground="#e8f0fe", relief="flat",
                    bd=0, padx=2, pady=2, cursor="hand2",
                    command=lambda e=em: insert_emoji(e)
                )
            btn.bind("<Enter>", lambda ev, b=btn: b.config(bg="#eef3fc"))
            btn.bind("<Leave>", lambda ev, b=btn: b.config(bg="#ffffff"))
            btn.grid(row=r, column=c, padx=1, pady=1, sticky="nsew")
            
        def close_on_click_outside(event):
            if hasattr(self, 'emoji_popup') and self.emoji_popup:
                try:
                    px = self.emoji_popup.winfo_rootx()
                    py = self.emoji_popup.winfo_rooty()
                    pw = self.emoji_popup.winfo_width()
                    ph = self.emoji_popup.winfo_height()
                    if not (px <= event.x_root <= px + pw and py <= event.y_root <= py + ph):
                        self.emoji_popup.destroy()
                        self.emoji_popup = None
                except:
                    pass
                    
        self.root.bind("<Button-1>", close_on_click_outside, add="+")
        self.emoji_popup.bind("<Escape>", lambda e: self.toggle_emoji_picker())

    def change_name(self):
        from tkinter import simpledialog
        new_name = simpledialog.askstring("Name ändern", "Bitte neuen Namen eingeben:", initialvalue=self.name)
        if new_name and new_name.strip():
            self.name = new_name.strip()
            self.config["name"] = self.name
            self.save_config()
            self.lbl_name.config(text=f"Angemeldet als: {self.name}")

    def manage_groups(self):
        group_win = tk.Toplevel(self.root)
        group_win.title("Gruppen verwalten")
        group_win.geometry(f"{int(400 * self.scale_factor)}x{int(300 * self.scale_factor)}")
        group_win.configure(bg="#f0f0f0")
        group_win.transient(self.root)
        group_win.grab_set()

        tk.Label(group_win, text="Neue Gruppe erstellen:", bg="#f0f0f0", font=("Segoe UI", 10)).pack(pady=(10, 0), anchor="w", padx=10)
        
        entry_frame = tk.Frame(group_win, bg="#f0f0f0")
        entry_frame.pack(fill="x", padx=10, pady=5)
        
        group_name_var = tk.StringVar()
        entry_name = tk.Entry(entry_frame, textvariable=group_name_var, font=("Segoe UI", 10))
        entry_name.pack(side="left", fill="x", expand=True)

        list_frame = tk.Frame(group_win, bg="#f0f0f0")
        list_frame.pack(fill="both", expand=True, padx=10, pady=10)

        scrollbar = tk.Scrollbar(list_frame)
        scrollbar.pack(side="right", fill="y")
        
        peers_listbox = tk.Listbox(list_frame, selectmode="multiple", yscrollcommand=scrollbar.set, font=("Segoe UI", 10))
        peers_listbox.pack(side="left", fill="both", expand=True)
        scrollbar.config(command=peers_listbox.yview)

        for peer in sorted(self.peers.keys()):
            peers_listbox.insert(tk.END, peer)

        def add_group():
            g_name = group_name_var.get().strip()
            if not g_name:
                return
            selected_indices = peers_listbox.curselection()
            if not selected_indices:
                from tkinter import messagebox
                messagebox.showwarning("Fehler", "Bitte mindestens einen Teilnehmer auswählen.", parent=group_win)
                return
            
            selected_peers = [peers_listbox.get(i) for i in selected_indices]
            
            if "groups" not in self.config:
                self.config["groups"] = {}
                
            self.config["groups"][g_name] = selected_peers
            self.save_config()
            self.update_peers_dropdown()
            from tkinter import messagebox
            messagebox.showinfo("Erfolg", f"Gruppe '{g_name}' gespeichert!", parent=group_win)
            group_win.destroy()

        btn_save = tk.Button(entry_frame, text="Speichern", command=add_group, bg="#0078D7", fg="white", font=("Segoe UI", 9, "bold"), relief="flat")
        btn_save.pack(side="left", padx=(10, 0))

    def show_history(self):
        hist_win = tk.Toplevel(self.root)
        hist_win.title("Nachrichtenverlauf")
        hist_win.geometry(f"{int(500 * self.scale_factor)}x{int(600 * self.scale_factor)}")
        hist_win.configure(bg="#f0f0f0")
        
        list_frame = tk.Frame(hist_win, bg="#f0f0f0")
        list_frame.pack(fill="both", expand=True, padx=10, pady=10)
        
        scrollbar = tk.Scrollbar(list_frame)
        scrollbar.pack(side="right", fill="y")
        
        txt = tk.Text(list_frame, yscrollcommand=scrollbar.set, font=("Segoe UI", 10), wrap="word", bg="white")
        txt.pack(side="left", fill="both", expand=True)
        scrollbar.config(command=txt.yview)
        
        history = self.config.get("history", [])
        if not history:
            txt.insert(tk.END, "Keine Nachrichten im Verlauf.")
        else:
            for item in reversed(history):
                txt.insert(tk.END, f"[{item.get('time', '')}] Von {item.get('sender', '')}:\n", "header")
                txt.insert(tk.END, f"{item.get('message', '')}\n\n", "body")
                
        txt.tag_config("header", font=("Segoe UI", 10, "bold"), foreground="#0078D7")
        txt.tag_config("body", font=("Segoe UI", 10))
        txt.config(state="disabled")

    def handle_paste(self, event):
        try:
            from PIL import ImageGrab, Image
            import io, base64
            clipboard = ImageGrab.grabclipboard()
            
            img = None
            if clipboard and hasattr(clipboard, "save"):
                img = clipboard
            elif isinstance(clipboard, list) and len(clipboard) > 0:
                try:
                    img = Image.open(clipboard[0])
                except Exception:
                    pass
                    
            if img:
                if img.mode != 'RGB':
                    img = img.convert('RGB')
                
                # Maximalgröße festlegen, um sicher unter dem UDP-Limit von ~64KB zu bleiben
                max_dim = 600
                if img.width > max_dim or img.height > max_dim:
                    ratio = min(max_dim / img.width, max_dim / img.height)
                    # Use ANTIALIAS/LANCZOS depending on Pillow version
                    resample_filter = getattr(Image, 'Resampling', Image).LANCZOS
                    img = img.resize((int(img.width * ratio), int(img.height * ratio)), resample_filter)
                
                buffer = io.BytesIO()
                quality = 85
                img.save(buffer, format="JPEG", quality=quality)
                
                # UDP Limit: 65507 Bytes. JSON + Base64 Overhead -> Wir zielen auf max 45KB Binärdaten
                while len(buffer.getvalue()) > 45000 and quality > 20:
                    quality -= 15
                    buffer = io.BytesIO()
                    img.save(buffer, format="JPEG", quality=quality)
                
                # Falls immer noch zu groß, Bild weiter herunterskalieren
                while len(buffer.getvalue()) > 45000:
                    resample_filter = getattr(Image, 'Resampling', Image).LANCZOS
                    img = img.resize((int(img.width * 0.8), int(img.height * 0.8)), resample_filter)
                    buffer = io.BytesIO()
                    img.save(buffer, format="JPEG", quality=quality)
                    
                self.attached_image = base64.b64encode(buffer.getvalue()).decode("utf-8")
                
                # Inline-Vorschau des Bildes direkt im Textfeld anzeigen
                try:
                    thumb_w, thumb_h = 120, 80
                    ratio = min(thumb_w / max(1, img.width), thumb_h / max(1, img.height))
                    preview_img = img.resize((max(1, int(img.width * ratio)), max(1, int(img.height * ratio))), getattr(Image, 'Resampling', Image).LANCZOS)
                    self.attached_image_preview = ImageTk.PhotoImage(preview_img)
                    self.msg_text.insert(tk.END, "\n")
                    self.msg_text.image_create(tk.END, image=self.attached_image_preview)
                    self.msg_text.insert(tk.END, "\n")
                except Exception:
                    self.msg_text.insert(tk.END, "\n[Bild angehängt]")
                    
                if hasattr(self, 'attachment_bar'):
                    self.attachment_bar.pack(fill="x", pady=(0, 10), before=self.btn_send)
                return "break"
        except Exception as e:
            print(f"Paste Error: {e}")

    def set_standard_sound(self, sound_name):
        self.config["sound_path"] = sound_name
        self.save_config()
        self.play_notification_sound()

    def select_sound(self):
        from tkinter import filedialog
        file_path = filedialog.askopenfilename(
            title="Benachrichtigungston auswählen",
            filetypes=[("Audio-Dateien", "*.mp3 *.wav"), ("Alle Dateien", "*.*")]
        )
        if file_path:
            self.config["sound_path"] = file_path
            self.save_config()
            
    def test_notification(self):
        self.show_notification("Lokaler Messenger", "Dies ist eine Test-Benachrichtigung!\nWenn Sie das lesen können, klappt alles.")
            
    def toggle_mute(self):
        self.config["muted"] = self.mute_var.get()
        self.save_config()
        
    def toggle_flash(self):
        self.config["flash_screen"] = self.flash_var.get()
        self.save_config()

    def play_notification_sound(self):
        if self.config.get("muted", False):
            return
            
        sound_path = self.config.get("sound_path")
        if not sound_path:
            return
            
        standard_sounds = ["SystemAsterisk", "SystemExclamation", "SystemHand", "SystemQuestion"]
        if sound_path in standard_sounds:
            try:
                import winsound
                winsound.PlaySound(sound_path, winsound.SND_ALIAS | winsound.SND_ASYNC)
            except Exception as e:
                print(f"Standard sound error: {e}")
        elif os.path.exists(sound_path):
            try:
                import ctypes
                ctypes.windll.winmm.mciSendStringW('close myaudio', None, 0, None)
                ctypes.windll.winmm.mciSendStringW(f'open "{sound_path}" alias myaudio', None, 0, None)
                ctypes.windll.winmm.mciSendStringW('play myaudio', None, 0, None)
            except Exception as e:
                print(f"Soundfehler: {e}")

    def update_peers_dropdown(self):
        current = self.recipient_var.get()
        peers_list = sorted(list(self.peers.keys()))
        
        groups = self.config.get("groups", {})
        group_names = [f"[Gruppe] {g}" for g in sorted(groups.keys())]
        
        values = ["An Alle"] + group_names + peers_list
        self.recipient_dropdown['values'] = values
        if current not in values and current != "An Alle":
            self.recipient_var.set("An Alle")

    def cleanup_peers(self):
        while True:
            try:
                now = time.time()
                changed = False
                # Iterate over a copy since we might delete items
                for peer, info in list(self.peers.items()):
                    last_seen = info["time"] if isinstance(info, dict) else info
                    if now - last_seen > 120:
                        del self.peers[peer]
                        changed = True
                if changed:
                    self.root.after(0, self.update_peers_dropdown)
            except Exception as e:
                pass
            time.sleep(30)

    def handle_incoming_message(self, msg, addr_ip):
        if not isinstance(msg, dict):
            return
        if msg.get("sender") is not None:
            msg["sender"] = str(msg["sender"])[:MAX_SENDER_LEN]
        if msg.get("text") is not None:
            msg["text"] = str(msg["text"])[:MAX_TEXT_LEN]
        if msg.get("folder_path") is not None:
            msg["folder_path"] = str(msg["folder_path"])[:MAX_FOLDER_LEN]

        msg_type = msg.get("type")
        sender = msg.get("sender")
        
        if sender == self.name:
            return
            
        # Update peer's last seen time and IP address for ANY message type!
        if sender and addr_ip and addr_ip != "127.0.0.1":
            if sender not in self.peers:
                self.peers[sender] = {"time": time.time(), "ip": addr_ip}
                self.root.after(0, self.update_peers_dropdown)
            else:
                self.peers[sender]["time"] = time.time()
                self.peers[sender]["ip"] = addr_ip
                
        if msg_type == "announce":
            pass
                
        elif msg_type == "message":
            msg_id = msg.get("id")
            if msg_id:
                if msg_id in self.seen_messages:
                    return
                self.seen_messages[msg_id] = None
                if len(self.seen_messages) > 1000:
                    self.seen_messages.popitem(last=False)
                    
            target = msg.get("target")
            
            if msg_id:
                ack_payload = json.dumps({"type": "ack", "id": msg_id, "sender": self.name}).encode("utf-8")
                for bcast in self.get_broadcast_addresses():
                    try:
                        self.sock.sendto(ack_payload, (bcast, PORT))
                    except:
                        pass
                        
            if target == "An Alle" or target == self.name:
                self.root.after(0, self.show_notification, msg)
                
        elif msg_type == "ack":
            msg_id = msg.get("id")
            if msg_id and getattr(self, "waiting_for_ack", None) == msg_id:
                self.waiting_for_ack = None
                self.root.after(0, self.show_success_overlay)

    def listen_tcp(self):
        while True:
            try:
                conn, addr = self.tcp_sock.accept()
                threading.Thread(target=self.handle_tcp_client, args=(conn, addr), daemon=True).start()
            except Exception:
                time.sleep(1)

    def handle_tcp_client(self, conn, addr):
        try:
            conn.settimeout(10)
            chunks = []
            total_bytes = 0
            while True:
                chunk = conn.recv(8192)
                if not chunk:
                    break
                total_bytes += len(chunk)
                if total_bytes > MAX_TCP_MESSAGE_BYTES:
                    return
                chunks.append(chunk)
            msg = json.loads(b"".join(chunks).decode("utf-8"))
            self.handle_incoming_message(msg, addr[0])
            
            # Send immediate TCP ACK back directly!
            msg_id = msg.get("id")
            if msg_id:
                ack_payload = json.dumps({"type": "ack", "id": msg_id, "sender": self.name}).encode("utf-8")
                try:
                    conn.sendall(ack_payload)
                except:
                    pass
        except Exception:
            pass
        finally:
            conn.close()

    def listen_network(self):
        while True:
            try:
                data, addr = self.sock.recvfrom(65535)
                msg = json.loads(data.decode("utf-8"))
                self.handle_incoming_message(msg, addr[0])
            except Exception as e:
                with open(os.path.join(APPDATA_DIR, "debug.log"), "a") as f:
                    f.write(f"Listen error: {e}\n")
                time.sleep(1)

    def get_broadcast_addresses(self):
        addresses = ['255.255.255.255', '<broadcast>']
        try:
            host = socket.gethostname()
            ips = socket.gethostbyname_ex(host)[2]
            for ip in ips:
                if ip.startswith("127."):
                    continue
                parts = ip.split('.')
                if len(parts) == 4:
                    parts[3] = '255'
                    bcast = '.'.join(parts)
                    if bcast not in addresses:
                        addresses.append(bcast)
        except Exception:
            pass
        return addresses

    def announce_presence(self):
        bcasts = self.get_broadcast_addresses()
        while True:
            try:
                msg = {
                    "type": "announce",
                    "sender": self.name
                }
                data = json.dumps(msg).encode("utf-8")
                
                for bcast in bcasts:
                    try:
                        self.sock.sendto(data, (bcast, PORT))
                    except:
                        pass
                    
            except Exception as e:
                with open(os.path.join(APPDATA_DIR, "debug.log"), "a") as f:
                    f.write(f"Announce error: {e}\n")
            time.sleep(3)

    def send_message(self):
        target = self.recipient_var.get()
        text = self.get_clean_message_text()
        
        has_img = bool(hasattr(self, "attached_image") and self.attached_image)
        has_folder = bool(hasattr(self, "attached_folder") and self.attached_folder)
        if not target or (not text and not has_img and not has_folder):
            messagebox.showwarning("Fehler", "Bitte Empfänger und Nachricht oder Anhang angeben.")
            return

        if not text:
            if has_folder and not has_img:
                text = f"[Ordner: {os.path.basename(self.attached_folder) or self.attached_folder}]"
            elif has_img and not has_folder:
                text = "[Bild]"
            else:
                text = "[Anhang]"

        targets = []
        is_group_or_all = False
        
        if target == "An Alle":
            targets = ["An Alle"]
            is_group_or_all = True
        elif target.startswith("[Gruppe] "):
            group_name = target.replace("[Gruppe] ", "")
            groups = self.config.get("groups", {})
            if group_name in groups:
                targets = groups[group_name]
            else:
                targets = ["An Alle"]
            is_group_or_all = True
        else:
            targets = [target]
            
        try:
            bcasts = self.get_broadcast_addresses()
            msg_id = str(uuid.uuid4())
            
            # Hide emoji picker and attachment bars if open
            if hasattr(self, 'attachment_bar'):
                self.attachment_bar.pack_forget()
            if hasattr(self, 'folder_bar'):
                self.folder_bar.pack_forget()
            if hasattr(self, 'emoji_popup') and self.emoji_popup:
                try:
                    self.emoji_popup.destroy()
                except:
                    pass
                self.emoji_popup = None
                
            # Switch UI to video player immediately
            self.msg_text.pack_forget()
            self.btn_send.pack_forget()
            self.video_player.pack(fill="both", expand=True, pady=(0, 15), before=self.copyright_lbl)

            if is_group_or_all:
                self.waiting_for_ack = None
                anim_path = resource_path(os.path.join("Animationen", "Erfolgreich.mp4"))
                def on_end():
                    self.root.after(0, self.reset_and_hide)
                self.video_player.play_video(anim_path, loop=False, on_end=on_end)
            else:
                self.waiting_for_ack = msg_id
                anim_path = resource_path(os.path.join("Animationen", "Senden.mp4"))
                self.video_player.play_video(anim_path, loop=True)
                
                def timeout(m_id):
                    if getattr(self, "waiting_for_ack", None) == m_id:
                        self.waiting_for_ack = None
                        anim_path_fail = resource_path(os.path.join("Animationen", "fehlgeschlagen.mp4"))
                        def on_fail_end():
                            self.root.after(0, self.reset_and_hide)
                        self.video_player.play_video(anim_path_fail, loop=False, on_end=on_fail_end)
                        
                self.root.after(5000, lambda: timeout(msg_id))
                
            attached_img = getattr(self, "attached_image", None)
            self.attached_image = None
            attached_fld = getattr(self, "attached_folder", None)
            self.attached_folder = None
            
            def do_network_send():
                for t in targets:
                    payload = {
                        "type": "message",
                        "id": msg_id,
                        "sender": self.name,
                        "target": t,
                        "text": text
                    }
                    if attached_img:
                        payload["image_b64"] = attached_img
                    if attached_fld:
                        payload["folder_path"] = attached_fld
                        
                    data = json.dumps(payload).encode("utf-8")
                    
                    if attached_img:
                        ips_to_send = []
                        if t == "An Alle":
                            for p in self.peers.values():
                                if isinstance(p, dict) and p.get("ip") and p.get("ip") != "127.0.0.1":
                                    ips_to_send.append(p["ip"])
                        elif t in self.peers:
                            p = self.peers[t]
                            if isinstance(p, dict) and p.get("ip") and p.get("ip") != "127.0.0.1":
                                ips_to_send.append(p["ip"])
                                
                        sent_via_tcp = False
                        for ip in ips_to_send:
                            try:
                                s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                                s.settimeout(5.0)
                                s.connect((ip, PORT))
                                s.sendall(data)
                                s.shutdown(socket.SHUT_WR)
                                
                                # Read direct TCP ACK if sent back
                                try:
                                    ack_data = s.recv(1024)
                                    if ack_data:
                                        ack_msg = json.loads(ack_data.decode("utf-8"))
                                        if ack_msg.get("type") == "ack":
                                            self.handle_incoming_message(ack_msg, ip)
                                except Exception:
                                    pass
                                s.close()
                                sent_via_tcp = True
                            except Exception as e:
                                with open(os.path.join(APPDATA_DIR, "debug.log"), "a") as f:
                                    f.write(f"TCP Send error to {ip}: {e}\n")
                                    
                        # If TCP could not be used (no IP known or connect failed), fall back to UDP broadcast!
                        if not sent_via_tcp:
                            for bcast in bcasts:
                                try:
                                    self.sock.sendto(data, (bcast, PORT))
                                except Exception as e:
                                    with open(os.path.join(APPDATA_DIR, "debug.log"), "a") as f:
                                        f.write(f"UDP Fallback error to {bcast}: {e}\n")
                    else:
                        for bcast in bcasts:
                            try:
                                self.sock.sendto(data, (bcast, PORT))
                            except Exception as e:
                                with open(os.path.join(APPDATA_DIR, "debug.log"), "a") as f:
                                    f.write(f"Send error to {bcast}: {e}\n")
                                    
            threading.Thread(target=do_network_send, daemon=True).start()
                
        except Exception as e:
            messagebox.showerror("Fehler", f"Senden fehlgeschlagen: {e}")

    def trigger_screen_flash(self):
        if not self.config.get("flash_screen", False):
            return
            
        def do_flash(delay=0):
            def _show():
                flash = tk.Toplevel(self.root)
                flash.attributes('-alpha', 0.3)
                flash.attributes('-topmost', True)
                flash.overrideredirect(True)
                flash.configure(bg='#ff2b2b')
                # Huge geometry to cover multiple monitors
                flash.geometry("20000x10000+-5000+-2000")
                self.root.after(120, flash.destroy)
            self.root.after(delay, _show)

        # Flackert zwei mal kurz
        do_flash(0)
        do_flash(200)

    def show_success_overlay(self):
        anim_path = resource_path(os.path.join("Animationen", "Erfolgreich.mp4"))
        def on_end():
            self.root.after(0, self.reset_and_hide)
        self.video_player.play_video(anim_path, loop=False, on_end=on_end)

    def reset_and_hide(self):
        self.video_player.stop()
        self.video_player.pack_forget()
        self.msg_text.delete("1.0", tk.END)
        self.attached_image = None
        self.attached_image_preview = None
        self.attached_folder = None
        self.emoji_id_map = {}
        if hasattr(self, 'attachment_bar'):
            self.attachment_bar.pack_forget()
        if hasattr(self, 'folder_bar'):
            self.folder_bar.pack_forget()
        if hasattr(self, 'emoji_popup') and self.emoji_popup:
            try:
                self.emoji_popup.destroy()
            except:
                pass
            self.emoji_popup = None
        self.msg_text.pack(fill="both", expand=True, pady=(0, 10))
        self.btn_send.config(text="Nachricht senden", bg="#0078D7")
        self.btn_send.pack(fill="x", ipady=5)
        self.hide_window()

    def open_image_fullscreen(self, data):
        """
        Öffnet ein empfangenes Bild zuverlässig auf allen Windows-Versionen (Win 11, Win 10, Win 8, CNC-Maschinen):
        1. os.startfile (Standard-App in Windows 11)
        2. Windows-Fotoanzeige (rundll32 PhotoViewer.dll) - Standard auf Win 7/8 und auf JEDEM Windows vorhanden,
           besonders wenn auf CNC-Maschinen (Win 10 LTSC/Win 8) keine Standard-App für .jpg verknüpft ist.
        3. explorer.exe
        4. mspaint.exe
        5. Integrierter Bildbetrachter (Tkinter Toplevel) als garantierter Fallback.
        """
        import tempfile
        import subprocess

        # 1. Bild in temporäre Datei schreiben
        temp_file = None
        candidates = [
            tempfile.gettempdir(),
            APPDATA_DIR,
            os.environ.get("TEMP", ""),
            os.environ.get("TMP", ""),
            r"C:\Temp"
        ]
        for cdir in candidates:
            if cdir and os.path.exists(cdir):
                try:
                    fpath = os.path.join(cdir, f"bild_{uuid.uuid4().hex[:8]}.jpg")
                    with open(fpath, "wb") as f:
                        f.write(data)
                    temp_file = fpath
                    break
                except Exception:
                    continue

        if not temp_file:
            self.show_internal_image_viewer(data)
            return

        # 2. Versuch: os.startfile (funktioniert z.B. unter Win 11 mit Fotos-App)
        try:
            os.startfile(temp_file)
            return
        except Exception:
            pass

        # 3. Versuch: Windows-Fotoanzeige via rundll32
        # Auf CNC-Maschinen (Win 10 LTSC / Win 8 Embedded) fehlt die Store-App 'Fotos'
        # und .jpg ist oft keinem Programm zugeordnet. PhotoViewer.dll ist jedoch IMMER vorhanden!
        prog_dirs = [
            os.environ.get("ProgramFiles", r"C:\Program Files"),
            os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)"),
            r"C:\Program Files",
            r"C:\Program Files (x86)"
        ]
        for pdir in prog_dirs:
            if not pdir:
                continue
            pv_dll = os.path.join(pdir, "Windows Photo Viewer", "PhotoViewer.dll")
            if os.path.exists(pv_dll):
                try:
                    subprocess.Popen(["rundll32.exe", f"{pv_dll},ImageView_Fullscreen", temp_file])
                    return
                except Exception:
                    pass

        # 4. Versuch: explorer.exe
        try:
            subprocess.Popen(["explorer.exe", temp_file])
            return
        except Exception:
            pass

        # 5. Versuch: mspaint.exe
        try:
            subprocess.Popen(["mspaint.exe", temp_file])
            return
        except Exception:
            pass

        # 6. Fallback: Integrierte Großansicht im Messenger
        self.show_internal_image_viewer(data)

    def show_internal_image_viewer(self, data):
        """
        Zeigt das Bild direkt in einem ansprechenden Fenster innerhalb des Messengers an,
        falls kein externes Anzeigeprogramm verfügbar ist oder fehlschlägt.
        """
        try:
            import io
            from PIL import Image, ImageTk
            Image.MAX_IMAGE_PIXELS = 40_000_000

            top = tk.Toplevel(self.root)
            top.title("Bildansicht - Lokaler Messenger")
            top.configure(bg="#1e1e1e")
            top.attributes("-topmost", True)

            try:
                top.iconbitmap(resource_path("app.ico"))
            except Exception:
                pass

            try:
                if not data or len(data) > MAX_IMAGE_B64_BYTES:
                    raise ValueError("Bilddaten überschreiten Limit")
                img = Image.open(io.BytesIO(data))
                disp_img = img.copy()
            except (Image.DecompressionBombError, OSError, ValueError):
                container = tk.Frame(top, bg="#1e1e1e")
                container.pack(fill="both", expand=True, padx=20, pady=20)
                tk.Label(
                    container,
                    text="Bild konnte nicht angezeigt werden",
                    bg="#1e1e1e",
                    fg="#ffffff",
                    font=("Segoe UI", 10),
                ).pack(pady=(0, 15))
                tk.Button(
                    container,
                    text="Schließen",
                    bg="#0078d4",
                    fg="white",
                    activebackground="#005a9e",
                    activeforeground="white",
                    relief="flat",
                    font=("Segoe UI", 9, "bold"),
                    cursor="hand2",
                    padx=15,
                    pady=4,
                    command=top.destroy,
                ).pack()
                top.bind("<Escape>", lambda e: top.destroy())
                top.update_idletasks()
                sw = top.winfo_screenwidth()
                sh = top.winfo_screenheight()
                w = top.winfo_reqwidth()
                h = top.winfo_reqheight()
                top.geometry(f"{w}x{h}+{(sw - w) // 2}+{(sh - h) // 2}")
                top.focus_force()
                return

            sw = top.winfo_screenwidth()
            sh = top.winfo_screenheight()
            max_w = max(400, int(sw * 0.85))
            max_h = max(300, int(sh * 0.85))

            if disp_img.width > max_w or disp_img.height > max_h:
                ratio = min(max_w / disp_img.width, max_h / disp_img.height)
                nw = max(1, int(disp_img.width * ratio))
                nh = max(1, int(disp_img.height * ratio))
                resample_filter = getattr(Image, 'Resampling', Image).LANCZOS
                disp_img = disp_img.resize((nw, nh), resample_filter)

            photo = ImageTk.PhotoImage(disp_img)

            container = tk.Frame(top, bg="#1e1e1e")
            container.pack(fill="both", expand=True, padx=15, pady=15)

            lbl_pic = tk.Label(container, image=photo, bg="#1e1e1e", cursor="hand2")
            lbl_pic.image = photo
            lbl_pic.pack(expand=True)

            bar = tk.Frame(container, bg="#1e1e1e")
            bar.pack(fill="x", pady=(10, 0))

            lbl_info = tk.Label(
                bar,
                text=f"Bildgröße: {img.width} × {img.height} px  (Klick auf Bild oder [Esc] zum Schließen)",
                bg="#1e1e1e",
                fg="#aaaaaa",
                font=("Segoe UI", 9)
            )
            lbl_info.pack(side="left")

            def save_as():
                from tkinter import filedialog
                dest = filedialog.asksaveasfilename(
                    parent=top,
                    defaultextension=".jpg",
                    filetypes=[("JPEG Bild", "*.jpg"), ("Alle Dateien", "*.*")],
                    initialfile="Empfangenes_Bild.jpg"
                )
                if dest:
                    try:
                        with open(dest, "wb") as f:
                            f.write(data)
                        messagebox.showinfo("Gespeichert", f"Bild erfolgreich gespeichert unter:\n{dest}", parent=top)
                    except Exception as err:
                        messagebox.showerror("Fehler", f"Konnte Bild nicht speichern:\n{err}", parent=top)

            btn_save = tk.Button(
                bar, text="💾 Speichern unter...", bg="#2d2d2d", fg="white",
                activebackground="#383838", activeforeground="white",
                relief="flat", font=("Segoe UI", 9), cursor="hand2", padx=10, pady=4,
                command=save_as
            )
            btn_save.pack(side="right", padx=(6, 0))

            btn_close = tk.Button(
                bar, text="Schließen", bg="#0078d4", fg="white",
                activebackground="#005a9e", activeforeground="white",
                relief="flat", font=("Segoe UI", 9, "bold"), cursor="hand2", padx=15, pady=4,
                command=top.destroy
            )
            btn_close.pack(side="right")

            top.bind("<Escape>", lambda e: top.destroy())
            lbl_pic.bind("<Button-1>", lambda e: top.destroy())

            top.update_idletasks()
            w = top.winfo_reqwidth()
            h = top.winfo_reqheight()
            x = (sw - w) // 2
            y = (sh - h) // 2
            top.geometry(f"{w}x{h}+{x}+{y}")
            top.focus_force()
        except Exception as e:
            print(f"Internal image viewer error: {e}")

    def send_as_task(self, text, sender=None, folder_path=None):
        text = (text or "").strip()
        if not text:
            return
        if len(text) > 1500:
            text = text[:1499] + "…"

        lines = [
            "Füge diese Aufgabe in meine To-do-Liste «To-do Justin» ein.",
            "Wähle die passende Sektion (Arbeit, Bestellen oder Privat) und formuliere einen kurzen Titel; Details kommen in die Notiz.",
            "",
            f"Aufgabe: {text}",
        ]
        if sender:
            lines.append(f"Von: {sender}")
        if folder_path:
            lines.append(f"Pfad: {folder_path}")

        prompt = "\n".join(lines)
        encoded = urllib.parse.quote(prompt, safe="")

        try:
            os.startfile("claude://claude.ai/new?q=" + encoded)
        except Exception:
            webbrowser.open("https://claude.ai/new?q=" + encoded)

    def show_notification(self, msg):
        raw_sender = msg.get("sender")
        sender = (str(raw_sender) if raw_sender is not None else "Unbekannt")[:MAX_SENDER_LEN]
        raw_text = msg.get("text")
        message = (str(raw_text) if raw_text is not None else "")[:MAX_TEXT_LEN]
        raw_folder = msg.get("folder_path")
        folder_path = str(raw_folder)[:MAX_FOLDER_LEN] if raw_folder else None
        
        if "history" not in self.config:
            self.config["history"] = []
        msg_data = {
            "time": time.strftime("%d.%m.%Y %H:%M"),
            "sender": sender,
            "message": message
        }
        if folder_path:
            msg_data["folder_path"] = folder_path
        self.config["history"].append(msg_data)
        if len(self.config["history"]) > 50:
            self.config["history"] = self.config["history"][-50:]
        self.save_config()

        self.play_notification_sound()
        self.trigger_screen_flash()
        
        self.active_notifications = [n for n in self.active_notifications if n.winfo_exists()]
        
        notif = tk.Toplevel(self.root)
        self.active_notifications.append(notif)
        
        notif.overrideredirect(True)
        notif.attributes('-topmost', True)
        
        # Colors - Modern Dark Theme
        bg_color = "#202020"
        header_bg = "#2d2d2d"
        accent_color = "#0078D7"
        accent_hover = "#005a9e"
        text_color = "#ffffff"
        text_dim = "#cccccc"
        
        notif.configure(bg=bg_color)
        
        inner_frame = tk.Frame(notif, bg=bg_color)
        inner_frame.pack(fill="both", expand=True)
        
        # Header
        header = tk.Frame(inner_frame, bg=header_bg)
        header.pack(fill="x")
        
        lbl_title = tk.Label(header, text=f"Nachricht von {sender}", bg=header_bg, fg=accent_color, font=("Segoe UI", 10, "bold"))
        lbl_title.pack(side="left", pady=8, padx=15)
        
        current_time = time.strftime("%H:%M")
        lbl_time = tk.Label(header, text=current_time, bg=header_bg, fg=text_dim, font=("Segoe UI", 9))
        lbl_time.pack(side="right", pady=8, padx=15)
        
        # Message content
        window_width = int(340 * self.scale_factor)
        msg_lines = message.count('\n') + len(message) // 40 + 1
        window_height = int(min(max(150, 110 + msg_lines * 20), 400) * self.scale_factor)
        
        # Buttons (pack at bottom first so they are always visible)
        btn_frame = tk.Frame(inner_frame, bg=bg_color)
        btn_frame.pack(fill="x", side="bottom", pady=(0, 15), padx=15)

        def on_close():
            notif.destroy()
            self.root.after(100, self.rearrange_notifications)
            
        def on_reply():
            notif.destroy()
            self.root.after(100, self.rearrange_notifications)
            self.show_window()
            if sender in self.peers:
                self.recipient_var.set(sender)
            else:
                self.update_peers_dropdown()
                self.recipient_var.set(sender)
            self.msg_text.focus_set()

        def on_forward():
            notif.destroy()
            self.root.after(100, self.rearrange_notifications)
            self.show_window()
            fwd_text = f"--- Weitergeleitet von {sender} ---\n{message}"
            self.msg_text.delete("1.0", tk.END)
            self.msg_text.insert(tk.END, fwd_text)
            if folder_path:
                self.attached_folder = folder_path
                self.lbl_folder_att.config(text=f"📁 {os.path.basename(folder_path) or folder_path}")
                self.folder_bar.pack(fill="x", pady=(0, 6), before=self.btn_send)
            if image_b64:
                self.attached_image = image_b64
                if hasattr(self, 'attachment_bar'):
                    self.attachment_bar.pack(fill="x", pady=(0, 10), before=self.btn_send)
            self.recipient_dropdown.focus_set()

        btn_reply = tk.Button(btn_frame, text="Antworten", bg=accent_color, fg="white", 
                              activebackground=accent_hover, activeforeground="white", 
                              relief="flat", command=on_reply, font=("Segoe UI", 9, "bold"), 
                              cursor="hand2", padx=15, pady=4)
        btn_reply.pack(side="left")
        
        btn_forward = tk.Button(btn_frame, text="Weiterleiten", bg="#444444", fg="white", 
                                activebackground="#555555", activeforeground="white", 
                                relief="flat", command=on_forward, font=("Segoe UI", 9), 
                                cursor="hand2", padx=15, pady=4)
        btn_forward.pack(side="left", padx=(5, 0))

        todo_tooltip = [None]

        def hide_todo_tooltip(event=None):
            if todo_tooltip[0] is not None:
                try:
                    todo_tooltip[0].destroy()
                except Exception:
                    pass
                todo_tooltip[0] = None

        def show_todo_tooltip(event=None):
            hide_todo_tooltip()
            tip = tk.Toplevel(notif)
            tip.overrideredirect(True)
            tip.attributes('-topmost', True)
            lbl = tk.Label(
                tip,
                text="An Claude senden und in To-do-Liste eintragen",
                bg="#333333",
                fg="#ffffff",
                font=("Segoe UI", 8),
                padx=6,
                pady=3,
                relief="solid",
                bd=1,
            )
            lbl.pack()
            tip.update_idletasks()
            tip_w = tip.winfo_reqwidth()
            tip_h = tip.winfo_reqheight()
            tx = min(btn_todo.winfo_rootx(), notif.winfo_screenwidth() - tip_w - 8)
            tx = max(8, tx)
            ty = btn_todo.winfo_rooty() - tip_h - 4
            if ty < 8:
                ty = btn_todo.winfo_rooty() + btn_todo.winfo_height() + 4
            tip.geometry(f"+{tx}+{ty}")
            todo_tooltip[0] = tip

        def on_todo():
            hide_todo_tooltip()
            self.send_as_task(message, sender=sender, folder_path=folder_path)
            on_close()

        btn_todo = tk.Button(
            btn_frame,
            text="✓ To-do",
            bg="#444444",
            fg="white",
            activebackground="#2E7D32",
            activeforeground="white",
            relief="flat",
            command=on_todo,
            font=("Segoe UI", 8),
            cursor="hand2",
            padx=8,
            pady=2,
        )
        btn_todo.pack(side="left", padx=(5, 0))
        btn_todo.bind("<Enter>", show_todo_tooltip)
        btn_todo.bind("<Leave>", hide_todo_tooltip)
            
        btn_close = tk.Button(btn_frame, text="Verstanden", bg="#444444", fg="white", 
                              activebackground="#555555", activeforeground="white", 
                              relief="flat", command=on_close, font=("Segoe UI", 9), 
                              cursor="hand2", padx=15, pady=4)
        btn_close.pack(side="right")
        
        if folder_path:
            try:
                folder_card = tk.Frame(inner_frame, bg="#2d2d2d", highlightthickness=1, highlightbackground="#444444", padx=10, pady=6, cursor="hand2")
                folder_card.pack(side="bottom", fill="x", pady=(0, 10), padx=15)
                
                f_icon = self.get_emoji_image("📁", size=22)
                if f_icon:
                    lbl_f_icon = tk.Label(folder_card, image=f_icon, bg="#2d2d2d")
                    lbl_f_icon.image = f_icon
                    lbl_f_icon.pack(side="left", padx=(0, 8))
                else:
                    lbl_f_icon = tk.Label(folder_card, text="📁", font=("Segoe UI Emoji", 14), bg="#2d2d2d", fg="#ffffff")
                    lbl_f_icon.pack(side="left", padx=(0, 8))
                    
                info_frame = tk.Frame(folder_card, bg="#2d2d2d")
                info_frame.pack(side="left", fill="x", expand=True)
                
                folder_name = os.path.basename(folder_path) or folder_path
                lbl_fname = tk.Label(info_frame, text=folder_name, bg="#2d2d2d", fg="#ffffff", font=("Segoe UI", 9, "bold"), anchor="w")
                lbl_fname.pack(fill="x")
                
                lbl_fsub = tk.Label(info_frame, text="📁 Klicken zum Öffnen", bg="#2d2d2d", fg="#4da3ff", font=("Segoe UI", 8), anchor="w")
                lbl_fsub.pack(fill="x")
                
                def open_folder(event=None, p=folder_path):
                    if is_unc_path(p):
                        if not messagebox.askyesno(
                            "Netzwerkpfad öffnen",
                            f"Netzwerkpfad von {sender} öffnen? {p}",
                            parent=notif,
                        ):
                            return
                    resolved = resolve_shared_path(p)
                    if not resolved or not os.path.exists(resolved):
                        messagebox.showwarning(
                            "Ordner nicht gefunden",
                            f"Der Ordner konnte nicht geöffnet werden:\n{p}",
                            parent=notif,
                        )
                        return
                    if not os.path.isdir(resolved):
                        messagebox.showwarning(
                            "Nicht erlaubt",
                            "Aus Sicherheitsgründen werden nur Ordner geöffnet.",
                            parent=notif,
                        )
                        return
                    import subprocess
                    subprocess.Popen(["explorer.exe", os.path.normpath(resolved)])
                        
                def on_f_enter(e):
                    for w in (folder_card, lbl_f_icon, info_frame, lbl_fname, lbl_fsub):
                        try: w.config(bg="#383838")
                        except: pass
                def on_f_leave(e):
                    for w in (folder_card, lbl_f_icon, info_frame, lbl_fname, lbl_fsub):
                        try: w.config(bg="#2d2d2d")
                        except: pass

                for w in (folder_card, lbl_f_icon, info_frame, lbl_fname, lbl_fsub):
                    w.bind("<Enter>", on_f_enter)
                    w.bind("<Leave>", on_f_leave)
                    w.bind("<Button-1>", open_folder)
                    
                window_height += 55
            except Exception as e:
                pass
        
        image_b64 = msg.get("image_b64")
        if image_b64:
            def show_image_error():
                nonlocal window_height
                lbl_err = tk.Label(
                    inner_frame,
                    text="Bild konnte nicht angezeigt werden",
                    bg=bg_color,
                    fg="#aaaaaa",
                    font=("Segoe UI", 9, "italic"),
                )
                lbl_err.pack(side="bottom", pady=(0, 10), padx=15)
                window_height += 30

            if not isinstance(image_b64, str) or len(image_b64) > MAX_IMAGE_B64_BYTES:
                show_image_error()
            else:
                try:
                    import io, base64
                    from PIL import Image, ImageTk
                    Image.MAX_IMAGE_PIXELS = 40_000_000
                    img_data = base64.b64decode(image_b64)
                    img = Image.open(io.BytesIO(img_data))

                    thumb = img.copy()
                    thumb.thumbnail((int(300 * self.scale_factor), int(200 * self.scale_factor)))
                    photo = ImageTk.PhotoImage(thumb)

                    img_card = tk.Frame(inner_frame, bg=bg_color, cursor="hand2")
                    img_card.pack(side="bottom", pady=(0, 10), padx=15)

                    lbl_img = tk.Label(img_card, image=photo, bg=bg_color, cursor="hand2")
                    lbl_img.image = photo
                    lbl_img.pack()

                    lbl_hint = tk.Label(img_card, text="🔍 Klicken für Großansicht", bg=bg_color, fg="#888888", font=("Segoe UI", 8), cursor="hand2")
                    lbl_hint.pack(pady=(2, 0))

                    def open_image(event=None, d=img_data):
                        self.open_image_fullscreen(d)

                    lbl_img.bind("<Button-1>", open_image)
                    lbl_hint.bind("<Button-1>", open_image)
                    img_card.bind("<Button-1>", open_image)
                    window_height += thumb.height + 35
                except (Image.DecompressionBombError, OSError, ValueError):
                    show_image_error()
                except Exception:
                    show_image_error()

        # Text Widget with full-color emojis
        txt_msg = tk.Text(inner_frame, bg=bg_color, fg=text_color, font=("Segoe UI", 10),
                          wrap="word", bd=0, highlightthickness=0, relief="flat",
                          cursor="arrow", padx=0, pady=0)
        txt_msg.pack(pady=15, padx=15, fill="both", expand=True)
        self.render_rich_text_with_emojis(txt_msg, message, size=18)
        txt_msg.config(state="disabled")
        
        notif.update_idletasks()
        min_btn_width = btn_frame.winfo_reqwidth() + 30 + int(10 * self.scale_factor)
        window_width = max(window_width, min_btn_width)

        screen_width = notif.winfo_screenwidth()
        screen_height = notif.winfo_screenheight()
        
        x_cordinate = screen_width - window_width - 20
        offset = sum(n.winfo_height() + 10 for n in self.active_notifications[:-1])
        y_cordinate = screen_height - window_height - 60 - offset
        
        notif.geometry(f"{window_width}x{window_height}+{x_cordinate}+{y_cordinate}")
        notif.update_idletasks()
        
        # Apply rounded corners using Windows API
        try:
            import ctypes
            hwnd = ctypes.windll.user32.GetParent(notif.winfo_id())
            if not hwnd:
                hwnd = notif.winfo_id()
            rgn = ctypes.windll.gdi32.CreateRoundRectRgn(0, 0, window_width, window_height, 20, 20)
            ctypes.windll.user32.SetWindowRgn(hwnd, rgn, True)
        except Exception:
            pass
        
        def start_move(event):
            notif.x = event.x
            notif.y = event.y

        def stop_move(event):
            notif.x = None
            notif.y = None

        def do_move(event):
            deltax = event.x - notif.x
            deltay = event.y - notif.y
            x = notif.winfo_x() + deltax
            y = notif.winfo_y() + deltay
            notif.geometry(f"+{x}+{y}")
            
        for widget in (notif, inner_frame, header, lbl_title, lbl_time, txt_msg):
            widget.bind("<ButtonPress-1>", start_move)
            widget.bind("<ButtonRelease-1>", stop_move)
            widget.bind("<B1-Motion>", do_move)

        notif.update_idletasks()

    def rearrange_notifications(self):
        self.active_notifications = [n for n in self.active_notifications if n.winfo_exists()]
        
        if not self.active_notifications:
            return
            
        screen_width = self.active_notifications[0].winfo_screenwidth()
        screen_height = self.active_notifications[0].winfo_screenheight()
        
        current_offset = 0
        for notif in self.active_notifications:
            window_width = notif.winfo_width()
            window_height = notif.winfo_height()
            
            x_cordinate = screen_width - window_width - 20
            y_cordinate = screen_height - window_height - 60 - current_offset
            
            notif.geometry(f"{window_width}x{window_height}+{x_cordinate}+{y_cordinate}")
            current_offset += window_height + 10

if __name__ == "__main__":
    try:
        from ctypes import windll
        windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass

    _app_mutex = None
    if os.name == "nt":
        try:
            import ctypes
            _app_mutex = ctypes.windll.kernel32.CreateMutexW(None, False, "LokalerMessengerMutex")
            if ctypes.windll.kernel32.GetLastError() == 183:
                if "--autostart" not in sys.argv:
                    _tmp = tk.Tk()
                    _tmp.withdraw()
                    messagebox.showinfo(
                        "Lokaler Messenger",
                        "Der Lokaler Messenger läuft bereits im Hintergrund (Symbol unten rechts in der Taskleiste).",
                        parent=_tmp,
                    )
                    _tmp.destroy()
                sys.exit(0)
        except Exception:
            pass

    root = tk.Tk()
    app = MessengerApp(root)
    root.mainloop()