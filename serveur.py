import socket
import threading
import json
import time
import random
from constants import GRID_W, GRID_H
from arene import Arene
from simulateur import Simulateur
from robot import Robot
from programme import Programme

""" 
    code realiser avec l'aide de :
    site: stackoverflow
    url : https://stackoverflow.com/questions/77746514/error-when-sending-json-data-with-python-sockets 
    et aussi grace à cette vidéo : https://www.youtube.com/watch?v=VvwLXnY-mKk & 
    https://www.youtube.com/watch?v=-3B1v-K1oXE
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



# Serveur
class RoboWarsServer:
    def __init__(self, host="0.0.0.0", port=5000, vitesse_ms=300):
        self.host = host
        self.port = port
        self.vitesse_ms = vitesse_ms

        self.arene = Arene()
        self.arene.generer_obstacles_aleatoires()

        self.sim = Simulateur(self.arene)
        self.sim.logger = self.on_simulateur_log

        self.clients = []  
        self.lock =  threading.Lock()

        self.running = True
        self.game_started = False
        self.events = []

    def broadcast(self, obj):
        dead = []
        for c in self.clients:
            try:
                send_json(c, obj)
            except Exception:
                dead.append(c)
        for c in dead:
            try:
                self.clients.remove(c)
            except ValueError:
                pass
            try:
                c.close()
            except Exception:
                pass

    def random_free_cell(self):
        essais = 5000
        while essais > 0:
            essais -= 1
            x = random.randint(0, GRID_W - 1)
            y = random.randint(0, GRID_H - 1)
            if self.arene.est_libre(x, y) and (self.sim.robot_a(x, y) is None):
                return x, y
        # fallback (rare)
        for y in range(GRID_H):
            for x in range(GRID_W):
                if self.arene.est_libre(x, y) and (self.sim.robot_a(x, y) is None):
                    return x, y
        return 0, 0

    def obstacles_as_strings(self):
        lignes = []
        for y in range(self.arene.hauteur):
            s = ""
            for x in range(self.arene.largeur):
                s += "#" if self.arene.obstacles[y][x] else "."
            lignes.append(s)
        return lignes

    def on_simulateur_log(self, message):
        parts = message.strip().split()
        if len(parts) == 5 and parts[0] == "ANIM_SHOT":
            _, x1, y1, x2, y2 = parts
            with self.lock:
                self.events.append({"type": "EVENT", "name" : "SHOT","x1": int(x1),  "y1" : int(y1),"x2": int(x2), "y2": int(y2)})
            return

        if len(parts) == 6 and parts[0] == "EVENT" and parts[1] == "SHOT":
            _, _, x1, y1, x2, y2 = parts
            with self.lock:
                self.events.append({ "type" : "EVENT", "name": "SHOT","x1": int(x1), "y1": int(y1),"x2": int(x2), "y2": int(y2)})
            return

        print(message)

    def handle_client(self, sock, addr):
        try:
            send_json(sock, {"type": "INIT", "grid_w": GRID_W,"grid_h": GRID_H,"obstacles": self.obstacles_as_strings(),"started": self.game_started})

            for msg in recv_json_messages(sock):
                t = msg.get("type")

                if t == "JOIN":
                    nom = msg.get("nom", "Joueur")
                    print(f"[JOIN] {nom} @ {addr}")

                elif t == "ADD_ROBOT":
                    # on reçoit un robot et son programme
                    nom = msg.get("nom", "Robot")
                    energie = int(msg.get("energie", 1200))
                    portee = int(msg.get("portee", 4))
                    couleur = msg.get("couleur", "#1976d2")
                    programme_lignes = msg.get("programme", [])

                    if not programme_lignes or not str(programme_lignes[0]).startswith(";"):
                        send_json(sock, {"type": "ERROR", "message": "Programme invalide (ligne 1 doit commencer par ;)"} )
                        continue

                    with self.lock:
                        rid = len(self.sim.robots)
                        if rid >= 6:
                            send_json(sock, {"type": "ERROR", "message": "Maximum 6 robots"} )
                            continue

                        try:
                            prog = Programme.depuis_lignes(programme_lignes)
                        except Exception as e:
                            send_json(sock, {"type": "ERROR", "message": f"Erreur programme: {e}"} )
                            continue

                        x, y = self.random_free_cell()
                        robot = Robot(rid=rid, nom=nom,x=x, y=y,energie=energie, portee=portee,couleur=couleur,programme=prog)

                        try:
                            self.sim.ajouter_robot(robot)
                        except Exception as e:
                            send_json(sock, {"type": "ERROR", "message": f"Erreur ajout robot: {e}"} )
                            continue
                        print(f"[ROBOT] Ajouté: {robot.nom} rid={robot.rid} pos=({robot.x},{robot.y})")
                        self.broadcast({"type": "LOBBY", "nb_robots": len(self.sim.robots)})
                        # auto start a partir de 2 robots
                        if (not self.game_started) and len(self.sim.robots) >= 2:

                            self.game_started = True
                            self.broadcast({"type": "START"})

                else:
                    send_json(sock, {"type": "ERROR", "message": "Message inconnu"} )

        except Exception as e:
            print(f"[CLIENT ERROR] {addr}: {e}")
        finally:
            with self.lock:
                if sock in self.clients:
                    self.clients.remove(sock)
            try:
                sock.close()
            except Exception:
                pass
            print(f"[DISCONNECT] {addr}")

    def simulation_loop(self):
        while self.running:
            time.sleep(self.vitesse_ms / 1000.0)

            with self.lock:
                if not self.game_started:
                    continue

                self.sim.pas()

                state = {"type": "STATE", "tour": self.sim.tour, "robots": [
                        {"rid": r.rid, "nom": r.nom,
                            "x": r.x, "y": r.y,
                            "energie": r.energie,
                            "portee": r.portee,
                            "couleur": r.couleur,
                            "vivant": bool(r.vivant and r.energie > 0),
                            "invisible": r.invisible }
                        for r in self.sim.robots ],
                    "mines": [{ "x": x, "y": y,"couleur": getattr(mine, "couleur", "#ffc107"),"mid": mine.mid}
                        for (x, y), mine in self.arene.mines.items()]}

                events_to_send = self.events[:]
                self.events.clear()

            self.broadcast(state)
            for ev in events_to_send:
                self.broadcast(ev)

    def start(self):
        threading.Thread(target=self.simulation_loop, daemon=True).start()
        srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        srv.bind((self.host, self.port))
        srv.listen(10)
        print(f"Serveur RoboWars sur {self.host}:{self.port}")

        try:
            while self.running:
                client_sock, addr = srv.accept()
                with self.lock:
                    self.clients.append(client_sock)
                print(f"[connect] {addr}")
                threading.Thread(target=self.handle_client, args=(client_sock, addr), daemon=True).start()
        except KeyboardInterrupt:
            print("Arrêt serveur")
        finally:
            self.running = False
            try:
                srv.close()
            except Exception:
                pass


if __name__ == "__main__":
    RoboWarsServer(port=5000, vitesse_ms=250).start()
