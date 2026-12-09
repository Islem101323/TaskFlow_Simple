import os
import socket
import subprocess   
import sys
import tempfile     
import time
import unittest     


def port_libre():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))        
        return s.getsockname()[1]


class Plateforme:

    def __init__(self, options_workers):
        self.port = port_libre()
        self.env = dict(os.environ, TASKFLOW_PORT=str(self.port),
                        TASKFLOW_BASE=os.path.join(tempfile.mkdtemp(), "test.db"))
        self.processus = [self._lancer(["master.py"])]          
        time.sleep(1)                                           
        for i, options in enumerate(options_workers):           
            self.processus.append(self._lancer(["worker.py", "--id", f"worker-{i + 1}", *options]))
        import client
        client.PORT = self.port                               
        self.client = client
        self.attendre_workers(len(options_workers))

    def _lancer(self, arguments):
        return subprocess.Popen([sys.executable, "-u", *arguments], env=self.env,
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                start_new_session=(os.name != "nt"))

    def attendre_workers(self, nombre):
        limite = time.time() + 10
        while len(self.client.etat()["workers"]) < nombre and time.time() < limite:
            time.sleep(0.1)

    def arreter(self):
        for p in self.processus:
            if os.name == "nt":
                subprocess.run(["taskkill", "/PID", str(p.pid), "/T", "/F"],
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            else:
                import signal
                try:
                    os.killpg(p.pid, signal.SIGKILL)            
                except ProcessLookupError:                      
                    pass
            p.wait()


class TestTaskFlow(unittest.TestCase):
    def lancer(self, options_workers):
        plateforme = Plateforme(options_workers)
        self.addCleanup(plateforme.arreter)      
        return plateforme.client

    def test_calcul_et_distribution(self):
        client = self.lancer([[], []])                                   
        ids = [client.soumettre("premiers", {"debut": 1, "fin": 100})]    
        ids += client.soumettre_lot(6, taille=20_000)                   
        self.assertTrue(client.attendre_fin(30))                         
        taches = {t["id"]: t for t in client.etat()["taches"]}
        self.assertEqual(taches[ids[0]]["resultat"], {"nombre": 25})    
        self.assertTrue(all(t["statut"] == "terminee" for t in taches.values()))
        # les DEUX workers ont reçu du travail : la répartition fonctionne
        self.assertEqual({t["worker"] for t in taches.values()}, {"worker-1", "worker-2"})

    def test_validation(self):
        client = self.lancer([[]])
        with self.assertRaises(ValueError):                              
            client.soumettre("premiers", {"debut": 10, "fin": 5})
        with self.assertRaises(ValueError):                            
            client.soumettre("inconnu", {})

    def verifier_reprise(self, option):
        client = self.lancer([option, []])
        client.soumettre_lot(6, taille=20_000)
        self.assertTrue(client.attendre_fin(40))
        taches = client.etat()["taches"]
        self.assertTrue(all(t["statut"] == "terminee" for t in taches))  
        self.assertTrue(any(t["tentatives"] == 2 for t in taches), "aucune tâche n'a été reprise")

    def test_panne_brutale(self):
        self.verifier_reprise(["--crash-apres", "1"])    

    def test_worker_gele_detecte_par_heartbeat(self):
        self.verifier_reprise(["--gel-apres", "1"])      


if __name__ == "__main__":
    unittest.main()
