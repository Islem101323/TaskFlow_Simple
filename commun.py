import asyncio
import json
import os

HOTE = "127.0.0.1"
PORT = int(os.environ.get("TASKFLOW_PORT", 9000))
HEARTBEAT_INTERVALLE = 1    
HEARTBEAT_TIMEOUT = 4       
MAX_TENTATIVES = 3          


def _encoder(msg):
    donnees = json.dumps(msg).encode("utf-8")
    return len(donnees).to_bytes(4, "big") + donnees


def envoyer(sock, msg):
    sock.sendall(_encoder(msg))


def _lire_n_octets(sock, n):
    donnees = b""
    while len(donnees) < n:                      
        morceau = sock.recv(n - len(donnees))
        if not morceau:
            raise ConnectionError("connexion fermée")
        donnees += morceau
    return donnees


def recevoir(sock):
    taille = int.from_bytes(_lire_n_octets(sock, 4), "big")
    return json.loads(_lire_n_octets(sock, taille))


async def envoyer_async(writer, msg):
    writer.write(_encoder(msg))
    await writer.drain()


async def recevoir_async(reader):
    try:
        taille = int.from_bytes(await reader.readexactly(4), "big")
        return json.loads(await reader.readexactly(taille))
    except asyncio.IncompleteReadError:
        raise ConnectionError("connexion fermée")
