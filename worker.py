import argparse
import multiprocessing
import os
import socket
import threading
import time

import tasks
from commun import HOTE, PORT, HEARTBEAT_INTERVALLE, envoyer, recevoir


def main():
    lecteur = argparse.ArgumentParser()
    lecteur.add_argument("--id", default=f"worker-{os.getpid()}")
    lecteur.add_argument("--crash-apres", type=int)
    lecteur.add_argument("--gel-apres", type=int)
    args = lecteur.parse_args()

    pool = multiprocessing.Pool(1)                       
    sock = socket.create_connection((HOTE, PORT))
    verrou = threading.Lock()
    muet = threading.Event()                            

    def envoyer_protege(msg):
        if muet.is_set():
            return
        with verrou:
            envoyer(sock, msg)

    def boucle_heartbeat():
        while True:
            time.sleep(HEARTBEAT_INTERVALLE)
            try:
                envoyer_protege({"type": "HEARTBEAT"})
            except OSError:
                return

    def calcul_termine(resultat):                       
        task_id, ok, contenu = resultat
        try:
            envoyer_protege({"type": "RESULT", "task_id": task_id, "ok": ok, "result": contenu})
        except OSError:
            pass

    envoyer_protege({"type": "REGISTER", "worker_id": args.id})
    threading.Thread(target=boucle_heartbeat, daemon=True).start()
    print(f"[{args.id}] connecté au Master", flush=True)

    recues = 0
    try:
        while True:
            msg = recevoir(sock)
            if msg["type"] != "TASK":
                continue
            recues += 1
            if args.crash_apres and recues >= args.crash_apres:
                print(f"[{args.id}] *** PANNE SIMULÉE ***", flush=True)
                pool.terminate()
                os._exit(1)
            if args.gel_apres and recues >= args.gel_apres:
                print(f"[{args.id}] *** GEL SIMULÉ ***", flush=True)
                muet.set()
            print(f"[{args.id}] tâche {msg['task_id']} ({msg['task_type']})", flush=True)
            pool.apply_async(tasks.executer, (msg["task_id"], msg["task_type"], msg["parameters"]),
                             callback=calcul_termine)
    except (ConnectionError, KeyboardInterrupt):
        print(f"[{args.id}] arrêt", flush=True)
    finally:
        pool.terminate()


if __name__ == "__main__":       
    main()
