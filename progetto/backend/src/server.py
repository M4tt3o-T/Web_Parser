import os
import json
from fastapi import FastAPI, HTTPException
from urllib.parse import urlparse

from progetto.backend.src.models import (
    ParseResponse,
    DomainsResponse,
    GoldStandardEntry,
    FullGoldStandardResponse,
    UrlAndHtmlPayload,
    TextsToEvaluatePayload,
    EvaluationResponse,
)
from progetto.backend.src.gs_getter import get_gs, get_full_gs
from progetto.backend.src.evaluation import evaluator
from progetto.backend.src.parser.parser import parse_json, parse_html

app = FastAPI()

# Funzioni di Supporto


def check_domain(dom: str) -> bool:
    """Verifica se il dominio fornito è presente nella lista dei domini supportati."""
    domini_supportati = domains()
    return dom in domini_supportati.domains


def check_url(url: str) -> bool:
    """
    Estrae il dominio dall'URL e verifica se è un dominio supportato.
    """
    try:
        dominio = urlparse(url).netloc

        return check_domain(dominio)
    except Exception:
        return False


# Endpoints API


@app.get("/domains", response_model=DomainsResponse)
def domains() -> DomainsResponse:
    """Restituisce la lista dei domini supportati leggendo il file domains.json."""
    # Risoluzione dinamica del percorso: da src/ risale a progetto/domains.json
    base_path = os.path.dirname(os.path.abspath(__file__))
    file_path = os.path.join(base_path, "..", "..", "domains.json")

    try:
        with open(file_path, "r", encoding="utf-8") as file_domini:
            domini = json.load(file_domini)
            # Ritorna direttamente l'istanza del modello Pydantic
            return DomainsResponse(**domini)
    except FileNotFoundError:
        raise HTTPException(
            status_code=500, detail="File domains.json non trovato nel server."
        )


@app.get("/parse", response_model=ParseResponse)
async def parse_url(url: str) -> ParseResponse:
    """Esegue il parsing di una pagina web partendo dal suo URL."""
    if not check_url(url):
        raise HTTPException(
            status_code=400, detail="L'URL non appartiene ai domini supportati."
        )

    try:
        # Attendiamo la risoluzione del parsing asincrono
        risultato = await parse_json(url)
        return ParseResponse(**risultato)
    except ValueError as e:
        # Catturiamo il ValueError che abbiamo inserito in parse_json
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        # Failsafe per errori di connessione o timeout di Crawl4AI
        raise HTTPException(
            status_code=502, detail=f"Errore durante il fetch o il parsing: {str(e)}"
        )


@app.post("/parse", response_model=ParseResponse)
async def parse_html_endpoint(payload: UrlAndHtmlPayload) -> ParseResponse:
    """
    Esegue il parsing di una pagina web utilizzando
    il codice HTML fornito nel payload.
    """
    url_p = payload.url
    html_p = payload.html_text

    if not check_url(url_p):
        raise HTTPException(
            status_code=400, detail="L'URL non appartiene ai domini supportati."
        )

    try:
        ret = await parse_html(url_p, html_p)
        return ParseResponse(**ret)
    except Exception as e:
        raise HTTPException(
            status_code=500, detail=f"Errore interno di parsing: {str(e)}"
        )


@app.get("/gold_standard", response_model=GoldStandardEntry)
def gold_standard(url: str) -> GoldStandardEntry:
    """Restituisce il Gold Standard specifico per l'URL richiesto."""
    if not check_url(url):
        raise HTTPException(
            status_code=400, detail="L'URL non appartiene ai domini supportati."
        )

    ret = get_gs(url)

    if not ret:
        raise HTTPException(
            status_code=404, detail="URL non presente nel Gold Standard locale."
        )

    return GoldStandardEntry(**ret)


@app.get("/full_gold_standard", response_model=FullGoldStandardResponse)
def full_gold_standard(domain: str) -> FullGoldStandardResponse:
    """Restituisce l'intero dataset Gold Standard associato a un dominio."""
    if not check_domain(domain):
        raise HTTPException(status_code=400, detail="Dominio non supportato.")

    dati_gs = get_full_gs(domain)
    return FullGoldStandardResponse(gold_standard=dati_gs)


@app.post("/evaluate", response_model=EvaluationResponse)
def evaluate_texts(texts: TextsToEvaluatePayload) -> EvaluationResponse:
    """
    Confronta due testi forniti e restituisce le metriche di valutazione
    (Token, ROUGE, Levenshtein).
    """
    testo_estratto = texts.parsed_text
    gold_text = texts.gold_text

    risultato = evaluator.evaluate(testo_gs=gold_text, testo_estratto=testo_estratto)
    return EvaluationResponse(**risultato)


@app.get("/full_gs_eval", response_model=EvaluationResponse)
async def full_gs_eval_endpoint(domain: str) -> EvaluationResponse:
    """
    Esegue il parsing e la valutazione media di tutti gli URL presenti
    nel Gold Standard di un dominio.
    """
    if not check_domain(domain):
        raise HTTPException(status_code=400, detail="Dominio non supportato.")

    risultato = await evaluator.full_gs_eval(domain)

    # Gestione esplicita degli errori catturati dall'evaluator
    if "error_message" in risultato:
        raise HTTPException(status_code=404, detail=risultato["error_message"])

    return EvaluationResponse(**risultato)
