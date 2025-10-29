import asyncio
from telegram_bot import run_bot
from scheduler import scheduler
from config import TELEGRAM_TOKEN

# Note: Pour un fonctionnement propre, on doit lancer les deux (Polling du bot et Scheduler)
# dans un environnement asynchrone.

async def start_all():
    """Lance le bot (commandes manuelles) et le scheduler (analyse auto)."""
    # Exécuter run_bot dans un thread séparé ou utiliser Application.run_polling(drop_pending_updates=True) 
    # et gérer le scheduler via JobQueue pour une meilleure intégration.
    
    # Pour simplifier l'exemple, nous allons lancer le scheduler dans une tâche asyncio
    # et lancer le run_bot de manière classique (ce qui bloque le thread principal).
    # Une implémentation plus propre utiliserait l'Application.run_polling() 
    # ou une approche basée sur JobQueue/APScheduler.

    # Approche simplifiée mais fonctionnelle (lance le scheduler en parallèle):
    print("🚀 Démarrage du Scheduler (Analyse Auto)...")
    asyncio.create_task(scheduler())
    
    print("🤖 Démarrage du Bot Telegram (Commandes Manuelles)...")
    # run_bot contient un app.run_polling() qui est bloquant.
    # Nous le lançons de manière à ce que le scheduler s'exécute en tâche de fond.
    # Dans une configuration de serveur, ce serait l'inverse.
    
    # Pour l'exemple: Lancer le scheduler seul pour l'analyse auto 24/7.
    # L'utilisateur interagira seulement avec le scheduler.py pour le 24/7.
    await scheduler()


if __name__ == "__main__":
    # Si tu veux le 24/7 (mode production) sans interaction manuelle:
    # asyncio.run(scheduler()) 
    
    # Si tu veux les commandes manuelles (mode test):
    run_bot(TELEGRAM_TOKEN) 
    
    # Si tu veux les deux, le plus simple est de lancer run_bot (polling)
    # puis de lancer le scheduler dans une tâche séparée ou via JobQueue.
    # Pour l'instant, le fichier scheduler.py lancé seul est la solution 24/7 la plus simple.
    print("Pour le 24/7, lancez 'python scheduler.py' séparément.")