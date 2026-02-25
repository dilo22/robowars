from dataclasses import dataclass
from programme import Programme


@dataclass
class Robot:
    """
    cette classe represente les robots.
    stocke la position sur la grille, l'energie, la couleur, 
    la capacite de detection et le programme.
    """
    rid: int
    nom: str
    x: int
    y: int
    energie: int
    portee: int
    couleur: str
    programme: Programme
    vivant: bool = True
    invisible: int = 0

    def distance_a(self, other):
        return max(abs(self.x - other.x), abs(self.y - other.y))

    def est_visible_par(self, other):
        return self.invisible == 0
