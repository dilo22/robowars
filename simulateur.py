import random
from constants import COUT_ENERGIE, DOMMAGE
from directions import DIRECTIONS
from arene import Arene
from mine import Mine
from robot import Robot


class Simulateur:
    """
    gère le deroulement du jeu tour par tour.
    demande à chaque robot quoi faire,
    gère les dégats, les mines et la mort des robots.
    """

    def __init__(self, arene: Arene):
        self.arene = arene
        self.robots = []
        self.tour = 0
        self.en_cours = False
        self.logger = None

    # GESTION DES ROBOTS
    def ajouter_robot(self, robot):
        # vérifie qu'on ne place pas un robot sur un obstacle, hors grille
        # ou sur un autre robot
        if not self.arene.est_libre(robot.x, robot.y):
            raise ValueError("Position robot non libre.")
        for r in self.robots:
            if (r.x, r.y) == (robot.x, robot.y):
                raise ValueError("Deux robots sur la meme case.")
        self.robots.append(robot)

    def robots_vivants(self):
        vivants = []
        for r in self.robots:
            if r.vivant and r.energie > 0:
                vivants.append(r)
        return vivants

    def robot_a(self, x, y):
        # retourne le robot à x,y
        for r in self.robots_vivants():
            if r.x == x and r.y == y:
                return r
        return None

    def ennemi_proche_visible(self, robot):
        ennemis = []
        for r in self.robots_vivants():
            if r.rid != robot.rid and r.est_visible_par(robot):
                ennemis.append(r)

        if not ennemis:
            return None

        ennemi_plus_proche = ennemis[0]
        for r in ennemis[1:]:
            if robot.distance_a(r) < robot.distance_a(ennemi_plus_proche):
                ennemi_plus_proche = r

        return ennemi_plus_proche

    # les REGLES 
    def interdit_pour_robot(self, r, x, y) :
        # obstacle ou hors grille
        if not self.arene.est_libre(x, y):
            return True
        # un autre robot
        if self.robot_a(x, y):
            return True
        # sa propre mine
        if (x, y) in self.arene.mines and self.arene.mines[(x, y)].mid == r.rid:
            return True
        return False

    # MOTEUR PRINCIPAL
    def pas(self):
        self.tour += 1

        # decrement invisibilite
        for r in self.robots_vivants():
            if r.invisible > 0:
                r.invisible -= 1

        # on collecte toutes les actions avant de les exécuter
        actions = []
        for r in self.robots_vivants():
            action, cout = self.resoudre_instruction(r)
            actions.append((r, action, cout))

        for r, action, cout in actions:
            if not r.vivant or r.energie <= 0:
                continue
            r.energie -= cout
            if r.energie <= 0:
                r.vivant = False
                continue

            if action:
                action()

        self.gerer_mines()

    # ACTIONS
    def deplacer_cardinal(self, r, dx, dy):
        nx, ny = r.x + dx, r.y + dy
        # si bloqué reste sur place
        if not self.interdit_pour_robot(r, nx, ny):
            r.x, r.y = nx, ny
            return True

        return False

    def deplacer_diagonal(self, r, cible, fuite = False):
        # déplacement vers ou loin de la cible si bloqué tente un mouvement aleatoire
        sx = 0 if r.x == cible.x else (1 if cible.x > r.x else -1)
        sy = 0 if r.y == cible.y else (1 if cible.y > r.y else -1)

        if fuite:
            sx, sy = -sx, -sy

        priorites = [ (sx, sy), (sx, 0) , (0, sy)]
        for dx, dy in priorites:
            if dx == 0 and dy == 0:
                continue
            nx, ny = r.x + dx, r.y + dy
            if not self.interdit_pour_robot(r, nx, ny):

                r.x, r.y = nx, ny
                return True

        # anti-blocage

        directions = [(1, 0), (-1, 0), (0, 1), (0, -1)]
        random.shuffle(directions)
        for dx, dy in directions:
            nx, ny = r.x + dx, r.y + dy

            if not self.interdit_pour_robot(r, nx, ny):
                r.x, r.y = nx, ny

                return True

        return False

    def poser_mine(self, r):
        # pose une mine sur une case voisine
        directions = list(DIRECTIONS.values())
        #on melange la liste
        random.shuffle(directions)

        for dx, dy in directions:
            nx, ny = r.x + dx, r.y + dy
            if self.arene.est_libre(nx, ny) and not self.robot_a(nx, ny):
                self.arene.poser_mine(Mine(nx, ny, r.rid, r.couleur))
                self.debug(f"[ Tour {self.tour}] {r.nom} pose une mine en ({nx},{ny})")
                return

    def tirer_ligne(self, r, axe):
        directions = [(-1, 0), (1, 0)] if axe == "H" else [(0, -1), (0, 1)]
        dx, dy = random.choice(directions)
        x, y = r.x + dx, r.y + dy

        while self.arene.dans_limites(x, y):
            if self.arene.obstacles[y][x]:
                return

            # mine rencontr on detruit 
            if (x, y) in self.arene.mines:
                mine = self.arene.mines[(x, y)]
                if mine.mid != r.rid:
                    self.debug(f"[Tour {self.tour}] {r.nom} detruit une mine en ({x},{y})")
                    self.arene.enlever_mine_a(x, y)
                return

            # robot touche
            cible = self.robot_a(x, y)
            if cible and cible.rid != r.rid:
                self.debug(f"ANIM_SHOT {r.x} {r.y} {x} {y}")

                cible.energie -= DOMMAGE["SHOT_HIT"]
                if cible.energie <= 0:
                    cible.vivant = False
                return

            x += dx
            y += dy

    # MINES
    def gerer_mines(self):
        """
        verifie si un robot est sur une mine ennemie :
        """
        a_supprimer = []

        for (x, y), mine in list(self.arene.mines.items()):
            r = self.robot_a(x, y)
            if r and r.rid != mine.mid:
                self.debug(f"[Tour {self.tour}] {r.nom} marche sur une mine")
                r.energie -= DOMMAGE["MINE_HIT"]
                if r.energie <= 0:
                    r.vivant = False

                r.programme.remplacer_par_secours()
                a_supprimer.append((x, y))

        for pos in a_supprimer:
            self.arene.enlever_mine_a(*pos)


    # INSTRUCTIONS
    def resoudre_instruction(self, r):
        instruction = r.programme.instruction_suivante().split()
        code = instruction[0]

        if code == "DD":
            #deplacement choisi
            dx, dy = DIRECTIONS[instruction[1]]
            return lambda: self.deplacer_cardinal(r, dx, dy),  COUT_ENERGIE["DD"]

        if code == "AL":
            #deplcaement aleatoire
            dx, dy = DIRECTIONS[instruction[1]]
            return lambda: self.deplacer_cardinal(r, dx, dy), COUT_ENERGIE["AL"]

        if code == "MI":
            #poser mine
            return lambda: self.poser_mine(r ), COUT_ENERGIE["MI"]

        if code == "IN":
            #invisible
            return lambda: setattr(r, "invisible", 1), COUT_ENERGIE["IN"]

        if code == "PS":
            #poursuite
            return lambda: (self.ennemi_proche_visible(r)  and
                            self.deplacer_diagonal(r, self.ennemi_proche_visible(r))), COUT_ENERGIE["PS"]

        if code == "FT":
            #fuite
            return lambda: (self.ennemi_proche_visible(r) and
                            self.deplacer_diagonal(r, self.ennemi_proche_visible(r), fuite=True)), COUT_ENERGIE["FT"]

        if code == "TH":
            #tir horizontal
            return lambda: self.tirer_ligne(r, "H"), COUT_ENERGIE["TH"]

        if code == "TV":
            #tir verticale
            return lambda: self.tirer_ligne(r, "V"), COUT_ENERGIE["TV"]

        if code == "TT":
            #test de proximité
            instr_si, instr_sinon = instruction[1], instruction[2]
            cible = self.ennemi_proche_visible(r)
            condition = cible and r.distance_a(cible) <= r.portee

            action_code = instr_si if condition else instr_sinon
            action_func, cout = self.resoudre_instruction_simple(r, action_code)
            return action_func, COUT_ENERGIE["TT"] + cout

        return lambda: None, 0

    def resoudre_instruction_simple(self, r, code):
        if code == "MI":
            return lambda: self.poser_mine(r), COUT_ENERGIE["MI"]

        if code == "IN":
            return lambda: setattr(r, "invisible", 1), COUT_ENERGIE["IN"]
        
        if code == "AL":
            def action_al():
                dirs = list(DIRECTIONS.values())
                random.shuffle(dirs)
                for dx, dy in dirs:
                    if self.deplacer_cardinal(r, dx, dy):
                        break
            return action_al, COUT_ENERGIE["AL"]

        if code == "PS":
            return lambda: (self.ennemi_proche_visible(r) and
                            self.deplacer_diagonal(r, self.ennemi_proche_visible(r))), COUT_ENERGIE["PS"]

        if code == "FT":
            return lambda: (self.ennemi_proche_visible(r) and self.deplacer_diagonal
                            (r, self.ennemi_proche_visible(r), fuite=True)), COUT_ENERGIE["FT"]

        if code == "TH":
            return lambda: self.tirer_ligne(r, "H"), COUT_ENERGIE["TH"]

        if code == "TV":
            return lambda: self.tirer_ligne(r, "V"), COUT_ENERGIE["TV"]

        return lambda: None, 0

    # DEBUG
    def debug(self, message):
        if self.logger:
            self.logger(message)
        else:
            print(message)
