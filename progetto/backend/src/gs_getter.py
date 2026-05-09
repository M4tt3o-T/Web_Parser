import json
from urllib.parse import urlparse
import os
from typing import Any


def get_full_gs(domain: str) -> list[dict[str, Any]]:
    """
    Recupera l'intero Gold Standard per un dominio specifico leggendo il
    relativo file JSON dal file system locale.

    Args:
        domain (str): Il nome del dominio richiesto (es. 'en.wikipedia.org').

    Returns:
        list[dict[str, Any]]: Una lista di dizionari, dove ogni elemento rappresenta
        un'entry del Gold Standard per quel dominio. Restituisce una lista vuota []
        se il file del dominio non è presente nel sistema.
    """
    # Calcoliamo dinamicamente il percorso assoluto partendo dalla posizione
    # di questo script per risalire alla cartella gs_data/, garantendo che
    # la lettura funzioni a prescindere da dove viene avviato il server.
    base_path = os.path.dirname(os.path.abspath(__file__))
    file_path = os.path.join(base_path, "..", "..", "gs_data", f"{domain}_gs.json")

    try:
        with open(file_path, "r", encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        # Se il dominio non ha un GS associato, restituiamo una lista vuota.
        return []


def get_gs(url: str) -> dict[str, Any]:
    """
    Recupera l'entry del Gold Standard per un URL specifico.

    Estrae dinamicamente il dominio dall'URL per identificare il file JSON
    corretto nella cartella dei dati di riferimento e ne estrae i dati.

    Args:
        url (str): L'URL della pagina web da cercare.

    Returns:
        dict[str, Any]: Un dizionario contenente i dati del Gold Standard
        per l'URL richiesto. Restituisce un dizionario vuoto {} se il file
        non esiste o se l'URL non è presente all'interno del file.
    """

    dominio = urlparse(url).netloc

    base_path = os.path.dirname(os.path.abspath(__file__))
    file_path = os.path.join(base_path, "..", "..", "gs_data", f"{dominio}_gs.json")

    try:
        with open(file_path, "r", encoding="utf-8") as f:
            dati_dominio = json.load(f)

            # Appena troviamo il match, fermiamo il ciclo
            # restituendo direttamente l'elemento
            for item in dati_dominio:
                if item.get("url") == url:
                    return item

    except FileNotFoundError:
        # Se il file non esiste, significa che non abbiamo un GS per quel dominio.
        pass

    # Se il file non esiste o il ciclo termina senza trovare l'URL,
    # restituiamo un dizionario vuoto come comportamento di default sicuro.
    return {}


if __name__ == "__main__":
    print("gs: ", get_gs("https://www.imdb.com/title/tt0111161/"))
    # print("full_gs: ", get_full_gs("en.wikipedia.org"))
