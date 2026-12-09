import json
import os
import sqlite3

connexion = sqlite3.connect(os.environ.get("TASKFLOW_BASE", "taskflow.db"))


def initialiser():
    connexion.execute("DROP TABLE IF EXISTS taches")
    connexion.execute("CREATE TABLE taches (id TEXT PRIMARY KEY, type TEXT, parametres TEXT, "
                      "statut TEXT, worker TEXT, tentatives INTEGER, resultat TEXT)")
    connexion.commit()


def sauver_tache(t):
    connexion.execute("INSERT OR REPLACE INTO taches VALUES (?, ?, ?, ?, ?, ?, ?)",
                      (t["id"], t["type"], json.dumps(t["parametres"]), t["statut"], t["worker"],
                       t["tentatives"], json.dumps(t["resultat"])))
    connexion.commit()
