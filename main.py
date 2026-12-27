import os
import json
import asyncio
from fastapi import FastAPI
from fastapi.responses import HTMLResponse
import uvicorn
from pocketoptionapi_async import AsyncPocketOptionClient

app = FastAPI()

# Récupération depuis Render
CI_SESSION = os.getenv("CI_SESSION", "").strip()
USER_UID = os.getenv("USER_UID", "").strip()

def construire_ssid(is_demo: bool) -> str:
    """Fabrique le format SSID complet à partir du ci_session et de l'ID."""
    if not CI_SESSION or not USER_UID:
        return ""
    payload = {
        "session": CI_SESSION,
        "isDemo": 1 if is_demo else 0,
        "uid": int(USER_UID),
        "platform": 2
    }
    return f'42["auth",{json.dumps(payload, separators=(",", ":"))}]'

etat_bot = {
    "statut": "En attente de CI_SESSION et USER_UID",
    "solde_demo": 0.0,
    "solde_reel": 0.0
}

async def boucle_trading():
    """Surveille en continu tes deux comptes."""
    while True:
        try:
            ssid_demo = construire_ssid(is_demo=True)
            ssid_real = construire_ssid(is_demo=False)

            if ssid_demo and ssid_real:
                # 1. Lecture du solde Démo
                client_demo = AsyncPocketOptionClient(ssid=ssid_demo, is_demo=True)
                await client_demo.connect()
                etat_bot["solde_demo"] = await client_demo.get_balance()
                await client_demo.disconnect()

                # 2. Lecture du solde Réel
                client_real = AsyncPocketOptionClient(ssid=ssid_real, is_demo=False)
                await client_real.connect()
                etat_bot["solde_reel"] = await client_real.get_balance()
                await client_real.disconnect()

                etat_bot["statut"] = "Connecté et actif"

        except Exception as e:
            etat_bot["statut"] = f"Erreur de connexion : {str(e)}"
        
        await asyncio.sleep(10)

@app.on_event("startup")
async def demarrage():
    asyncio.create_task(boucle_trading())

@app.get("/", response_class=HTMLResponse)
async def accueil():
    html = f"""
    <html>
        <head>
            <title>Mon Robot Pocket Option</title>
            <meta http-equiv="refresh" content="10">
            <style>
                body {{ font-family: Arial, sans-serif; background-color: #121212; color: white; text-align: center; padding-top: 50px; }}
                .carte {{ background: #1e1e1e; padding: 20px; margin: 15px auto; width: 320px; border-radius: 10px; }}
                .montant {{ font-size: 24px; font-weight: bold; color: #00e676; }}
            </style>
        </head>
        <body>
            <h1>Tableau de Bord Trading</h1>
            <div class="carte">
                <p>Statut : <strong>{etat_bot['statut']}</strong></p>
            </div>
            <div class="carte">
                <p>Solde Compte Démo</p>
                <p class="montant">{etat_bot['solde_demo']} $</p>
            </div>
            <div class="carte">
                <p>Solde Compte Réel</p>
                <p class="montant">{etat_bot['solde_reel']} $</p>
            </div>
        </body>
    </html>
    """
    return html

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8000))
    uvicorn.run(app, host="0.0.0.0", port=port)
