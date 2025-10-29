def calculate_tp_sl(entry_price, direction, sl_percentage_risk=0.003): # SL à 0.3%
    """
    Calcule les niveaux SL et TP basés sur un risque fixe (R) et des ratios R:R.
    """
    
    # 1. Calcul de la distance de risque (1R)
    if direction == "BUY":
        # SL au-dessous de l'entrée
        sl = entry_price * (1 - sl_percentage_risk)
        risk_distance = entry_price - sl
    else: # SELL
        # SL au-dessus de l'entrée
        sl = entry_price * (1 + sl_percentage_risk)
        risk_distance = sl - entry_price

    # 2. Définition des Ratios TPs (TP1=1R, TP2=1.5R, TP3=2R, TP4=3R)
    
    # Ratios de rendement pour chaque TP
    R_ratios = [1.0, 1.5, 2.0, 3.0]
    
    tps = []
    tp_ratios = {}
    
    for i, R in enumerate(R_ratios):
        tp_level = entry_price + (risk_distance * R) if direction == "BUY" else entry_price - (risk_distance * R)
        tps.append(tp_level)
        tp_ratios[f"TP{i+1}"] = R
        
    return sl, tps, tp_ratios