import random

def premiers(p):
    nombre = 0
    for n in range(p["debut"], p["fin"] + 1):
        if n >= 2 and all(n % d != 0 for d in range(2, int(n ** 0.5) + 1)):
            nombre += 1
    return {"nombre": nombre}


def matrice(p):
    n = p["n"]
    hasard = random.Random(1)
    a = [[hasard.randint(0, 9) for _ in range(n)] for _ in range(n)]
    b = [[hasard.randint(0, 9) for _ in range(n)] for _ in range(n)]
    trace = sum(sum(a[i][k] * b[k][i] for k in range(n)) for i in range(n))
    return {"n": n, "trace": trace}


CALCULS = {"premiers": premiers, "matrice": matrice}


def valider(task_type, p):
    if task_type == "premiers":
        ok = isinstance(p.get("debut"), int) and isinstance(p.get("fin"), int) \
             and 1 <= p["debut"] <= p["fin"] <= p["debut"] + 2_000_000
    elif task_type == "matrice":
        ok = isinstance(p.get("n"), int) and 1 <= p["n"] <= 200
    else:
        raise ValueError(f"type de tâche inconnu : {task_type}")
    if not ok:
        raise ValueError(f"paramètres invalides pour {task_type}")


def executer(task_id, task_type, p):
    try:
        return task_id, True, CALCULS[task_type](p)
    except Exception as erreur:
        return task_id, False, str(erreur)
