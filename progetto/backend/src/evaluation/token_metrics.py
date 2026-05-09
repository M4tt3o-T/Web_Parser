from collections import Counter


def token_level_eval(testo_gs: str, testo_estratto: str) -> dict[str, float]:
    """
    Calcola le metriche a livello di token (Precision, Recall e F1-score)
    utilizzando i multiset per gestire correttamente le parole ripetute.

    Args:
        testo_gs (str): Il testo di riferimento grezzo (Gold Standard).
        testo_estratto (str): Il testo grezzo generato dal parser.

    Returns:
        dict[str, float]: Un dizionario contenente le metriche 'precision',
        'recall' e 'f1_score' arrotondate a 4 cifre decimali.
    """

    token_gs = testo_gs.split()
    token_estratto = testo_estratto.split()

    contatore_gs = Counter(token_gs)
    contatore_estratto = Counter(token_estratto)

    # L'operatore '&' tra due Counter calcola l'intersezione prendendo il minimo delle
    # occorrenze per ogni parola, garantendo una stima esatta sui multiset.
    intersezione = contatore_gs & contatore_estratto
    true_positives = sum(intersezione.values())

    totale_estratti = len(token_estratto)
    totale_gs = len(token_gs)

    # Calcolo delle metriche con difese in-line contro la divisione per zero
    precision = 0.0 if totale_estratti == 0 else true_positives / totale_estratti
    recall = 0.0 if totale_gs == 0 else true_positives / totale_gs

    # La media armonica richiede la somma al denominatore
    f1_score = (
        0.0
        if (precision + recall) == 0
        else 2 * (precision * recall) / (precision + recall)
    )

    return {
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1": round(f1_score, 4),
    }


if __name__ == "__main__":
    # CASO 1: Testiamo le parole ripetute
    # GS richiede la parola "apple" due volte. Il parser ne estrae solo una.
    testo_gold = "Apple ha rilasciato un nuovo Apple MacBook."
    testo_parser = "Apple ha rilasciato un MacBook."

    print("=== TEST 1: Parole Ripetute ===")
    risultato_1 = token_level_eval(testo_gold, testo_parser)
    print(f"Risultato: {risultato_1}")
    # Aspettativa: Recall non sarà 100% perché manca un "apple". Precision sarà 100%
    # perché tutto ciò che ha estratto è corretto.

    print("\n" + "=" * 40 + "\n")

    # CASO 2: Prevenzione crash
    # Il parser restituisce una stringa vuota o punteggiatura che viene rimossa
    testo_gold_2 = "Testo importante da estrarre."
    testo_parser_2 = "!!! ???"

    print("=== TEST 2: Fallimento del Parser ===")
    risultato_2 = token_level_eval(testo_gold_2, testo_parser_2)
    print(f"Risultato: {risultato_2}")
    # Aspettativa: Nessun errore (divisione per zero evitata), tutte le metriche a 0.0.
