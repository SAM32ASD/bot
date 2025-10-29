import pandas as pd
import numpy as np

# Fonctions utilitaires d'indicateurs

def calculate_rsi(df, period=14):
    """Calcule l'indice de force relative (RSI)"""
    delta = df['close'].diff()
    gain = (delta.where(delta > 0, 0)).fillna(0)
    loss = (-delta.where(delta < 0, 0)).fillna(0)
    
    avg_gain = gain.ewm(com=period-1, min_periods=period).mean()
    avg_loss = loss.ewm(com=period-1, min_periods=period).mean()
    
    rs = avg_gain / avg_loss
    df['RSI'] = 100 - (100 / (1 + rs))
    return df

def calculate_macd(df, fast_period=12, slow_period=26, signal_period=9):
    """Calcule le MACD, la ligne de signal et l'histogramme."""
    df['EMA_Fast'] = df['close'].ewm(span=fast_period, adjust=False).mean()
    df['EMA_Slow'] = df['close'].ewm(span=slow_period, adjust=False).mean()
    df['MACD'] = df['EMA_Fast'] - df['EMA_Slow']
    df['Signal_Line'] = df['MACD'].ewm(span=signal_period, adjust=False).mean()
    df['Histogram'] = df['MACD'] - df['Signal_Line']
    return df

# Fonction principale d'analyse

def run_technical_analysis(df):
    """
    Applique tous les indicateurs et la détection S/R.
    """
    if df.empty:
        return df

    # 1. Calcul des indicateurs
    df = calculate_rsi(df)
    df = calculate_macd(df)

    # 2. Détection S/R simplifiée (basée sur fractales ou pivots)
    # On utilise ici une fenêtre de 5 pour identifier les hauts/bas locaux
    window = 5
    df['Is_Support'] = (df['low'] == df['low'].rolling(window=window, center=True).min())
    df['Is_Resistance'] = (df['high'] == df['high'].rolling(window=window, center=True).max())

    # On peut affiner cette logique en utilisant le prix réel des S/R
    df['Support_Level'] = df['low'].where(df['Is_Support'])
    df['Resistance_Level'] = df['high'].where(df['Is_Resistance'])
    
    # On remplit les valeurs NaN pour avoir le dernier niveau S/R non nul
    df['Support_Level'] = df['Support_Level'].ffill().bfill()
    df['Resistance_Level'] = df['Resistance_Level'].ffill().bfill()
    
    return df

def generate_signal(df):
    """
    Génère un signal d'achat/vente basé sur S/R et confirmation RSI/MACD.
    """
    if df.empty or len(df) < 30: # Nécessite assez de données pour les indicateurs
        return None, None
        
    last = df.iloc[-1]
    prev = df.iloc[-2]
    
    signal = None
    justification = ""
    
    # === Logique de Signal ===
    
    # 1. Vérification S/R (Cassure ou Rebond)
    
    # Tentative d'Achat (BUY)
    if last['close'] > prev['Resistance_Level']:
        # Cassure de résistance
        signal = "BUY"
        justification = f"Cassure de Résistance à {prev['Resistance_Level']:.2f}"
    elif last['close'] < last['Support_Level'] and last['low'] > prev['low']:
        # Rebond sur support (simple vérification)
        signal = "BUY"
        justification = f"Rebond à proximité du Support à {last['Support_Level']:.2f}"
        
    # Tentative de Vente (SELL)
    elif last['close'] < prev['Support_Level']:
        # Cassure de support
        signal = "SELL"
        justification = f"Cassure de Support à {prev['Support_Level']:.2f}"
    elif last['close'] > last['Resistance_Level'] and last['high'] < prev['high']:
        # Rebond sur résistance (simple vérification)
        signal = "SELL"
        justification = f"Rebond à proximité de la Résistance à {last['Resistance_Level']:.2f}"

    # 2. Confirmation par Indicateurs (filtrage)
    if signal:
        is_confirmed = False
        
        # Confirmation MACD: Croisement positif (BUY) ou négatif (SELL)
        macd_confirmed = (prev['MACD'] < prev['Signal_Line'] and last['MACD'] > last['Signal_Line'])
        macd_confirmed_sell = (prev['MACD'] > prev['Signal_Line'] and last['MACD'] < last['Signal_Line'])
        
        # Confirmation RSI: Pas en zone de surachat (> 70) pour BUY, ou survente (< 30) pour SELL
        rsi_valid_buy = last['RSI'] < 70
        rsi_valid_sell = last['RSI'] > 30
        
        if signal == "BUY" and (macd_confirmed or rsi_valid_buy):
            justification += " | Confi: MACD Croisement/RSI OK"
            is_confirmed = True
        elif signal == "SELL" and (macd_confirmed_sell or rsi_valid_sell):
            justification += " | Confi: MACD Croisement/RSI OK"
            is_confirmed = True

        if not is_confirmed:
            signal = None # Annule le signal si la confirmation est insuffisante
            justification = ""

    return signal, justification