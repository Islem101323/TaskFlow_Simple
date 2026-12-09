import socket
import sys
import time

from commun import HOTE, PORT, envoyer, recevoir


def requete(msg):
    with socket.create_connection((HOTE, PORT), timeout=10) as sock:
        envoyer(sock, msg)
        return recevoir(sock)


def soumettre(task_type, parametres):
    reponse = requete({"type": "SUBMIT", "task_type": task_type, "parameters": parametres})
    if reponse["type"] == "ERROR":
        raise ValueError(reponse["error"])
    return reponse["task_id"]


def etat():
    return requete({"type": "STATUS"})


def attendre_fin(timeout=120):
    limite = time.time() + timeout
    while time.time() < limite:
        if all(t["statut"] in ("terminee", "echouee") for t in etat()["taches"]):
            return True
        time.sleep(0.2)
    return False


def soumettre_lot(nombre, debut=1_000_000, taille=100_000):
    return [soumettre("premiers", {"debut": debut + i * taille, "fin": debut + (i + 1) * taille - 1})
            for i in range(nombre)]


if __name__ == "__main__":
    if sys.argv[1:2] == ["lot"]:
        debut = time.time()
        soumettre_lot(int(sys.argv[2]))
        attendre_fin()
        print(f"terminé en {time.time() - debut:.2f} s")
    for t in etat()["taches"]:
        print(t["id"], t["statut"], t["worker"], "tentatives:", t["tentatives"], t["resultat"])
