import tkinter as tk
from tkinter import ttk, messagebox
import subprocess
import sys
import os


class MenuJeu(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("RoboWars")
        self.geometry("400x300")

        self.resizable(False, False)

        ttk.Label(self, text="RoboWars", font=("Arial", 20,"bold")).pack(pady=30)
        ttk.Button(self, text="Jouer en local",command=self.lancer_local).pack(fill="x", padx=60, pady=10)
        ttk.Button(self, text= "Jouer en ligne (client)",command=self.lancer_client).pack(fill="x", padx=60, pady=10)
        ttk.Button(self, text="Lancer le serveur",command=self.lancer_serveur).pack(fill="x", padx=60, pady=10)
        ttk.Button(self, text="Quitter Partie",command=self.destroy).pack(fill="x", padx=60, pady=20)

    def lancer_local(self):
        self.destroy()
        from app import ApplicationJeu
        ApplicationJeu().mainloop()

    def lancer_client(self):
        self.destroy()
        from client import ClientApp
        ClientApp().mainloop()

    def lancer_serveur(self):
        try:
            chemin = os.path.join(os.getcwd(), "serveur.py")
            subprocess.Popen( [sys.executable, chemin])
            messagebox.showinfo("Serveur", "Serveur lancé.\nLance maintenant un client.")
        except Exception as e:
            messagebox.showerror("Erreur serveur", str(e))


if __name__ == "__main__":

    MenuJeu().mainloop()
