import json
from pathlib import Path
from typing import Any

from progetto.backend.src.evaluation.preprocess import pulisci_testo
from progetto.backend.src.evaluation.token_metrics import token_level_eval
from progetto.backend.src.evaluation.advanced_metrics import (
    calcola_rouge_l,
    calcola_levenshtein,
)
from progetto.backend.src.parser.parser import parse_json
import asyncio

current_path = Path(__file__).resolve()
ROOT_DIR = current_path.parent.parent.parent.parent.parent


def evaluate(testo_gs: str, testo_estratto: str) -> dict[str, Any]:
    """
    Orchestra il calcolo di tutte le metriche di valutazione e formatta
    i risultati in uno schema compatibile con le specifiche dell'API REST.

    In caso di errore imprevisto, cattura l'eccezione e restituisce un payload
    strutturalmente valido con punteggi azzerati per prevenire crash del frontend.

    Args:
        testo_gs (str): Il testo di riferimento grezzo (Gold Standard).
        testo_estratto (str): Il testo grezzo generato dal parser.

    Returns:
        dict[str, Any]: Un dizionario contenente le valutazioni per 'token_level_eval',
        'rouge_l_eval' e 'levenshtein_eval', o l'aggiunta di un messaggio d'errore.
    """
    if testo_gs is None:
        testo_gs = ""
    if testo_estratto is None:
        testo_estratto = ""

    gs_pulito = pulisci_testo(testo_gs)
    estratto_pulito = pulisci_testo(testo_estratto)

    try:
        risultati_token = token_level_eval(gs_pulito, estratto_pulito)
        risultati_rouge = calcola_rouge_l(gs_pulito, estratto_pulito)
        risultati_lev = calcola_levenshtein(gs_pulito, estratto_pulito)

        return {
            "token_level_eval": {
                "precision": risultati_token["precision"],
                "recall": risultati_token["recall"],
                "f1": risultati_token["f1"],
            },
            "rouge_l_eval": {
                "precision": risultati_rouge["precision"],
                "recall": risultati_rouge["recall"],
                "f1": risultati_rouge["f1"],
            },
            "levenshtein_eval": {
                "precision": risultati_lev["precision"],
                "recall": risultati_lev["recall"],
                "f1": risultati_lev["f1"],
            },
        }

    except Exception as e:
        # Garantisce che il frontend e lo script di test ricevano sempre la struttura
        # JSON completa, aggiungendo il messaggio di errore.
        return {
            "error_message": str(e),
            "token_level_eval": {"precision": 0.0, "recall": 0.0, "f1": 0.0},
            "rouge_l_eval": {"precision": 0.0, "recall": 0.0, "f1": 0.0},
            "levenshtein_eval": {"precision": 0.0, "recall": 0.0, "f1": 0.0},
        }


async def full_gs_eval(dominio: str) -> dict[str, Any]:
    """
    Recupera tutti i testi di riferimento per un dato dominio,
    esegue il parsing degli URL corrispondenti e calcola la
    media aritmetica delle metriche di valutazione.

    Args:
        dominio (str): Il nome del dominio da valutare (es. 'en.wikipedia.org').

    Returns:
        dict[str, Any]: Un dizionario contenente le medie aggregate
            per 'token_level_eval',
        'rouge_l_eval' e 'levenshtein_eval'. In caso di errore
            (file mancante o JSON invalido),
        restituisce un dizionario contenente la chiave 'error_message'.
    """
    file_path = ROOT_DIR / "progetto" / "gs_data" / f"{dominio}_gs.json"

    try:
        with open(file_path, "r", encoding="utf-8") as f:
            dati_dominio = json.load(f)
    except FileNotFoundError:
        return {"error_message": f"File Gold Standard non trovato: {file_path}"}
    except json.JSONDecodeError:
        return {
            "error_message": f"Errore di decodifica JSON nel file del dominio: {dominio}"  # noqa E504
        }

    totale_urls = len(dati_dominio)
    if totale_urls == 0:
        return {"error_message": f"Il file Gold Standard per {dominio} è vuoto."}

    # Inizializzazione compatta degli accumulatori per il calcolo delle medie
    somma_token_precision = somma_token_recall = somma_token_f1 = 0.0
    somma_rouge_precision = somma_rouge_recall = somma_rouge_f1 = 0.0
    somma_lev_precision = somma_lev_recall = somma_lev_f1 = 0.0

    for item in dati_dominio:
        url = item.get("url")
        gs_text = item.get("gold_text", "")

        estratto_json = await parse_json(url)
        testo_estratto = estratto_json["parsed_text"]

        # evaluate() gestisce internamente eventuali eccezioni restituendo valori a 0.0,
        # che abbasseranno correttamente la media del dominio in caso di fallimento
        risultato = evaluate(gs_text, testo_estratto)

        metrics_token = risultato["token_level_eval"]
        somma_token_precision += metrics_token["precision"]
        somma_token_recall += metrics_token["recall"]
        somma_token_f1 += metrics_token["f1"]

        metrics_rouge = risultato["rouge_l_eval"]
        somma_rouge_precision += metrics_rouge["precision"]
        somma_rouge_recall += metrics_rouge["recall"]
        somma_rouge_f1 += metrics_rouge["f1"]

        metrics_lev = risultato["levenshtein_eval"]
        somma_lev_precision += metrics_lev["precision"]
        somma_lev_recall += metrics_lev["recall"]
        somma_lev_f1 += metrics_lev["f1"]

    return {
        "token_level_eval": {
            "precision": round(somma_token_precision / totale_urls, 4),
            "recall": round(somma_token_recall / totale_urls, 4),
            "f1": round(somma_token_f1 / totale_urls, 4),
        },
        "rouge_l_eval": {
            "precision": round(somma_rouge_precision / totale_urls, 4),
            "recall": round(somma_rouge_recall / totale_urls, 4),
            "f1": round(somma_rouge_f1 / totale_urls, 4),
        },
        "levenshtein_eval": {
            "precision": round(somma_lev_precision / totale_urls, 4),
            "recall": round(somma_lev_recall / totale_urls, 4),
            "f1": round(somma_lev_f1 / totale_urls, 4),
        },
    }


async def main():
    risultato = await full_gs_eval("www.imdb.com")
    print(json.dumps(risultato, indent=4))


if __name__ == "__main__":
    asyncio.run(main())
