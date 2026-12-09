import asyncio
import time
import uuid
from collections import deque

import db
import tasks
from commun import (HOTE, PORT, HEARTBEAT_TIMEOUT, MAX_TENTATIVES,
                    envoyer_async, recevoir_async)

taches = {}              
file_attente = deque()   
workers = {}             


def creer_tache(task_type, parametres):
    tasks.valider(task_type, parametres)                 
    tache = {"id": uuid.uuid4().hex[:8], "type": task_type, "parametres": parametres,
             "statut": "en_attente", "worker": None, "tentatives": 0, "resultat": None}
    taches[tache["id"]] = tache
    file_attente.append(tache["id"])
    db.sauver_tache(tache)
    return tache["id"]


async def distribuer():
    for worker_id in sorted(workers):
        if not file_attente:
            return
        worker = workers[worker_id]
        if worker["taches"]:
            continue
        tache = taches[file_attente.popleft()]
        tache.update(statut="en_cours", worker=worker_id, tentatives=tache["tentatives"] + 1)
        worker["taches"].add(tache["id"])
        db.sauver_tache(tache)
        try:
            await envoyer_async(worker["writer"], {"type": "TASK", "task_id": tache["id"],
                                                   "task_type": tache["type"],
                                                   "parameters": tache["parametres"]})
        except ConnectionError:
            await perdre_worker(worker_id)


def enregistrer_resultat(worker, msg):
    tache = taches.get(msg["task_id"])
    worker["taches"].discard(msg["task_id"])
    if tache is None or tache["statut"] in ("terminee", "echouee"):
        return                                           
    if tache["statut"] == "en_attente":                 
        file_attente.remove(tache["id"])
    tache["statut"] = "terminee" if msg["ok"] else "echouee"
    tache["resultat"] = msg["result"]
    db.sauver_tache(tache)


async def perdre_worker(worker_id):
    worker = workers.pop(worker_id, None)
    if worker is None:
        return                                         
    print(f"[master] {worker_id} perdu ; tâches à refaire : {sorted(worker['taches'])}", flush=True)
    for task_id in worker["taches"]:
        tache = taches[task_id]
        if tache["tentatives"] < MAX_TENTATIVES:
            tache.update(statut="en_attente", worker=None)
            file_attente.appendleft(task_id)             
        else:
            tache["statut"] = "echouee"
        db.sauver_tache(tache)
    worker["writer"].close()
    await distribuer()


async def surveiller():
    while True:
        await asyncio.sleep(0.5)
        for worker_id, worker in list(workers.items()):
            if time.time() - worker["dernier_message"] > HEARTBEAT_TIMEOUT:
                await perdre_worker(worker_id)
        await distribuer()


async def gerer_connexion(reader, writer):
    try:
        msg = await recevoir_async(reader)
        if msg["type"] == "REGISTER":
            await session_worker(msg["worker_id"], reader, writer)
        else:
            await envoyer_async(writer, repondre_au_client(msg))
            await distribuer()
    except ConnectionError:
        pass
    finally:
        writer.close()


async def session_worker(worker_id, reader, writer):
    worker = {"writer": writer, "dernier_message": time.time(), "taches": set()}
    workers[worker_id] = worker
    print(f"[master] {worker_id} connecté", flush=True)
    await distribuer()
    try:
        while True:
            msg = await recevoir_async(reader)
            worker["dernier_message"] = time.time()      
            if msg["type"] == "RESULT":
                enregistrer_resultat(worker, msg)
                await distribuer()
    except ConnectionError:
        pass
    finally:
        if workers.get(worker_id) is worker:             
            await perdre_worker(worker_id)


def repondre_au_client(msg):
    if msg["type"] == "SUBMIT":
        try:
            return {"type": "OK", "task_id": creer_tache(msg["task_type"], msg["parameters"])}
        except ValueError as erreur:
            return {"type": "ERROR", "error": str(erreur)}
    if msg["type"] == "STATUS":
        return {"type": "OK", "taches": list(taches.values()),
                "workers": {wid: {"taches": sorted(w["taches"]),
                                  "silence": round(time.time() - w["dernier_message"], 1)}
                            for wid, w in workers.items()}}
    return {"type": "ERROR", "error": "requête inconnue"}


async def main():
    db.initialiser()
    serveur = await asyncio.start_server(gerer_connexion, HOTE, PORT)
    asyncio.create_task(surveiller())
    print(f"[master] en écoute sur {HOTE}:{PORT}", flush=True)
    async with serveur:
        await serveur.serve_forever()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n[master] arrêt")
