import tkinter as tk
from tkinter import ttk, simpledialog, messagebox
import socket
import threading
import json
import os
import sys
import time
import uuid

try:
    import pystray
    from PIL import Image, ImageDraw
    HAS_TRAY = True
except ImportError:
    HAS_TRAY = False

# Permanenter Config-Pfad im AppData Verzeichnis
APPDATA_DIR = os.path.join(os.environ.get("APPDATA", ""), "LokalerMessenger")
if not os.path.exists(APPDATA_DIR):
    try:
        os.makedirs(APPDATA_DIR)
    except:
        pass
CONFIG_FILE = os.path.join(APPDATA_DIR, "config.json")

PORT = 31415

class MessengerApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Lokaler Messenger")
        self.root.geometry("450x350")
        self.root.configure(bg="#f0f0f0")
        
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
            
        self.peers = set()
        self.active_notifications = []
        
        self.setup_ui()
        
        if HAS_TRAY:
            self.setup_tray()
        
        # Setup Networking
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        if os.name == 'nt':
            self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.sock.bind(("", PORT))
        
        self.listen_thread = threading.Thread(target=self.listen_network, daemon=True)
        self.listen_thread.start()
        
        self.announce_thread = threading.Thread(target=self.announce_presence, daemon=True)
        self.announce_thread.start()
        
        # Autostart - versteckt starten
        if "--autostart" in sys.argv:
            self.root.withdraw()
            
    def create_tray_image(self):
        # Erstellt ein kleines Icon (Chat-Blase) für die Taskleiste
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
        
        tk.Label(header, text=f"Angemeldet als: {self.name}", bg="#005b9f", fg="white", font=("Segoe UI", 12, "bold")).pack(pady=12, padx=15, anchor="w")
        
        container = tk.Frame(self.root, bg="#f0f0f0", padx=20, pady=20)
        container.pack(fill="both", expand=True)
        
        tk.Label(container, text="Empfänger:", bg="#f0f0f0", font=("Segoe UI", 10)).pack(anchor="w")
        
        self.recipient_var = tk.StringVar(value="An Alle")
        self.recipient_dropdown = ttk.Combobox(container, textvariable=self.recipient_var, state="readonly", font=("Segoe UI", 10))
        self.recipient_dropdown['values'] = ["An Alle"]
        self.recipient_dropdown.pack(fill="x", pady=(0, 15))
        
        tk.Label(container, text="Nachricht:", bg="#f0f0f0", font=("Segoe UI", 10)).pack(anchor="w")
        self.msg_text = tk.Text(container, height=6, font=("Segoe UI", 10))
        self.msg_text.pack(fill="both", expand=True, pady=(0, 15))
        
        send_btn = tk.Button(container, text="Nachricht senden", bg="#0078D7", fg="white", font=("Segoe UI", 10, "bold"), relief="flat", command=self.send_message, cursor="hand2")
        send_btn.pack(fill="x", ipady=5)
        
        copyright_lbl = tk.Label(container, text="© 2026 Justin Metry", bg="#f0f0f0", fg="#aaaaaa", font=("Segoe UI", 8))
        copyright_lbl.pack(pady=(10, 0))
        
    def update_peers_dropdown(self):
        current = self.recipient_var.get()
        peers_list = sorted(list(self.peers))
        values = ["An Alle"] + peers_list
        self.recipient_dropdown['values'] = values
        if current not in values and current != "An Alle":
            self.recipient_var.set("An Alle")

    def listen_network(self):
        while True:
            try:
                data, addr = self.sock.recvfrom(4096)
                msg = json.loads(data.decode("utf-8"))
                
                msg_type = msg.get("type")
                sender = msg.get("sender")
                
                if sender == self.name:
                    continue
                    
                if msg_type == "announce":
                    if sender not in self.peers:
                        self.peers.add(sender)
                        self.root.after(0, self.update_peers_dropdown)
                        
                elif msg_type == "message":
                    msg_id = msg.get("id")
                    if msg_id:
                        if not hasattr(self, 'seen_messages'):
                            self.seen_messages = set()
                        if msg_id in self.seen_messages:
                            continue
                        self.seen_messages.add(msg_id)
                        if len(self.seen_messages) > 1000:
                            self.seen_messages.clear()
                            
                    target = msg.get("target")
                    text = msg.get("text")
                    if target == "An Alle" or target == self.name:
                        self.root.after(0, self.show_notification, sender, text)
                        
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
        text = self.msg_text.get("1.0", tk.END).strip()
        
        if not text:
            messagebox.showwarning("Fehler", "Die Nachricht ist leer.")
            return
            
        msg = {
            "id": str(uuid.uuid4()),
            "type": "message",
            "sender": self.name,
            "target": target,
            "text": text
        }
        
        try:
            data = json.dumps(msg).encode("utf-8")
            bcasts = self.get_broadcast_addresses()
            for bcast in bcasts:
                try:
                    self.sock.sendto(data, (bcast, PORT))
                except:
                    pass
                
            self.msg_text.delete("1.0", tk.END)
            
            if HAS_TRAY:
                self.root.withdraw()
            
            btn = self.root.focus_get()
            if isinstance(btn, tk.Button):
                original_text = btn.cget("text")
                btn.config(text="Gesendet!", bg="#107C10")
                self.root.after(2000, lambda: btn.config(text=original_text, bg="#0078D7"))
                
        except Exception as e:
            messagebox.showerror("Fehler", f"Senden fehlgeschlagen: {e}")

    def show_notification(self, sender, message):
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
        window_width = 340
        msg_lines = message.count('\n') + len(message) // 40 + 1
        window_height = min(max(150, 110 + msg_lines * 20), 400)
        
        # Text Label - Explicitly align text to the left/top (anchor="nw")
        lbl_msg = tk.Label(inner_frame, text=message, bg=bg_color, fg=text_color, font=("Segoe UI", 10), 
                           wraplength=window_width-30, justify="left", anchor="nw")
        lbl_msg.pack(pady=15, padx=15, fill="both", expand=True)
        
        # Buttons
        btn_frame = tk.Frame(inner_frame, bg=bg_color)
        btn_frame.pack(fill="x", side="bottom", pady=(0, 15), padx=15)
        
        def on_close():
            notif.destroy()
            self.root.after(100, self.rearrange_notifications)
            
        def on_reply():
            notif.destroy()
            self.root.after(100, self.rearrange_notifications)
            self.show_window()
            if sender not in self.peers:
                self.peers.add(sender)
                self.update_peers_dropdown()
            self.recipient_var.set(sender)
            self.msg_text.focus_set()
            
        btn_reply = tk.Button(btn_frame, text="Antworten", bg=accent_color, fg="white", 
                              activebackground=accent_hover, activeforeground="white", 
                              relief="flat", command=on_reply, font=("Segoe UI", 9, "bold"), 
                              cursor="hand2", padx=15, pady=4)
        btn_reply.pack(side="left")
            
        btn_close = tk.Button(btn_frame, text="Verstanden", bg="#444444", fg="white", 
                              activebackground="#555555", activeforeground="white", 
                              relief="flat", command=on_close, font=("Segoe UI", 9), 
                              cursor="hand2", padx=15, pady=4)
        btn_close.pack(side="right")
        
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
            
        for widget in (notif, inner_frame, header, lbl_title, lbl_time, lbl_msg):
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
    root = tk.Tk()
    try:
        from ctypes import windll
        windll.shcore.SetProcessDpiAwareness(1)
    except:
        pass
    app = MessengerApp(root)
    root.mainloop()
