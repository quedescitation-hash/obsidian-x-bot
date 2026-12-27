import os
import asyncio
from fastapi import FastAPI
from fastapi.responses import HTMLResponse
import uvicorn
from pocketoptionapi_async import AsyncPocketOptionClient

app = FastAPI()

# Récupération sécurisée des SSID depuis les réglages de Render
SSID_DEMO = os.getenv("SSID_DEMO", "")
SSID_REAL = os.getenv("SSID_REAL", "")

# Variables pour stocker les soldes en mémoire
etat_bot = {
    "statut": "En attente de configuration SSID",
    "solde_demo": 0.0,
    "solde_reel": 0.0,
    "actif_surveille": "EURUSD_otc",
    "dernier_prix": 0.0
}

async def boucle_trading():
    """Tâche de fond qui tourne en continu pour surveiller les comptes et le marché."""
    while True:
        try:
            if SSID_DEMO:
                client_demo = AsyncPocketOptionClient(ssid=SSID_DEMO, is_demo=True)
                await client_demo.connect()
                solde_d = await client_demo.get_balance()
                etat_bot["solde_demo"] = solde_d
                
                # Exemple de lecture du prix en direct sur un actif OTC
                # candles = await client_demo.get_candles("EURUSD_otc", 60, 10)
                # if candles:
                #     etat_bot["dernier_prix"] = candles[-1]["close"]
                
                await client_demo.disconnect()

            if SSID_REAL:
                client_real = AsyncPocketOptionClient(ssid=SSID_REAL, is_demo=False)
                await client_real.connect()
                solde_r = await client_real.get_balance()
                etat_bot["solde_reel"] = solde_r
                await client_real.disconnect()

            if SSID_DEMO or SSID_REAL:
                etat_bot["statut"] = "Connecté et actif"

        except Exception as e:
            etat_bot["statut"] = f"Erreur de connexion : {str(e)}"
        
        # Pause de 10 secondes avant la prochaine mise à jour (évite le blocage par le serveur)
        await asyncio.sleep(10)

@app.on_event("startup")
async def demarrage():
    # Lance la surveillance en arrière-plan dès que le serveur Render démarre
    asyncio.create_task(boucle_trading())

@app.get("/", response_class=HTMLResponse)
async def accueil():
    """Interface web affichant tes soldes et l'état du robot."""
    html = f"""
    <html>
        <head>
            <title>Mon Robot Pocket Option</title>
            <meta http-equiv="refresh" content="10">
            <style>
                body {{ font-family: Arial, sans-serif; background-color: #121212; color: white; text-align: center; padding-top: 50px; }}
                .carte {{ background: #1e1e1e; padding: 20px; margin: 15px auto; width: 320px; border-radius: 10px; box-shadow: 0 4px 8px rgba(0,0,0,0.3); }}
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

