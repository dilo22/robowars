
from dataclasses import dataclass

@dataclass
class Mine:
    """
    Cette classe represente une mine dans le jeu.
    une mine est posee sur une case de la grille et memorise sa position
    """
    x : int
    y: int
    mid: int 
    couleur : str
