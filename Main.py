import sqlite3
from datetime import datetime
import pandas as pd
import streamlit as st

# NOM DE LA BASE DE DONNÉES
FICHIER_BDD = "suivi_trajets_v2.db"


def initialiser_bdd():
    conn = sqlite3.connect(FICHIER_BDD)
    curseur = conn.cursor()
    curseur.execute(
        """
        CREATE TABLE IF NOT EXISTS trajets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            intitule TEXT NOT NULL,
            ville_depart TEXT,
            ville_arrivee TEXT,
            date_debut TEXT,
            heure_debut TEXT,
            date_fin TEXT,
            heure_fin TEXT,
            km_debut REAL,
            km_fin REAL,
            km_parcouru REAL,
            duree TEXT,
            observation TEXT
        )
    """
    )
    conn.commit()
    conn.close()


initialiser_bdd()

st.set_page_config(page_title="Suivi de Trajets Pro", layout="wide")
st.title("🚗 Application de Suivi de Trajets")

LISTE_VILLES = ["Annaba", "Guelma", "Skikda", "El Tarf", "Constantine"]

onglet_saisie, onglet_affichage = st.tabs(
    ["➕ Saisir un trajet", "📊 Historique et Modification"]
)

# --- ONGLET 1 : SAISIE D'UN TRAJET ---
with onglet_saisie:
    st.header("Enregistrer un nouveau déplacement")

    with st.form("form_trajet", clear_on_submit=True):
        intitule = st.text_input(
            "Intitulé du trajet *", placeholder="Ex: Déplacement professionnel"
        )

        col_v1, col_v2 = st.columns(2)
        with col_v1:
            ville_dep = st.selectbox(
                "Ville de départ", options=LISTE_VILLES, index=0
            )
        with col_v2:
            ville_arr = st.selectbox(
                "Ville d'arrivée", options=LISTE_VILLES, index=1
            )

        st.write("---")

        st.subheader("🛫 Informations de Départ")
        col1, col2, col3 = st.columns(3)
        with col1:
            date_deb = st.date_input("Date de début")
        with col2:
            heure_deb = st.time_input("Heure de début", key="h_deb")
        with col3:
            km_deb = st.number_input(
                "Kilométrage au départ", min_value=0.0, step=0.1, value=0.0
            )

        st.subheader("🛬 Informations d'Arrivée")
        col4, col5, col6 = st.columns(3)
        with col4:
            date_fin = st.date_input("Date de fin")
        with col5:
            heure_fin = st.time_input("Heure d'arrivée", key="h_fin")
        with col6:
            km_fin = st.number_input(
                "Kilométrage à l'arrivée", min_value=0.0, step=0.1, value=0.0
            )

        st.write("---")
        st.subheader("📝 Informations complémentaires")
        obs = st.text_area("Observations", placeholder="Détails du trajet...")

        bouton_valider = st.form_submit_button("Enregistrer le trajet")

        if bouton_valider:
            if not intitule:
                st.error("Le champ 'Intitulé' est obligatoire !")
            elif km_fin < km_deb:
                st.error(
                    "Le kilométrage d'arrivée ne peut pas être inférieur au kilométrage de départ !"
                )
            else:
                km_parcouru = km_fin - km_deb
                datetime_deb = datetime.combine(date_deb, heure_deb)
                datetime_fin = datetime.combine(date_fin, heure_fin)

                if datetime_fin < datetime_deb:
                    st.error(
                        "La date et l'heure d'arrivée ne peuvent pas être antérieures au départ !"
                    )
                else:
                    difference = datetime_fin - datetime_deb
                    heures, reste = divmod(difference.seconds, 3600)
                    minutes, _ = divmod(reste, 60)
                    jours = difference.days
                    texte_duree = (
                        f"{jours}j {heures}h {minutes}min"
                    ) if jours > 0 else f"{heures}h {minutes}min"

                    conn = sqlite3.connect(FICHIER_BDD)
                    curseur = conn.cursor()
                    curseur.execute(
                        """
                        INSERT INTO trajets (intitule, ville_depart, ville_arrivee, date_debut, heure_debut, date_fin, heure_fin, km_debut, km_fin, km_parcouru, duree, observation)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                        (
                            intitule,
                            ville_dep,
                            ville_arr,
                            str(date_deb),
                            str(heure_deb)[:5],
                            str(date_fin),
                            str(heure_fin)[:5],
                            km_deb,
                            km_fin,
                            km_parcouru,
                            texte_duree,
                            obs,
                        ),
                    )
                    conn.commit()
                    conn.close()
                    st.success(
                        f"🎉 Trajet enregistré ! Distance : {km_parcouru:.1f} km"
                    )

# --- ONGLET 2 : AFFICHAGE ET MODIFICATION DES TRAJETS ---
with onglet_affichage:
    st.header("Visualisation et modification de l'historique")
    st.caption(
        "💡 Double-cliquez sur une case pour la modifier. Cochez la case à droite pour supprimer une ligne."
    )

    conn = sqlite3.connect(FICHIER_BDD)
    df = pd.read_sql_query("SELECT * FROM trajets", conn)
    conn.close()

    if df.empty:
        st.info("Aucun trajet n'a été enregistré pour le moment.")
    else:
        # Renommer les colonnes de la BDD pour l'affichage
        df.columns = [
            "ID",
            "Intitulé",
            "Départ (Ville)",
            "Arrivée (Ville)",
            "Date Début",
            "Heure Début",
            "Date Fin",
            "Heure Fin",
            "Km Début",
            "Km Fin",
            "Km Parcourus",
            "Durée",
            "Observation",
        ]

        # 1. Utilisation de st.data_editor pour rendre le tableau modifiable et permettre la suppression
        donnees_editees = st.data_editor(
            df,
            use_container_width=True,
            hide_index=True,
            disabled=[
                "ID",
                "Km Parcourus",
                "Durée",
            ],  # Empêche de modifier l'ID et les calculs auto
            num_rows="dynamic",  # Active le bouton pour supprimer des lignes
            key="editeur_trajets",
        )

        # 2. Bouton pour enregistrer les modifications en BDD
        if st.button("💾 Enregistrer les modifications", type="primary"):
            conn = sqlite3.connect(FICHIER_BDD)
            curseur = conn.cursor()

            # Étape A : Détecter les lignes supprimées
            ids_actuels = donnees_editees["ID"].tolist()
            ids_anciens = df["ID"].tolist()
            ids_supprimes = [x for x in ids_anciens if x not in ids_actuels]

            for id_del in ids_supprimes:
                curseur.execute("DELETE FROM trajets WHERE id = ?", (id_del,))

            # Étape B : Mettre à jour les lignes modifiées
            for index, row in donnees_editees.iterrows():
                # Recalculer automatiquement les kilomètres si modifiés
                km_p = row["Km Fin"] - row["Km Début"]

                curseur.execute(
                    """
                    UPDATE trajets 
                    SET intitule=?, ville_depart=?, ville_arrivee=?, date_debut=?, heure_debut=?, date_fin=?, heure_fin=?, km_debut=?, km_fin=?, km_parcouru=?, observation=?
                    WHERE id=?
                """,
                    (
                        row["Intitulé"],
                        row["Départ (Ville)"],
                        row["Arrivée (Ville)"],
                        row["Date Début"],
                        row["Heure Début"],
                        row["Date Fin"],
                        row["Heure Fin"],
                        row["Km Début"],
                        row["Km Fin"],
                        km_p,
                        row["Observation"],
                        row["ID"],
                    ),
                )

            conn.commit()
            conn.close()
            st.success("✅ La base de données a été mise à jour avec succès !")
            st.rerun()

        st.write("---")
        # Statistiques
        total_km = donnees_editees["Km Parcourus"].sum()
        st.metric(
            label="Total Distance Parcourue",
            value=f"{total_km:.1f} km",
            help="Basé sur les données affichées",
        )
