class Programme:
    """
    Cette classe lit et gere le programme d un robot
    charge la description, l instruction de secours,
    """

    def __init__(self, chemin: str):

        lignes = open(chemin, "r", encoding="utf-8").read().splitlines()

        if not lignes or not lignes[0].startswith(";"):
            raise ValueError("La premiere ligne doit commencer par ';'")
        if len(lignes) < 7:
            raise ValueError("Programme trop court.")
        
        # information du robot
        self.info = lignes[0][1:].strip()

        # instruction de secours
        self.secours = lignes[1].strip()

        # instructions principales
        self.instructions = []

        for ligne in lignes[2:]:
            ligne = ligne.strip()
            if ligne != "":
                self.instructions.append(ligne)

        if not (5 <= len(self.instructions) <= 20):
            raise ValueError("Le programme doit contenir entre 5 et 20 instructions.")

        for instr in [self.secours] + self.instructions:
            self.verifier_instruction(instr)

        self.pointeur = 0

    @classmethod
    def depuis_lignes(cls, lignes):
        obj = cls.__new__(cls)

        if not lignes or not lignes[0].startswith(";"):
            raise ValueError("La premiere ligne doit commencer par ';'")

        obj.info = lignes[0][1:].strip()

        if len(lignes) < 7:
            raise ValueError("Programme trop court.")

        obj.secours = lignes[1].strip()
        obj.instructions = [l.strip() for l in lignes[2:] if l.strip()]

        if not (5 <= len(obj.instructions) <= 20):
            raise ValueError("Le programme doit contenir entre 5 et 20 instructions.")

        # vérifier
        for instr in [obj.secours] + obj.instructions:
            obj.verifier_instruction(instr)

        obj.pointeur = 0
        return obj


    def verifier_instruction(self, instruction:str):
        elements = instruction.split()
        code = elements[0]

        if code not in {"DD", "AL", "MI", "IN", "PS", "FT", "TH", "TV", "TT"}:
            raise ValueError(f"instruction inconnue : {code}")

        if code in {"DD", "AL"} and len(elements) != 2:
            raise ValueError(f"{code} doit avoir une direction (H/B/G/D)")

        if code == "TT" and len(elements) != 3:
            raise ValueError("TT doit avoir deux instructions simples comme : TT MI PS")

   
    def instruction_suivante(self):
        instruction = self.instructions[self.pointeur]
        self.pointeur = (self.pointeur + 1) % len(self.instructions)
        return instruction

 
    def remplacer_par_secours(self):
        self.instructions[self.pointeur] = self.secours


