import socket
import threading
import json
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from constants import CASE, MARGE, ENERGIE_MIN, ENERGIE_MAX

"""
    ressources : https://enzircle.hashnode.dev/handling-message-boundaries-in-socket-programming 
    et d'autres page de stackoverflow 
"""

def send_json(sock, obj):
    data = (json.dumps(obj) + "\n").encode("utf-8")
    sock.sendall(data)

def recv_json_messages(sock):
    buffer = b""
    while True:
        chunk = sock.recv(4096)
        if not chunk:
            return
        buffer += chunk
        while b"\n" in buffer:
            line, buffer = buffer.split(b"\n", 1)
            line = line.decode("utf-8").strip()
            if line:
                yield json.loads(line)


class ClientApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("RoboWars - Client")
        self.geometry("1200x700")

        self.sock = None
        self.net_thread = None

        # état reçu
        self.grid_w = 30
        self.grid_h = 20
        self.obstacles = []
        self.robots = []
        self.mines = []
        self.tour = 0

        self.animations = []

        # paramétres d'envoi robot
        self.nom_robot = tk.StringVar(value="MonRobot")
        self.energie = tk.IntVar(value=1200)
        self.portee = tk.IntVar(value=4)
        self.couleur = tk.StringVar(value="#1976d2")

        self._build_ui()

    def _build_ui(self):
        self.canvas = tk.Canvas(self, bg="white",width=MARGE*2 + self.grid_w*CASE, height=MARGE*2 + self.grid_h*CASE)
        self.canvas.place(x=0, y=0)

        panel = tk.Frame(self)
        panel.place(x=MARGE*2 + self.grid_w*CASE, y=0, relheight=1, width=300)

        ttk.Label(panel, text="Connexion", font= ("TkDefaultFont", 11, "bold")).pack(anchor="w", padx=10, pady=(10, 4))
        self.entry_host = ttk.Entry(panel)
        self.entry_host.insert(0, "127.0.0.1")
        self.entry_host.pack(fill="x", padx=10)

        self.entry_port = ttk.Entry(panel)
        self.entry_port.insert(0, "5000")
        self.entry_port.pack(fill="x", padx=10, pady=(4, 10))

        ttk.Button(panel, text="Se connecter", command=self.connect).pack(fill="x", padx=10)

        ttk.Separator(panel).pack(fill="x", padx=10, pady=10)

        ttk.Label(panel, text="Envoyer un robot (.rbt)", font=("TkDefaultFont", 11, "bold")).pack(anchor="w", padx=10, pady=(0, 4))

        bloc = ttk.Frame(panel)
        bloc.pack(fill="x", padx=10, pady=4)

        ttk.Label(bloc, text="Nom :").grid(row=0, column=0, sticky="w")
        ttk.Entry(bloc, textvariable=self.nom_robot, width=18).grid(row=0, column=1, sticky="e")
        ttk.Label(bloc, text="Energie :").grid(row=1, column=0, sticky="w")
        ttk.Spinbox(bloc, from_=ENERGIE_MIN, to=ENERGIE_MAX, textvariable=self.energie, width=8).grid(row=1, column=1, sticky="e")
        ttk.Label(bloc, text="Portee :").grid(row=2, column=0, sticky="w")

        ttk.Spinbox(bloc, from_=2, to=6, textvariable=self.portee, width=8).grid(row=2, column=1, sticky="e")

        ttk.Label(bloc, text="Couleur :").grid(row=3, column=0, sticky="w")
        ttk.Entry(bloc, textvariable=self.couleur, width=18).grid(row=3, column=1, sticky="e")

        ttk.Button(panel, text="Choisir .rbt et envoyer", command=self.send_robot_file).pack(fill="x", padx=10, pady=6)

        ttk.Separator(panel).pack(fill="x", padx=10, pady=10)

        self.log = tk.Text(panel, height=14, wrap="word", state="disabled")
        self.log.pack(fill="both", expand=True, padx=10, pady=(0, 10))

    def log_line(self, s):
        self.log.config(state="normal")
        self.log.insert("end", s + "\n")
        self.log.see("end")
        self.log.config(state="disabled")

    #connexion
    def connect(self):
        host = self.entry_host.get().strip()
        port = int(self.entry_port.get().strip())

        try:
            self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.sock.connect((host, port))
        except Exception as e:
            messagebox.showerror("Connexion", str(e))
            return

        self.log_line(f"Connecté à {host}:{port}")
        send_json(self.sock, {"type": "JOIN", "nom": "Client"})

        self.net_thread = threading.Thread(target=self.network_loop, daemon=True)
        self.net_thread.start()

    def network_loop(self):
        try:
            for msg in recv_json_messages(self.sock):
                self.after(0, lambda m=msg: self.on_message(m))
        except Exception as e:
            self.after(0, lambda: self.log_line(f"Erreur réseau: {e}"))

  
    def on_message(self, msg):
        t = msg.get("type")

        if t == "INIT":
            self.grid_w = msg["grid_w"]
            self.grid_h = msg["grid_h"]
            obstacles = msg.get("obstacles", [])
            self.obstacles = [[False]*self.grid_w for _ in range(self.grid_h)]
            for y, line in enumerate(obstacles):
                for x, ch in enumerate(line):
                    self.obstacles[y][x] = (ch == "#")
            self.resize_canvas()
            self.draw()
            self.log_line("INIT reçu (obstacles).")

        elif t == "LOBBY":
            self.log_line(f"Salle: {msg.get('nb_robots', 0)} robot(s)")

        elif t == "START":
            self.log_line("La partie démarre !")

        elif t == "STATE":
            self.tour = msg.get("tour", 0)
            self.robots = msg.get("robots", [])
            self.mines = msg.get("mines", [])
            self.draw()
            self.play_animations()

        elif t == "EVENT":
            name = msg.get("name")
            if name == "SHOT":
                self.animations.append(("SHOT", msg["x1"], msg["y1"], msg["x2"], msg["y2"]))

        elif t == "ERROR":
            self.log_line("ERREUR: " + msg.get("message", ""))
        else:
            self.log_line("Message inconnu: " + str(msg))


    def send_robot_file(self):
        if not self.sock:
            messagebox.showwarning("Robot", "Connecte toi d'abord au serveur ")
            return

        path = filedialog.askopenfilename(title="Programme robot (.rbt)", filetypes=[("Robot", "*.rbt"), ("Tous", "*.*")])
        if not path:
            return

        try:
            lignes = open(path, "r", encoding="utf-8").read().splitlines()
        except Exception as e:
            messagebox.showerror("Fichier", str(e))
            return

        payload = {
            "type": "ADD_ROBOT",
            "nom": self.nom_robot.get().strip() or "Robot",
            "programme": lignes,
            "energie": int(self.energie.get()),
            "portee": int(self.portee.get()),
            "couleur": self.couleur.get().strip() or "#1976d2"
        }

        try:
            send_json(self.sock, payload)
            self.log_line(f"Robot envoyé: {payload['nom']}")
        except Exception as e:
            messagebox.showerror("Envoi", str(e))


    def resize_canvas(self):
        self.canvas.config(width=MARGE*2 + self.grid_w*CASE, height=MARGE*2 + self.grid_h*CASE)

    def draw(self):
        self.canvas.delete("all")

        # grille + obstacles
        for y in range(self.grid_h):
            for x in range(self.grid_w):
                px = MARGE + x * CASE
                py = MARGE + y * CASE
                couleur = "#9e9e9e" if self.obstacles[y][x] else "white"
                self.canvas.create_rectangle(px, py, px + CASE, py + CASE,outline="#e0e0e0", fill=couleur)

        # mines (couleur reçue)
        for m in self.mines:
            mx, my = m["x"], m["y"]
            px = MARGE + mx * CASE
            py = MARGE + my * CASE
            self.canvas.create_oval(px + 8, py + 8, px + CASE - 8, py + CASE - 8,outline="#333", fill=m.get("couleur", "#ffc107"))

        # robots
        for r in self.robots:
            px = MARGE + r["x"] * CASE
            py = MARGE + r["y"] * CASE
            vivant = r.get("vivant", True)

            if not vivant:
                contour, remplissage = "#555", "#bdbdbd"
            else:
                contour, remplissage = "#212121", r.get("couleur", "#1976d2")

            self.canvas.create_rectangle(px + 4, py + 4, px + CASE - 4, py + CASE - 4,outline=contour, width=2, fill=remplissage)

            if r.get("invisible", 0) > 0 and vivant:
                self.canvas.create_rectangle(px + 1, py + 1, px + CASE - 1, py + CASE - 1,outline=remplissage, width=2)

            ratio = max(0, r.get("energie", 0)) / ENERGIE_MAX
            largeur = int((CASE - 8) * ratio)
            self.canvas.create_rectangle(px + 4, py + CASE - 6, px + 4 + largeur, py + CASE - 3,outline="", fill="#4caf50")

        self.canvas.create_text(10, 10, anchor="nw", text=f"Tour: {self.tour}")

    def play_animations(self):
        for anim in self.animations:
            if anim[0] == "SHOT":
                x, x1, y1, x2, y2 = anim
                self.animate_shot(x1, y1, x2, y2)
        self.animations.clear()

    def animate_shot(self, x1, y1, x2, y2):
        px1 = MARGE + x1 * CASE + CASE // 2

        py1 = MARGE + y1 * CASE + CASE // 2
        px2 = MARGE + x2 * CASE + CASE // 2
        py2 = MARGE + y2 * CASE + CASE // 2
        line_id = self.canvas.create_line(px1, py1, px2, py2, width=4, fill="red")
        self.after(150, lambda: self.canvas.delete(line_id))


if __name__ == "__main__":
    ClientApp().mainloop()
