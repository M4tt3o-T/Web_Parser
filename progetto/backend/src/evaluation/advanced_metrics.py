import Levenshtein
import difflib


def calcola_rouge_l(testo_gs: str, testo_estratto: str) -> dict[str, float]:
    """
    Calcola un'approssimazione della metrica ROUGE-L (Longest Common Subsequence)
    per valutare se le informazioni sono state estratte nello stesso ordine logico.
    A differenza della libreria rouge_score, questa è più efficiente.

    Args:
        testo_gs (str): Il testo di riferimento grezzo (Gold Standard).
        testo_estratto (str): Il testo grezzo generato dal parser.

    Returns:
        dict[str, float]: Un dizionario contenente le metriche 'precision',
        'recall' e 'f1' arrotondate a 4 cifre decimali.
    """
    token_gs = testo_gs.split()
    token_estratto = testo_estratto.split()

    if not token_gs or not token_estratto:
        return {"precision": 0.0, "recall": 0.0, "f1": 0.0}

    matcher = difflib.SequenceMatcher(None, token_gs, token_estratto)

    # match.size è la lunghezza dei blocchi corrispondenti
    match_comuni = sum(match.size for match in matcher.get_matching_blocks())

    precision = match_comuni / len(token_estratto)
    recall = match_comuni / len(token_gs)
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


def calcola_levenshtein(testo_gs: str, testo_estratto: str) -> dict[str, float]:
    """
    Calcola la Distanza di Levenshtein (Edit Distance) a livello di carattere
    e la normalizza in metriche compatibili con lo schema JSON (da 0.0 a 1.0).

    La distanza assoluta viene convertita in percentuali di similarità
    utilizzando una logica derivata dal Character Error Rate (CER).

    Args:
        testo_gs (str): Il testo di riferimento grezzo (Gold Standard).
        testo_estratto (str): Il testo grezzo generato dal parser.

    Returns:
        dict[str, float]: Un dizionario contenente le pseudo-metriche 'precision',
        'recall' e 'f1' arrotondate a 4 cifre decimali.
    """

    len_gs = len(testo_gs)
    len_estratto = len(testo_estratto)

    # Gestione dei casi limite per evitare divisioni per zero e garantire stabilità
    # logica nel calcolo della similarità
    if len_gs == 0 and len_estratto == 0:
        return {"precision": 1.0, "recall": 1.0, "f1": 1.0}

    if len_gs == 0 or len_estratto == 0:
        return {"precision": 0.0, "recall": 0.0, "f1": 0.0}

    distanza = Levenshtein.distance(testo_gs, testo_estratto)

    # Adattamento allo schema Precision/Recall.
    # Usiamo max(0.0, ...) per prevenire valori negativi nei casi estremi in cui la
    # distanza (a causa di inserimenti massivi) superi la lunghezza del testo.
    precision = max(0.0, (len_estratto - distanza) / len_estratto)
    recall = max(0.0, (len_gs - distanza) / len_gs)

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
    # Esempio rouge_l
    # Stesse identiche parole, ma ordine invertito.
    # La token_eval darebbe 100%
    gold_standard = "il cane insegue il gatto"
    testo_parser = "il gatto insegue il cane"

    risultato = calcola_rouge_l(gold_standard, testo_parser)
    print("Test Ordine Invertito:")
    print(risultato)
    # {'precision': 0.6, 'recall': 0.6, 'f1': 0.6}

    # Esempio levenshtein
    # Un piccolo errore di battitura/codifica
    # La token_eval darebbe 0% di F1 su queste parole
    gold_standard = "nicolas cage"
    testo_parser = "nicholas cage"

    risultato = calcola_levenshtein(gold_standard, testo_parser)
    print("Test Errore di Battitura (Levenshtein):")
    print(risultato)
    # {'precision': 0.9231, 'recall': 0.9167, 'f1': 0.9231}
