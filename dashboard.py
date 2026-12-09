import streamlit as st

import client

st.set_page_config(page_title="TaskFlow", layout="wide")
st.title("TaskFlow")

colonne1, colonne2 = st.columns(2)
with colonne1:
    st.subheader("Une tâche")
    type_tache = st.selectbox("Type", ["premiers", "matrice"])
    if type_tache == "premiers":
        parametres = {"debut": st.number_input("début", value=1, step=1),
                      "fin": st.number_input("fin", value=200000, step=1)}
    else:
        parametres = {"n": st.number_input("n (taille de la matrice)", value=100, step=1)}
    if st.button("Soumettre"):
        try:
            st.success("Tâche créée : " + client.soumettre(type_tache, {k: int(v) for k, v in parametres.items()}))
        except ValueError as erreur:
            st.error(str(erreur))
with colonne2:
    st.subheader("Un lot")
    nombre = st.number_input("Nombre de tâches (nombres premiers)", 1, 500, 20)
    if st.button("Soumettre le lot"):
        client.soumettre_lot(int(nombre))
        st.success(f"{int(nombre)} tâches soumises")


@st.fragment(run_every=2)
def suivi():
    donnees = client.etat()
    taches = donnees["taches"]
    colonnes = st.columns(4)
    for colonne, statut in zip(colonnes, ["en_attente", "en_cours", "terminee", "echouee"]):
        colonne.metric(statut, sum(1 for t in taches if t["statut"] == statut))
    st.subheader("Workers connectés")
    st.dataframe([{"worker": w, "tâches en cours": ", ".join(i["taches"]), "silence (s)": i["silence"]}
                  for w, i in donnees["workers"].items()], width="stretch")
    st.subheader("Tâches")
    st.dataframe([{"id": t["id"], "type": t["type"], "statut": t["statut"], "worker": t["worker"],
                   "tentatives": t["tentatives"], "résultat": str(t["resultat"] or "")}
                  for t in reversed(taches)], width="stretch")


suivi()
