from groq import Groq
from twilio.rest import Client as TwilioClient
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from dotenv import load_dotenv
import json
import os
import schedule
import time
import threading

load_dotenv()

# ===================== IA =====================
# Remplace cette ligne dans ag.py, agent.py et test2.py
client = Groq(api_key=os.getenv("GROQ_API_KEY"))


# Par ça
client = Groq(api_key=os.getenv("GROQ_API_KEY"))  # ✅

# ===================== DATA =====================
FICHIER = "responsables.json"
HISTORIQUE_FICHIER = "historique_causerie.json"

if os.path.exists(FICHIER):
    with open(FICHIER, "r", encoding="utf-8") as f:
        responsables = json.load(f)
else:
    responsables = []

def sauvegarder():
    with open(FICHIER, "w", encoding="utf-8") as f:
        json.dump(responsables, f, ensure_ascii=False, indent=4)

# ===================== HISTORIQUE =====================
def charger_historique():
    if os.path.exists(HISTORIQUE_FICHIER):
        with open(HISTORIQUE_FICHIER, "r", encoding="utf-8") as f:
            return json.load(f)
    return [
        {"role": "system", "content": """Tu es un assistant d'église et un professeur simple.
Tu parles toujours en français.
Tu te souviens de toutes nos conversations précédentes.
L'utilisateur s'appelle Francis.
Tu aides à:
     - suivre les évangélisations
     - suivre les visites
     - suivres les réunions de prière
     - produire des rapports hebdomadaires
     - identidier les reponsables en retard sur leurs objectifs
     - proposer des rappels motivants et respectueux
"""}
    ]

def sauvegarder_historique(messages):
    with open(HISTORIQUE_FICHIER, "w", encoding="utf-8") as f:
        json.dump(messages, f, ensure_ascii=False, indent=2)

# ===================== CRUD =====================
def ajouter_responsable():
    nom = input("Nom : ")
    telephone = input("Numéro WhatsApp (ex: +2250700000000) : ")
    ev = int(input("Objectif évangélisation : "))
    vis = int(input("Objectif visites : "))
    responsables.append({
        "nom": nom,
        "telephone": telephone,
        "objectif_ev": ev,
        "objectif_vis": vis,
        "realise_ev": 0,
        "realise_vis": 0
    })
    sauvegarder()
    print("✔ Responsable ajouté")

def enregistrer_activites():
    nom = input("Nom responsable : ")
    for r in responsables:
        if r["nom"].lower() == nom.lower():
            r["realise_ev"] = int(input("Évangélisations : "))
            r["realise_vis"] = int(input("Visites : "))
            sauvegarder()
            print("✔ Activités mises à jour")
            return
    print("❌ Responsable introuvable")

def afficher_retards():
    print("\n=== RETARDS ===")
    retardataires = []
    for r in responsables:
        if r["realise_ev"] < r["objectif_ev"] or r["realise_vis"] < r["objectif_vis"]:
            print("-", r["nom"])
            retardataires.append(r)
    return retardataires

# ===================== IA RAPPORT =====================
def rapport_ia():
    data = ""
    for r in responsables:
        data += f"""
Nom: {r['nom']}
Ev: {r['realise_ev']}/{r['objectif_ev']}
Vis: {r['realise_vis']}/{r['objectif_vis']}
"""
    prompt = f"""
Tu es un assistant de gestion d'église.
Fais un rapport clair et structuré en français.

Données:
{data}
"""
    response = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[{"role": "user", "content": prompt}]
    )
    rapport = response.choices[0].message.content
    print("\n===== RAPPORT IA =====\n")
    print(rapport)
    return rapport

# ===================== PDF =====================
def generer_pdf():
    # Générer le rapport IA
    data = ""
    retardataires = []
    for r in responsables:
        data += f"""
Nom: {r['nom']}
Ev: {r['realise_ev']}/{r['objectif_ev']}
Vis: {r['realise_vis']}/{r['objectif_vis']}
"""
        if r["realise_ev"] < r["objectif_ev"] or r["realise_vis"] < r["objectif_vis"]:
            retardataires.append(r)
    
    prompt = f"""
Tu es un assistant de gestion d'église.
Fais un rapport clair et structuré en français.
Mentionne les responsables en retard et donne des conseils motivants.

Données:
{data}
"""
    response = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[{"role": "user", "content": prompt}]
    )
    rapport_ia = response.choices[0].message.content
    
    # Générer le PDF
    c = canvas.Canvas("rapport_eglise.pdf", pagesize=letter)
    y = 750
    c.setFont("Helvetica-Bold", 16)
    c.drawString(150, y, "RAPPORT HEBDOMADAIRE ÉGLISE")
    y -= 30
    
    # Section retardataires
    c.setFont("Helvetica-Bold", 12)
    c.drawString(50, y, "⚠️  RESPONSABLES EN RETARD")
    y -= 20
    c.setFont("Helvetica", 10)
    
    if retardataires:
        for r in retardataires:
            reste_ev = r["objectif_ev"] - r["realise_ev"]
            reste_vis = r["objectif_vis"] - r["realise_vis"]
            texte = f"{r['nom']} | Ev: {reste_ev} restantes | Vis: {reste_vis} restantes"
            c.drawString(50, y, texte)
            y -= 15
    else:
        c.drawString(50, y, "✔ Tous les objectifs sont atteints !")
        y -= 15
    
    y -= 20
    c.setFont("Helvetica-Bold", 12)
    c.drawString(50, y, "ANALYSE IA")
    y -= 15
    c.setFont("Helvetica", 9)
    
    # Intégrer le rapport IA
    for line in rapport_ia.split("\n"):
        if y < 50:
            c.showPage()
            y = 750
        if line.strip():
            c.drawString(50, y, line[:80])
            y -= 12
    
    c.save()
    print("✔ PDF généré : rapport_eglise.pdf")

# ===================== RAPPELS =====================

twilio = TwilioClient(
    os.getenv("TWILIO_SID"),
    os.getenv("TWILIO_TOKEN")
)

def envoyer_rappels_retardataires():
    """Envoyer SMS/WhatsApp uniquement aux responsables en retard"""
    envoyés = 0
    for r in responsables:
        if "telephone" not in r:
            continue
        
        # Vérifier si le responsable est en retard
        if r["realise_ev"] >= r["objectif_ev"] and r["realise_vis"] >= r["objectif_vis"]:
            continue
        
        reste_ev = r["objectif_ev"] - r["realise_ev"]
        reste_vis = r["objectif_vis"] - r["realise_vis"]

        message = f"""🔔 Bonjour {r['nom']} !

Nous avons remarqué que vous êtes en retard sur vos objectifs.

📊 Voici votre situation :
- Évangélisations : {r['realise_ev']}/{r['objectif_ev']} (restantes : {reste_ev})
- Visites : {r['realise_vis']}/{r['objectif_vis']} (restantes : {reste_vis})

Nous croyons en vos capacités ! 💪
Vous pouvez le faire !

À bientôt ! 🙏"""

        try:
            twilio.messages.create(
                from_=os.getenv("TWILIO_WHATSAPP"),
                to=f"whatsapp:{r['telephone']}",
                body=message
            )
            print(f"✔ Message WhatsApp envoyé à {r['nom']}")
            envoyés += 1
        except Exception as e:
            print(f"❌ Erreur pour {r['nom']} : {e}")
    
    if envoyés == 0:
        print("✔ Aucun retardataire à notifier")

# ===================== SCHEDULER =====================
def run_scheduler():
    for jour in ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday"]:
        getattr(schedule.every(), jour).at("08:00").do(envoyer_rappels_retardataires)
    schedule.every().sunday.at("18:00").do(generer_pdf)
    while True:
        schedule.run_pending()
        time.sleep(1)

# ===================== THREAD =====================
threading.Thread(target=run_scheduler, daemon=True).start()

# ===================== MENU =====================
while True:
    print("""
=== GESTION EGLISE ===
1. Ajouter responsable
2. Enregistrer activités
3. Afficher retards
4. Rapport IA
5. Envoyer rappels aux retardataires
6. Générer rapport PDF
7. Discussion IA
8. Quitter
""")

    choix = input("Choix : ")

    if choix == "1":
        ajouter_responsable()

    elif choix == "2":
        enregistrer_activites()

    elif choix == "3":
        afficher_retards()

    elif choix == "4":
        rapport_ia()
    
    elif choix == "5":
        envoyer_rappels_retardataires()
    
    elif choix == "6":
        generer_pdf()

    elif choix == "7":
        print("\n💬 Mode causerie IA (tape 'stop' pour quitter)\n")
        messages = charger_historique()
        print(f"📂 {len(messages) - 1} messages chargés depuis la dernière conversation.\n")

        while True:
            msg = input("Toi : ")
            if msg.lower() == "stop":
                sauvegarder_historique(messages)
                print("✔ Conversation sauvegardée !")
                break

            messages.append({"role": "user", "content": msg})

            response = client.chat.completions.create(
                model="llama-3.3-70b-versatile",
                messages=messages
            )

            answer = response.choices[0].message.content
            print("IA :", answer)
            messages.append({"role": "assistant", "content": answer})

    elif choix == "6":
        print("Au revoir !")
        break

    else:
        print("Choix invalide")