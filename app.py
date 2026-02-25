import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from constants import GRID_W, GRID_H, CASE, MARGE, ENERGIE_MIN, ENERGIE_MAX, SENS
from arene import Arene
from simulateur import Simulateur
from programme import Programme
from robot import Robot


class ApplicationJeu(tk.Tk):
    """
    interface graphique du jeu.
    Affiche la grille, les robots, les mines et les obstacles.
    permet de charger des fichiers et ajouter des robots
    """

    def __init__(self):
        super().__init__()
        self.title("RoboWars")
        self.geometry("1200x700")

        # donnees
        self.arene = Arene()
        self.simulateur = Simulateur(self.arene)
        self.simulateur.logger = self.journaliser

        self.index_robot_selectionne = None

        self.robot_en_attente = None

        # parametres
        self.distance_reperage = tk.IntVar(value=SENS)
        self.energie_par_defaut = tk.IntVar(value=1200)
        self.vitesse_ms = tk.IntVar(value=300)

        self.labels_infos_robots = {}
        self.animations_en_attente = []

        self.construire()
        self.dessiner()

    # JOURNAL
    def journaliser(self, message):
       
        if message.startswith("ANIM_SHOT"):
            x, x1, y1, x2, y2 = message.split()
            self.animations_en_attente.append(( "SHOT", int(x1), int(y1), int(x2), int(y2) ))
            return

        self.zone_infos.config(state="normal")
        self.zone_infos.insert("end", message + "\n")
        self.zone_infos.see("end")
        self.zone_infos.config(state="disabled")

    # animation du tir
    def animer_tir(self, x1, y1, x2, y2):
        # centre des cases
        px1 = MARGE + x1 * CASE + CASE // 2
        py1 = MARGE + y1 * CASE + CASE // 2
        px2 = MARGE + x2 * CASE + CASE // 2
        py2 = MARGE + y2 * CASE + CASE // 2

        # laser
        ligne = self.canvas.create_line(px1, py1, px2, py2, width=3, fill="red")

        # suppression laser
        self.after(200, lambda: self.canvas.delete(ligne))

    def jouer_animations(self):
        for anim in self.animations_en_attente:
            if anim[0] == "SHOT":
                x, x1, y1, x2, y2 = anim
                self.animer_tir(x1, y1, x2, y2)

        self.animations_en_attente.clear()

    # BARRE INFOS ROBOTS
    def dessiner_infos_robots(self):
        for robot in self.simulateur.robots:
            if robot.rid not in self.labels_infos_robots:
                cadre = tk.Frame(self.barre_infos, bg="#eeeeee")
                cadre.pack(side="left", padx=15)

                tk.Canvas(cadre, width=20, height=20, bg=robot.couleur, highlightthickness=1).pack(pady=(2, 0))

                tk.Label(cadre, text=robot.nom, bg="#eeeeee", font=("Arial", 10, "bold")).pack()

                label_energie = tk.Label(cadre, text=f"Energie : {robot.energie}", bg="#eeeeee")
                label_energie.pack()

                self.labels_infos_robots[robot.rid] = label_energie

        for robot in self.simulateur.robots:
            self.labels_infos_robots[robot.rid].config(text=f"Energie : {max(0, robot.energie)}")

    def reinitialiser_barre_infos(self):

        for widget in self.barre_infos.winfo_children():
            widget.destroy()
        self.labels_infos_robots.clear()

    # CONSTRUCTION UI
    def construire(self):
        self.barre_infos = tk.Frame(self, height=70, bg="#eeeeee")
        self.barre_infos.place(x=0, y=0, width=MARGE * 2 + GRID_W * CASE)

        self.canvas = tk.Canvas(self,bg="white",width=MARGE * 2 + GRID_W * CASE,height=MARGE * 2 + GRID_H * CASE,)
        self.canvas.place(x=0, y=70)
        self.canvas.bind("<Button-1>", self.clic_grille)

        panneau = tk.Frame(self)
        panneau.place(x=MARGE * 2 + GRID_W * CASE, y=0, relheight=1, width=300)

        ttk.Label(panneau, text="Parametres", font=("TkDefaultFont", 11, "bold")).pack(anchor="w", pady=(8, 4), padx=10)

        bloc = ttk.Frame(panneau)
        bloc.pack(padx=10, pady=4, fill="x")

        ttk.Label(bloc, text="Energie par robot :").grid(row=0, column=0, sticky="w")
        ttk.Spinbox(bloc, from_=ENERGIE_MIN, to=ENERGIE_MAX, textvariable=self.energie_par_defaut, width=8).grid(row=0, column=1, sticky="e")

        ttk.Label(bloc, text="Distance reperage :").grid(row=1, column=0, sticky="w")
        ttk.Spinbox(bloc, from_=2, to=6, textvariable=self.distance_reperage, width=8).grid(row=1, column=1, sticky="e")

        ttk.Label(bloc, text="Vitesse (ms) :").grid(row=2, column=0, sticky="w")
        ttk.Spinbox(bloc, from_=60, to=1000, increment=20, textvariable=self.vitesse_ms, width=8).grid(row=2, column=1, sticky="e")

        ttk.Separator(panneau).pack(fill="x", padx=10, pady=8)

        ttk.Button(panneau, text="Charger obstacles", command=self.charger_obstacles).pack(fill="x", padx=10)
        ttk.Button(panneau, text="Generer obstacles", command=self.generer_obstacles).pack(fill="x", padx=10, pady=2)
        ttk.Button(panneau, text="Ajouter robot (.rbt)", command=self.demander_robot).pack(fill="x", padx=10, pady=2)
        ttk.Button(panneau, text="Reinitialiser robots", command=self.reinitialiser_robots).pack(fill="x", padx=10)

        ttk.Separator(panneau).pack(fill="x", padx=10, pady=8)

        controles = ttk.Frame(panneau)
        controles.pack(fill="x", padx=10)

        ttk.Button(controles, text="▶ Lancer" , command=self.lancer).grid(row=0, column=0, sticky="ew")
        ttk.Button(controles, text="⏸ Pause", command=self.mettre_en_pause).grid(row=0, column=1, sticky="ew", padx=4)
        ttk.Button(controles, text="⟲ Pas suivant", command=self.pas_suivant).grid(row=0, column=2, sticky="ew")

        for i in range(3):
            controles.grid_columnconfigure(i, weight=1)

        ttk.Separator(panneau).pack(fill="x", padx=10, pady=8)

        self.zone_infos = tk.Text(panneau, height=12, wrap="word", state="disabled")
        self.zone_infos.pack(fill="both", expand=True, padx=10, pady=4)

        ttk.Button(panneau, text="Aide", command=self.afficher_aide).pack(fill="x", padx=10, pady=(0, 8))

    # ACTIONS :

    # placement du robot
    def clic_grille(self, evenement):
        gx = (evenement.x - MARGE) // CASE
        gy = (evenement.y - MARGE) // CASE

        if not (0 <= gx < GRID_W and 0 <= gy < GRID_H):
            return

        if self.index_robot_selectionne is None:
            return

        if (not self.arene.est_libre(gx, gy)) or self.simulateur.robot_a(gx, gy):
            messagebox.showwarning("Placement", "Case non libre.")
            return

        info = self.robot_en_attente
        robot = Robot(rid=self.index_robot_selectionne,nom=info["nom"],x=gx,y=gy,energie=info["energie"],portee=info["portee"],couleur=info["couleur"],programme=info["programme"],)

        try:
            self.simulateur.ajouter_robot(robot)
            self.journaliser(f"Robot ajoute : {robot.nom} @({gx},{gy})")
        except Exception as erreur:
            messagebox.showerror("Erreur robot", str(erreur))
        finally:
            self.index_robot_selectionne = None
            self.robot_en_attente = None
            self.dessiner()

    def charger_obstacles(self):
        chemin = filedialog.askopenfilename(
            title="Fichier obstacles (20x30)",
            filetypes=[("Texte", "*.txt"), ("Tous", "*.*")],
        )
        if not chemin:
            return
        try:
            self.arene.charger_fichier_obstacles(chemin)
            self.journaliser("Obstacles charges.")
            self.dessiner()
        except Exception as erreur:
            messagebox.showerror("Erreur obstacles", str(erreur))

    def generer_obstacles(self):
        self.arene.generer_obstacles_aleatoires()
        self.journaliser("Obstacles generes aleatoirement.")
        self.dessiner()

    def demander_robot(self):
        if len(self.simulateur.robots) >= 6:
            messagebox.showwarning("Limite", "Maximum 6 robots.")
            return

        chemin = filedialog.askopenfilename(
            title="Programme robot (.rbt)", filetypes=[("Robot", "*.rbt"), ("Tous", "*.*")],)
        if not chemin:
            return

        try:
            programme = Programme(chemin)
        except Exception as erreur:
            messagebox.showerror("Erreur programme", str(erreur))
            return

        palette = ["#d32f2f", "#1976d2", "#388e3c", "#f57c00", "#7b1fa2", "#00796b"]
        couleur = palette[len(self.simulateur.robots) % len(palette)]

        self.index_robot_selectionne = len(self.simulateur.robots)
        self.robot_en_attente = { "programme": programme,"couleur": couleur,"energie": 
                                 int(self.energie_par_defaut.get()),"portee": int(self.distance_reperage.get()),
                                "nom": programme.info or f"Robot{self.index_robot_selectionne + 1}",}

        messagebox.showinfo("Placement", "Clique une case libre pour placer le robot.")
        self.journaliser("Clique sur la grille pour placer le robot.")

    def reinitialiser_robots(self):
        self.simulateur.robots.clear()
        self.simulateur.tour = 0
        self.simulateur.en_cours = False
        self.arene.mines.clear()
        self.animations_en_attente.clear()

        self.index_robot_selectionne = None
        self.robot_en_attente = None
        self.reinitialiser_barre_infos()

        self.dessiner()
        self.journaliser("Robots reinitialises.")

    def lancer(self):
        if not (2 <= len(self.simulateur.robots) <= 6):
            messagebox.showwarning("Robots", "Il faut entre 2 et 6 robots.")
            return
        self.simulateur.en_cours = True
        self.boucle_jeu()

    def mettre_en_pause(self):
        self.simulateur.en_cours = False
        self.journaliser("Pause.")

    def pas_suivant(self):
        #fait avancer la simulation d'un tour
        self.simulateur.en_cours = False
        self.executer_pas_et_rafraichir()

    def boucle_jeu(self):
        if not self.simulateur.en_cours:
            return

        self.executer_pas_et_rafraichir()

        if len(self.simulateur.robots_vivants()) <= 1:
            self.simulateur.en_cours = False
            gagnants = self.simulateur.robots_vivants()
            if gagnants:
                noms = ", ".join([r.nom for r in gagnants])
                self.journaliser(f"Victoire : {noms} (tour {self.simulateur.tour})")
                messagebox.showinfo("Fin de partie", f"Gagnant : {noms}")
            else:
                self.journaliser(f"Tous detruits. Match nul (tour {self.simulateur.tour}).")
                messagebox.showinfo("Fin de partie", "Tous detruits. Match nul.")
            return

        self.after(self.vitesse_ms.get(), self.boucle_jeu)

    def executer_pas_et_rafraichir(self):
        self.simulateur.pas()
        self.dessiner()
        self.jouer_animations()

        vivants = [(r.nom, r.energie) for r in self.simulateur.robots_vivants()]
        texte = " | ".join([f"{nom}:{energie}" for nom, energie in vivants])
        self.journaliser(f"Tour {self.simulateur.tour} — {texte}")


    def afficher_aide(self):
        messagebox.showinfo(
            "Aide",
            "Bienvenue dans RoboWars !\n\n"
            "Utilisation :\n"
            " - Charger un fichier d'obstacles\n"
            " - Ajouter 2 à 6 robots (fichiers .rbt)\n"
            " - Placer chaque robot dans l'arène en cliquant sur une case libre\n"
            " - Paramétrer énergie, distance de repérage, vitesse\n"
            " - Lancer ▶, mettre en pause ⏸ ou avancer ⟲ pas à pas\n\n"
            "Chaque robot suit son Program .rbt.\n"
            "Le dernier robot en vie est vainqueur."
        )

    # DESSIN
    def dessiner(self):
        self.canvas.delete("all")

        # grille + obstacles
        for y in range(GRID_H):
            for x in range(GRID_W):
                px = MARGE + x * CASE
                py = MARGE + y * CASE
                couleur = "#9e9e9e" if self.arene.obstacles[y][x] else "white"
                self.canvas.create_rectangle(
                    px, py, px + CASE, py + CASE, outline="#e0e0e0", fill=couleur
                )

        # mines 
        for (mx, my), mine in self.arene.mines.items():
            px = MARGE + mx * CASE
            py = MARGE + my * CASE
            self.canvas.create_oval(px + 8,py + 8,px + CASE - 8,py + CASE - 8,outline="#333",fill=mine.couleur,)

        #Robot
        for r in self.simulateur.robots:
            px = MARGE + r.x * CASE
            py = MARGE + r.y * CASE

            if (not r.vivant) or r.energie <= 0:
                contour, remplissage = "#555", "#bdbdbd"
            else:
                contour, remplissage = "#212121", r.couleur

            self.canvas.create_rectangle(px + 4,py + 4,px + CASE - 4,py + CASE - 4,outline=contour,width=2,fill=remplissage,)

            #effet invisibilitè
            if r.invisible > 0 and r.vivant and r.energie > 0:
                self.canvas.create_rectangle(px + 1,py + 1,px + CASE - 1,py + CASE - 1,outline=remplissage,width=2,)

            # barre d'énergie
            ratio = max(0, r.energie) / ENERGIE_MAX
            largeur = int((CASE - 8) * ratio)
            self.canvas.create_rectangle(px + 4,py + CASE - 6,px + 4 + largeur,py + CASE - 3,outline="",fill="#4caf50",)

        self.dessiner_infos_robots()
