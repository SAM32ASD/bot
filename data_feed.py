import requests
import pandas as pd
from config import API_KEY, SYMBOL

def get_ohlcv(timeframe="15min", limit=200):
    """
    Récupère les bougies OHLCV pour XAU/USD depuis TwelveData.
    """
    # TwelveData utilise '1min', '5min', '15min', '30min', '1h', '4h'.
    # On doit convertir '1H' en '1h', '4H' en '4h' si nécessaire, mais l'exemple de base gère bien.
    if timeframe == '1H': timeframe = '1h'
    if timeframe == '4H': timeframe = '4h'

    url = f"https://api.twelvedata.com/time_series?symbol={SYMBOL}&interval={timeframe}&apikey={API_KEY}&outputsize={limit}"
    
    try:
        r = requests.get(url).json()
        
        # Gestion des erreurs d'API (clé invalide, limite atteinte)
        if r.get('status') == 'error':
            raise Exception(r.get('message', 'Erreur API TwelveData inconnue'))

        df = pd.DataFrame(r["values"])
        df["datetime"] = pd.to_datetime(df["datetime"])
        # Conversion des colonnes en float
        df = df.astype({"open": float, "high": float, "low": float, "close": float})
        
        return df.sort_values("datetime").reset_index(drop=True)
        
    except Exception as e:
        print(f"Erreur de récupération des données pour {timeframe}: {e}")
        return pd.DataFrame()