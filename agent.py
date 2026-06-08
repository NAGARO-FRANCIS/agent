from groq import Groq
import os
import json

# Remplace cette ligne dans ag.py, agent.py et test2.py
client = Groq(api_key="gsk_...")  # ❌

# Par ça
client = Groq(api_key=os.getenv("GROQ_API_KEY"))  # ✅

if os.path.exists("memoire.json"):
    with open("memoire.json","r",encoding="utf-8") as f:
        messages = json.load(f)
else:
    messages = [
    {"role": "system", "content": """ tu es un assistant de gestion des activités d'église.
     Tu aides à:
     - suivre les évangélisations
     - suivre les visites
     - suivres les réunions de prière
     - produire des rapports hebdomadaires
     - identidier les reponsables en retard sur leurs objectifs
     - proposer des rappels motivants et respectueux"""}
]

while True:
    user_input = input("Toi : ")

    if user_input.lower() == "stop":
        break
    messages.append({"role": "user", "content": user_input})
    response = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
       messages=messages
    )
    answer = response.choices[0].message.content
    print("IA :", answer)
    messages.append({"role": "assistant", "content": answer})
    with open("memoire.json", "w", encoding="utf-8") as f:
        json.dump(messages, f, ensure_ascii=False, indent=4)