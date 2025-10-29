import asyncio
import time
from datetime import datetime
import traceback
from data_feed import get_ohlcv
# Import corrigé pour la version avancée
from analysis import run_technical_analysis, generate_signal 
from risk_management import calculate_tp_sl
from telegram import Bot
from config import TELEGRAM_TOKEN, CHAT_ID # S'assurer que CHAT_ID est défini dans config.py

# ==================================
# === CONFIGURATION DU SCHEDULER ===
# ==================================

# Intervalle (en secondes) pour chaque timeframe
TIMEFRAME_INTERVALS = {
    "1min": 60,
    "5min": 300,     # 5 minutes
    "15min": 900,    # 15 minutes
    "30min": 1800,   # 30 minutes
    "1h": 3600,      # 1 heure
    "4h": 14400,     # 4 heures
}

bot = Bot(token=TELEGRAM_TOKEN)

# Cache pour stocker le dernier signal valide envoyé par timeframe (pour éviter les doublons)
LAST_SENT_SIGNAL = {} 

# ===========================================
# === FONCTION D’ANALYSE ET DE NOTIFICATION ===
# ===========================================

async def analyze_and_notify(timeframe):
    """Effectue l'analyse, vérifie les doublons et envoie le signal sur Telegram."""
    global LAST_SENT_SIGNAL
    
    try:
        print(f"[{datetime.now().strftime('%H:%M:%S')}] ⏳ Analyse du timeframe {timeframe}...")
        
        # 1. Récupération des données
        df = get_ohlcv(timeframe) 
        
        if df.empty:
            print(f"[{datetime.now().strftime('%H:%M:%S')}] ❌ Données vides ou API Key invalide ({timeframe}).")
            return
            
        # 2. Exécution de l'analyse avancée (S/R, RSI, MACD)
        df = run_technical_analysis(df)
        
        # 3. Génération du signal et de la justification
        # generate_signal retourne maintenant (signal, justification)
        signal, justification = generate_signal(df) 

        # Si aucun signal n'est détecté ou si la confirmation a échoué
        if not signal:
            current_signal_key = "NONE"
            LAST_SENT_SIGNAL[timeframe] = current_signal_key
            print(f"[{datetime.now().strftime('%H:%M:%S')}] Aucun signal détecté ({timeframe})")
            return

        # 4. Vérification anti-duplication
        entry = df.iloc[-1]["close"]
        current_signal_key = f"{signal}_{entry:.2f}"
        
        last_signal_key = LAST_SENT_SIGNAL.get(timeframe)
        if last_signal_key == current_signal_key:
            print(f"[{datetime.now().strftime('%H:%M:%S')}] ⚠️ Signal DUPLIQUÉ ({timeframe}). Ignoré.")
            return
        
        # 5. Calcul des niveaux SL/TP et des ratios (Risk/Reward)
        # calculate_tp_sl retourne maintenant (sl, tps, tp_ratios)
        sl, tps, tp_ratios = calculate_tp_sl(entry, signal) 
        last_row = df.iloc[-1]
        
        # 6. Préparation du message Telegram
        message = (
            f"🚨 *SIGNAL XAU/USD* 🚨\n"
            f"⏰ Timeframe : `{timeframe}`\n"
            f"➡️ Type : *{signal}*\n"
            f"📈 Entrée : `{entry:.2f}`\n"
            f"⛔ Stop Loss : `{sl:.2f}`\n"
            f"————————————————————\n"
            f"🎯 TP1 : `{tps[0]:.2f}` (RR: {tp_ratios['TP1']:.1f}R)\n"
            f"🎯 TP2 : `{tps[1]:.2f}` (RR: {tp_ratios['TP2']:.1f}R)\n"
            f"🎯 TP3 : `{tps[2]:.2f}` (RR: {tp_ratios['TP3']:.1f}R)\n"
            f"🎯 TP4 : `{tps[3]:.2f}` (RR Max: {tp_ratios['TP4']:.1f}R)\n"
            f"————————————————————\n"
            f"📝 Justification : {justification}\n"
            f"✨ Confirmation : RSI `{last_row['RSI']:.2f}`, MACD `{last_row['MACD']:.2f}`\n"
            f"🕒 Généré à {datetime.now().strftime('%H:%M:%S')}"
        )

        # 7. Envoi du message et mise à jour du cache
        await bot.send_message(chat_id=CHAT_ID, text=message, parse_mode="Markdown")
        LAST_SENT_SIGNAL[timeframe] = current_signal_key
        print(f"[{datetime.now().strftime('%H:%M:%S')}] ✅ Signal envoyé : {current_signal_key}")

    except Exception as e:
        error_msg = f"❌ Erreur lors de l'analyse {timeframe}: {e}"
        print(f"[{datetime.now().strftime('%H:%M:%S')}] {error_msg}\n{traceback.format_exc()}")
        # Envoi d'une alerte d'erreur sur Telegram
        await bot.send_message(chat_id=CHAT_ID, text=f"⚠️ ERREUR SCHEDULER: {e}", parse_mode="Markdown")
        
# ===========================================
# === LANCEMENT DES ANALYSES RÉCURRENTES ===
# ===========================================

async def scheduler():
    """Boucle principale qui planifie les analyses selon les intervalles définis."""
    next_run = {tf: time.time() for tf in TIMEFRAME_INTERVALS.keys()}

    while True:
        now = time.time()
        for tf, interval in TIMEFRAME_INTERVALS.items():
            if now >= next_run[tf]:
                # Lance l'analyse en tâche de fond (non bloquante)
                asyncio.create_task(analyze_and_notify(tf))
                # Définit le prochain run
                next_run[tf] = now + interval

        await asyncio.sleep(5) # Évite la surcharge CPU

# ============================
# === POINT D’ENTRÉE UNIQUE ===
# ============================

if __name__ == "__main__":
    if CHAT_ID == "TON_CHAT_ID_TELEGRAM" or TELEGRAM_TOKEN == "TON_TOKEN_TELEGRAM":
        print("🛑 ERREUR : Veuillez définir CHAT_ID et TELEGRAM_TOKEN dans config.py.")
    else:
        print(f"🚀 Scheduler XAU/USD démarré. Analyse des timeframes: {list(TIMEFRAME_INTERVALS.keys())}")
        try:
            asyncio.run(scheduler())
        except KeyboardInterrupt:
            print("\nArrêt du scheduler par l'utilisateur.")
        except Exception as e:
            print(f"Erreur fatale: {e}")