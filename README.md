# TaskFlow

Plateforme distribuée : un **Master** répartit des calculs entre plusieurs **workers** et survit à la panne d'un worker.

## Lancer (un terminal par ligne, dans ce dossier)

```
python master.py
python worker.py --id worker-1
python worker.py --id worker-2
python client.py lot 20              # 20 tâches ; affiche qui a fait quoi
pip install -r requirements.txt && streamlit run dashboard.py
```

Démo de panne : `python worker.py --id worker-3 --crash-apres 2` (arrêt brutal) ou `--gel-apres 2` (worker muet, détecté par le heartbeat).
Tests : `python -m unittest test_taskflow -v` (Linux/macOS).

## Les fichiers, dans l'ordre où les expliquer

| Fichier            | Rôle                                                | Notion du cours                                           |
| ------------------ | --------------------------------------------------- | --------------------------------------------------------- |
| `commun.py`        | envoyer/recevoir un message JSON (taille + contenu) | sockets TCP                                               |
| `tasks.py`         | les calculs et leur validation                      | —                                                         |
| `master.py`        | file d'attente, distribution, détection de panne    | **asyncio**                                               |
| `worker.py`        | exécute les tâches, envoie le heartbeat             | **threading** (Thread, Lock) + **multiprocessing** (Pool) |
| `client.py`        | soumettre / consulter                               | sockets TCP                                               |
| `db.py`            | historique SQLite                                   | —                                                         |
| `dashboard.py`     | interface Streamlit                                 | —                                                         |
| `test_taskflow.py` | tests avec vraies pannes                            | —                                                         |

## Le scénario à savoir raconter (5 phrases)

1. Un worker se connecte au Master (`REGISTER`) et envoie un `HEARTBEAT` chaque seconde.
2. Le client envoie `SUBMIT` ; le Master **valide**, crée un identifiant, met la tâche en **file d'attente**.
3. `distribuer()` donne la tâche à un worker libre ; le worker la calcule **dans un autre processus** et renvoie `RESULT`.
4. Si un worker se tait plus de 4 s (ou si sa connexion tombe), `perdre_worker()` remet ses tâches **en tête de file** : un autre worker les refait (3 essais maximum, puis `echouee`).
5. Si un résultat arrive deux fois pour une même tâche, le second est **ignoré** : un seul résultat final par tâche.
