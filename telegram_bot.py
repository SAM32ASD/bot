from telegram import Update, ReplyKeyboardMarkup, InlineKeyboardMarkup, InlineKeyboardButton
from telegram.ext import ApplicationBuilder, CommandHandler, ContextTypes, MessageHandler, filters, CallbackQueryHandler
from data_feed import get_ohlcv
from analysis import run_technical_analysis, generate_signal
from risk_management import calculate_tp_sl
from config import TELEGRAM_TOKEN, SYMBOL 

# Liste des timeframes acceptés pour le choix par bouton en ligne
TIME_FRAMES = ["1min", "5min", "15min", "30min", "1h", "4h"]

# ================================
# === 1. GESTION DES KEYBOARDS ===
# ================================

# Boutons de Réponse (Reply Keyboard - Menu Principal)
main_menu_keyboard = [
    ["🔎 Demander un Signal"],
    ["⏰ Mes Analyses 24/7", "❓ Aide"]
]
REPLY_KEYBOARD = ReplyKeyboardMarkup(main_menu_keyboard, one_time_keyboard=False, resize_keyboard=True)

# Boutons en Ligne (Inline Keyboard - Choix du Timeframe)
def get_timeframe_keyboard():
    keyboard = []
    # Création de 3 boutons par ligne
    for i in range(0, len(TIME_FRAMES), 3):
        row = []
        for tf in TIME_FRAMES[i:i+3]:
            # 'callback_data' est l'information renvoyée quand le bouton est cliqué
            row.append(InlineKeyboardButton(tf, callback_data=f"signal_{tf}"))
        keyboard.append(row)
    return InlineKeyboardMarkup(keyboard)

# =================================
# === 2. GESTION DES COMMANDES ===
# =================================

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Gère la commande /start et affiche le menu principal."""
    await update.message.reply_text(
        f"👋 Bienvenue sur le Bot Trading {SYMBOL} !\n"
        f"Je suis votre assistant pour les analyses Support/Résistance, RSI et MACD.\n\n"
        f"Veuillez choisir une option ci-dessous :",
        reply_markup=REPLY_KEYBOARD
    )

async def handle_menu_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Gère les clics sur les boutons du Reply Keyboard."""
    text = update.message.text
    
    if text == "🔎 Demander un Signal":
        await update.message.reply_text(
            "Quel Timeframe souhaitez-vous analyser ?",
            reply_markup=get_timeframe_keyboard()
        )
    elif text == "⏰ Mes Analyses 24/7":
        await update.message.reply_text(
            "L'analyse 24/7 est gérée par le Scheduler.py et envoie les alertes automatiques vers le Chat ID configuré. Aucune action manuelle n'est requise ici."
        )
    elif text == "❓ Aide":
        await update.message.reply_text(
            "Aide :\n"
            "- 'Demander un Signal' : Lance une analyse manuelle immédiate.\n"
            "- 'Analyses 24/7' : Confirme que le mode automatique est actif (via scheduler.py).\n"
            "- Vous pouvez aussi taper /start pour revenir à ce menu."
        )
    else:
        await update.message.reply_text("Commande non reconnue. Veuillez utiliser le menu.")

async def handle_callback_query(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Gère les clics sur les boutons Inline (choix du Timeframe)."""
    query = update.callback_query
    await query.answer() # Répond immédiatement pour éviter l'état de chargement

    data = query.data
    
    if data.startswith("signal_"):
        # Extrait le timeframe du callback_data (ex: "signal_15min")
        tf = data.split("_")[1]
        
        # Efface les boutons en ligne pour éviter de cliquer deux fois
        await query.edit_message_text(text=f"⏳ Analyse {SYMBOL} en cours sur le timeframe *{tf}*...", parse_mode="Markdown")
        
        # Lance l'analyse (même logique que l'ancienne commande /signal)
        await run_analysis_and_send_signal(query, tf)

async def run_analysis_and_send_signal(query, tf):
    """Fonction qui exécute l'analyse et envoie le signal formaté."""
    
    df = get_ohlcv(tf)
    
    if df.empty:
        await query.edit_message_text("❌ Échec de la récupération des données. Vérifiez l'API Key.")
        return

    # 1. Exécution de l'analyse avancée
    df = run_technical_analysis(df)
    
    # 2. Génération du signal et de la justification
    signal_type, justification = generate_signal(df)
    
    if not signal_type:
        await query.edit_message_text(f"Aucun signal de haute probabilité détecté sur *{tf}* ⚪️", parse_mode="Markdown")
        return

    # 3. Calcul des niveaux SL/TP/Ratios
    entry = df.iloc[-1]["close"]
    sl, tps, tp_ratios = calculate_tp_sl(entry, signal_type)
    last_row = df.iloc[-1]
    
    # 4. Formatage du message
    msg = (
        f"🚨 *SIGNAL {SYMBOL}* 🚨\n"
        f"⏰ Timeframe : `{tf}`\n"
        f"➡️ Type : *{signal_type}*\n"
        f"📈 Entrée : `{entry:.2f}`\n"
        f"⛔ Stop Loss : `{sl:.2f}`\n"
        f"————————————————————\n"
        f"🎯 TP1 : `{tps[0]:.2f}` (RR: {tp_ratios['TP1']:.1f}R)\n"
        f"🎯 TP2 : `{tps[1]:.2f}` (RR: {tp_ratios['TP2']:.1f}R)\n"
        f"🎯 TP3 : `{tps[2]:.2f}` (RR: {tp_ratios['TP3']:.1f}R)\n"
        f"🎯 TP4 : `{tps[3]:.2f}` (RR Max: {tp_ratios['TP4']:.1f}R)\n"
        f"————————————————————\n"
        f"📝 Justification : {justification}\n"
        f"✨ Confirmation : RSI `{last_row['RSI']:.2f}`, MACD `{last_row['MACD']:.2f}`"
    )
    
    await query.edit_message_text(msg, parse_mode="Markdown")


def run_bot(token):
    """Lance le bot Telegram."""
    app = ApplicationBuilder().token(token).build()
    
    # Gestion de la commande /start
    app.add_handler(CommandHandler("start", start))
    
    # Gestion des messages (clics sur les boutons de Réponse du menu principal)
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_menu_message))
    
    # Gestion des clics sur les boutons en Ligne (choix du Timeframe)
    app.add_handler(CallbackQueryHandler(handle_callback_query))
    
    app.run_polling()