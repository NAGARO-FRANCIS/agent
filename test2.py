from groq import Groq
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from twilio.rest import client
import json
import os
import schedule
import time

FICHIER = "responsables.json"
# Remplace cette ligne dans ag.py, agent.py et test2.py
client = Groq(api_key="gsk_...")  # ❌

# Par ça
client = Groq(api_key=os.getenv("GROQ_API_KEY"))  # ✅



# Charger les données
if os.path.exists(FICHIER):
    with open(FICHIER, "r", encoding="utf-8") as f:
        responsables = json.load(f)
else:
    responsables = []


def sauvegarder():
    with open(FICHIER, "w", encoding="utf-8") as f:
        json.dump(responsables, f, ensure_ascii=False, indent=4)


def ajouter_responsable():
    nom = input("Nom : ")

    objectif_ev = int(input("Objectif évangélisation : "))
    objectif_vis = int(input("Objectif visites : "))

    responsable = {
        "nom": nom,
        "objectif_ev": objectif_ev,
        "objectif_vis": objectif_vis,
        "realise_ev": 0,
        "realise_vis": 0
    }

    responsables.append(responsable)
    sauvegarder()

    print("Responsable ajouté avec succès.")


def enregistrer_activites():
    nom = input("Nom du responsable : ")

    for r in responsables:
        if r["nom"].lower() == nom.lower():

            r["realise_ev"] = int(
                input("Nombre d'évangélisations réalisées : ")
            )

            r["realise_vis"] = int(
                input("Nombre de visites réalisées : ")
            )

            sauvegarder()

            print("Activités enregistrées.")
            return

    print("Responsable introuvable.")


def generer_rapport():
    print("\n===== RAPPORT =====\n")

    for r in responsables:

        taux_ev = (
            r["realise_ev"] / r["objectif_ev"] * 100
            if r["objectif_ev"] > 0 else 0
        )

        taux_vis = (
            r["realise_vis"] / r["objectif_vis"] * 100
            if r["objectif_vis"] > 0 else 0
        )

        print(f"Responsable : {r['nom']}")

        print(
            f"Évangélisation : "
            f"{r['realise_ev']}/{r['objectif_ev']} "
            f"({taux_ev:.1f}%)"
        )

        print(
            f"Visites : "
            f"{r['realise_vis']}/{r['objectif_vis']} "
            f"({taux_vis:.1f}%)"
        )

        print("-" * 30)


def afficher_retards():
    print("\n===== RESPONSABLES EN RETARD =====\n")

    trouve = False

    for r in responsables:

        if (
            r["realise_ev"] < r["objectif_ev"]
            or
            r["realise_vis"] < r["objectif_vis"]
        ):
            trouve = True

            print(r["nom"])

    if not trouve:
        print("Aucun retard.")

def rapport_ia():
    
    texte = ""

    for r in responsables:

        texte += f"""
Responsable : {r['nom']}
Objectif évangélisation : {r['objectif_ev']}
Réalisé évangélisation : {r['realise_ev']}

Objectif visites : {r['objectif_vis']}
Réalisé visites : {r['realise_vis']}
"""

    prompt = f"""
Analyse les données suivantes et rédige un rapport hebdomadaire
pour une église.

Données :

{texte}

Le rapport doit contenir :
- Résumé général
- Responsables performants
- Responsables en retard
- Recommandations
"""

    response = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[
            {
                "role": "user",
                "content": prompt
            }
        ]
    )

    rapport = response.choices[0].message.content

    print("\n===== RAPPORT IA =====\n")
    print(rapport)

    with open(
        "rapport_semaine.txt",
        "w",
        encoding="utf-8"
    ) as f:
        f.write(rapport)       
    
def generer_pdf_rapport():
    
    c = canvas.Canvas("rapport_eglise.pdf", pagesize=letter)
    y = 750

    c.setFont("Helvetica-Bold", 14)
    c.drawString(200, y, "RAPPORT HEBDOMADAIRE D'EGLISE")

    y -= 40

    c.setFont("Helvetica", 10)

    for r in responsables:

        taux_ev = (r["realise_ev"] / r["objectif_ev"]) * 100 if r["objectif_ev"] else 0
        taux_vis = (r["realise_vis"] / r["objectif_vis"]) * 100 if r["objectif_vis"] else 0

        texte = f"""
Nom: {r['nom']}
Evangélisation: {r['realise_ev']}/{r['objectif_ev']} ({taux_ev:.1f}%)
Visites: {r['realise_vis']}/{r['objectif_vis']} ({taux_vis:.1f}%)
-------------------------
"""

        for line in texte.split("\n"):
            c.drawString(50, y, line)
            y -= 15

    c.save()

    print("PDF généré : rapport_eglise.pdf")   
def envoyer_rappels():
    
    for r in responsables:

        reste_ev = r["objectif_ev"] - r["realise_ev"]
        reste_vis = r["objectif_vis"] - r["realise_vis"]

        message = f"""
Bonjour {r['nom']},

État de vos objectifs :

Évangélisation : reste {reste_ev}
Visites : reste {reste_vis}

Bon courage et que Dieu vous fortifie.
"""

        print("\n=== MESSAGE ===")
        print(message)

        # ICI plus tard on ajoutera WhatsApp + Email  
        
         
schedule.every().monday.at("08:00").do(envoyer_rappels)
schedule.every().tuesday.at("08:00").do(envoyer_rappels)
schedule.every().wednesday.at("08:00").do(envoyer_rappels)
schedule.every().thursday.at("08:00").do(envoyer_rappels)
schedule.every().friday.at("08:00").do(envoyer_rappels)
schedule.every().saturday.at("08:00").do(envoyer_rappels)
schedule.every().sunday.at("18:OO").do(generer_pdf_rapport)

while True:
    schedule.run_pending()
    time.sleep(60)



while True:

    print("\n=== GESTION ÉGLISE ===")
    print("1. Ajouter responsable")
    print("2. Enregistrer activités")
    print("3. Générer rapport")
    print("4. Afficher retards")
    print("5. Rapport IA")
    print("6. Quitter")

    choix = input("Votre choix : ")

    if choix == "1":
        ajouter_responsable()

    elif choix == "2":
        enregistrer_activites()

    elif choix == "3":
        generer_rapport()

    elif choix == "4":
        afficher_retards()

    elif choix == "5":
        rapport_ia()
    elif choix == "6":
        break

    else:
        print("Choix invalide.")