import random
from constants import GRID_W, GRID_H, MAX_OBSTACLE_RATIO
from mine import Mine


class Arene:
    """
    Cette classe represente l'arene du jeu.
    Elle correspond a la grille 20x30.
    contient les obstacles et les mines.
    Elle ne gere pas les robots ni le jeu,
    seulement le terrain.
    """
    def __init__(self):
        self.largeur = GRID_W
        self.hauteur = GRID_H
        self.obstacles = []
        for _ in range(self.hauteur):
            self.obstacles.append([False] * self.largeur)

        self.mines = {}

    #Test de grille
    def dans_limites(self, x, y):
        return 0 <= x < self.largeur and 0 <= y < self.hauteur

    def est_bloquee(self, x, y):
        return (not self.dans_limites(x, y)) or self.obstacles[y][x]

    def est_libre(self, x, y):
        return self.dans_limites(x, y) and (not self.obstacles[y][x])
    # obstacles
    def charger_fichier_obstacles(self, chemin):
        lignes = open(chemin, "r", encoding="utf-8").read().splitlines()

        if len(lignes) != self.hauteur:
            raise ValueError(f"Le fichier doit contenir {self.hauteur} lignes.")

        nb_obstacles = 0
        for y, ligne in enumerate(lignes):
            if len(ligne) != self.largeur:
                raise ValueError(f"Ligne {y+1} doit avoir {self.largeur} caracteres.")
            for x, ch in enumerate(ligne):
                est_obs = (ch == "#")
                self.obstacles[y][x] = est_obs
                if est_obs:
                    nb_obstacles += 1

        if nb_obstacles > MAX_OBSTACLE_RATIO * self.largeur * self.hauteur:
            raise ValueError("Plus de 20% d'obstacles.")

    # Mines
    def poser_mine(self, mine):
        if (mine.x, mine.y) in self.mines:
            return False
        if not self.est_libre(mine.x, mine.y):
            return False
        self.mines[(mine.x, mine.y)] = mine
        return True

    def enlever_mine_a(self, x, y):
        self.mines.pop((x, y), None)

    # Generation aleatoire
    def a_voisin_direct_obstacle(self, x, y):
        for dx, dy in [(1,0), (-1,0), (0,1), (0,-1)]:
            nx, ny = x + dx, y + dy
            if self.dans_limites(nx, ny) and self.obstacles[ny][nx]:
                return True
        return False


    def a_voisin_diagonal_obstacle(self, x, y):
        for dx, dy in [(1,1), (1,-1), (-1,1), (-1,-1)]:
            nx, ny = x + dx, y + dy
            if self.dans_limites(nx, ny) and self.obstacles[ny][nx]:
                return True
        return False


    def verifier_contrainte_voisins(self):
    
        for y in range(self.hauteur):

            for x in range(self.largeur):
                if self.obstacles[y][x]:

                    voisin_direct = self.a_voisin_direct_obstacle(x, y)
                    voisin_diagonal = self.a_voisin_diagonal_obstacle(x, y)
                    if (not voisin_direct) and voisin_diagonal:
                        return False
        return True
    def corriger_voisins_diagonaux(self):
        a_supprimer = []

        for y in range(self.hauteur):
            for x in range(self.largeur):
                if self.obstacles[y][x]:

                    direct = self.a_voisin_direct_obstacle(x, y)
                    diagonal = self.a_voisin_diagonal_obstacle(x, y)

                    if (not direct) and diagonal:
                        a_supprimer.append((x, y))

        for x, y in a_supprimer:
            self.obstacles[y][x] = False


    def generer_obstacles_aleatoires(self, densite=0.15, essais_max=5000):

        densite_max = min(densite, MAX_OBSTACLE_RATIO)

        total_cases = self.largeur * self.hauteur
        nb_voulu = int(total_cases * densite_max)

        # reset
        self.obstacles = []

        for y in range(self.hauteur):
            ligne = []

            for x in range(self.largeur):
                ligne.append(False)
            self.obstacles.append(ligne)


        positions = [(x, y) for y in range(self.hauteur) for x in range(self.largeur)]
        random.shuffle(positions)

        nb_places = 0
        essais = 0

        while nb_places < nb_voulu and essais < essais_max and positions:
            essais += 1
            x, y = positions.pop()

            if self.obstacles[y][x]:
                continue

            if self.peut_placer_obstacle(x, y):
                self.obstacles[y][x] = True
                nb_places += 1
        self.corriger_voisins_diagonaux()



    def peut_placer_obstacle(self, x, y):
        # voisins directs
        direct = []
        for dx, dy in [(1,0), (-1,0), (0,1), (0,-1)]:
            nx, ny = x + dx, y + dy
            if self.dans_limites(nx, ny) and self.obstacles[ny][nx]:
                direct.append((nx, ny))

        # voisins diagonaux
        diagonal = []
        for dx, dy in [(1,1), (1,-1), (-1,1), (-1,-1)]:
            nx, ny = x + dx, y + dy
            if self.dans_limites(nx, ny) and self.obstacles[ny][nx]:
                diagonal.append((nx, ny))

        # Cas interdit si : on cree un obstacle qui a des diagonaux mais aucun direct
        if (not direct) and diagonal:
            return False

        for (dx, dy) in diagonal:
            if (not self.a_voisin_direct_obstacle(dx, dy)):
                return False

        return True
