from fastapi import FastAPI, Request, Form
from fastapi.templating import Jinja2Templates
from urllib.parse import urlparse
from typing import Any
import requests

app = FastAPI()

templates = Jinja2Templates(directory="progetto/frontend/templates")

API_BASE_URL = "http://server-api:8003"


# Funzioni Helper


def api_request(
    method: str, endpoint: str, **kwargs
) -> tuple[dict | list | None, str | None]:
    """
    Esegue una richiesta HTTP al backend in modo sicuro, gestendo gli errori
    di connessione, di formato JSON e gli status code anomali.

    Restituisce una tupla: (dati_json, messaggio_errore)
    """
    try:
        if method.upper() == "GET":
            response = requests.get(f"{API_BASE_URL}{endpoint}", **kwargs)
        else:
            response = requests.post(f"{API_BASE_URL}{endpoint}", **kwargs)

        if response.status_code == 200:
            if "application/json" in response.headers.get("Content-Type", ""):
                return response.json(), None
            return (
                None,
                f"Risposta non in formato JSON. Content type: {response.headers.get('Content-Type')}",  # noqa E504
            )

        # Gestione degli errori restituiti esplicitamente da FastAPI (HTTPException)
        dettaglio = response.json().get("detail", "Errore sconosciuto")
        return None, f"HTTP {response.status_code} ({dettaglio})"

    except requests.RequestException as e:
        return None, f"Errore di connessione al backend: {str(e)}"
    except ValueError:
        return None, "Errore nella decodifica del JSON di risposta"


def get_domini() -> list[str]:
    """Recupera la lista dei domini supportati dal backend."""
    data, error = api_request("GET", "/domains")
    if error:
        return [f"ERRORE: {error}"]
    return data.get("domains", [])


def get_url_gs() -> list[str]:
    """Recupera tutti gli URL presenti nel Gold Standard iterando sui domini."""
    lista_domini = get_domini()
    lista_url_gs: list[str] = []

    for dominio in lista_domini:
        # Saltiamo eventuali messaggi di errore finiti nella lista dei domini
        if dominio.startswith("ERRORE"):
            continue

        data, error = api_request(
            "GET", "/full_gold_standard", params={"domain": dominio}
        )
        if data:
            lista_gs = data.get("gold_standard", [])
            lista_url_gs.extend([gs.get("url") for gs in lista_gs])

    return lista_url_gs


def get_dominio_da_url(url: str) -> str | None:
    """Estrae il dominio (netloc) in modo sicuro da un URL."""
    try:
        parsed = urlparse(url)
        # Se l'URL non ha 'http://', netloc potrebbe essere vuoto.
        # Fallback: usiamo la path se netloc manca
        return parsed.netloc if parsed.netloc else parsed.path.split("/")[0]
    except Exception:
        return None


# Endpoints del Frontend


@app.get("/")
def home(request: Request):
    """Renderizza la homepage iniziale caricando la lista degli URL disponibili."""
    url_gs = get_url_gs()
    return templates.TemplateResponse(
        name="index.html", request=request, context={"lista_url_gs": url_gs}
    )


@app.post("/analisi")
def analisi(request: Request, url_input: str = Form(...)):
    """
    Gestisce il flusso principale dell'applicazione: parsing, recupero GS,
    valutazione singola e recupero statistiche del dominio.
    """

    # Inizializzazione pulita del dizionario di contesto per Jinja2.
    # In questo modo, se un passaggio fallisce, la pagina HTML avrà comunque dei valori
    # di fallback (//) e non andrà in crash.
    ctx: dict[str, Any] = {
        "out_html": "//",
        "out_testo_pulito": "//",
        "out_gs": "//",
        "precision_token": "//",
        "recall_token": "//",
        "f1_token": "//",
        "precision_rouge": "//",
        "recall_rouge": "//",
        "f1_rouge": "//",
        "precision_lev": "//",
        "recall_lev": "//",
        "f1_lev": "//",
        "precision_token_dom": "//",
        "recall_token_dom": "//",
        "f1_token_dom": "//",
        "precision_rouge_dom": "//",
        "recall_rouge_dom": "//",
        "f1_rouge_dom": "//",
        "precision_lev_dom": "//",
        "recall_lev_dom": "//",
        "f1_lev_dom": "//",
        "lista_url_gs": get_url_gs(),
        "log": [],
    }

    # PARSING
    data_parse, err_parse = api_request("GET", "/parse", params={"url": url_input})
    if data_parse:
        ctx["out_html"] = data_parse.get("html_text")
        ctx["out_testo_pulito"] = data_parse.get("parsed_text")
        ctx["log"].append("Parsing avvenuto correttamente")
    else:
        ctx["log"].append(f"ERRORE(parsing): {err_parse}")

    # GOLD STANDARD E VALUTAZIONE
    data_gs, err_gs = api_request("GET", "/gold_standard", params={"url": url_input})
    if data_gs:
        ctx["out_gs"] = data_gs.get("gold_text")
        ctx["log"].append("Gold standard ottenuto correttamente")

        # Se abbiamo sia il parsed_text che il gold_standard, calcoliamo le metriche
        if ctx["out_testo_pulito"] != "//":
            payload = {
                "parsed_text": ctx["out_testo_pulito"],
                "gold_text": ctx["out_gs"],
            }
            data_eval, err_eval = api_request("POST", "/evaluate", json=payload)

            if data_eval:
                ctx.update(
                    {
                        "precision_token": data_eval["token_level_eval"]["precision"],
                        "recall_token": data_eval["token_level_eval"]["recall"],
                        "f1_token": data_eval["token_level_eval"]["f1"],
                        "precision_rouge": data_eval["rouge_l_eval"]["precision"],
                        "recall_rouge": data_eval["rouge_l_eval"]["recall"],
                        "f1_rouge": data_eval["rouge_l_eval"]["f1"],
                        "precision_lev": data_eval["levenshtein_eval"]["precision"],
                        "recall_lev": data_eval["levenshtein_eval"]["recall"],
                        "f1_lev": data_eval["levenshtein_eval"]["f1"],
                    }
                )
                ctx["log"].append("Evaluation avvenuta correttamente")
            else:
                ctx["log"].append(f"ERRORE(evaluate): {err_eval}")
    else:
        # Differenziamo l'errore 404 (non nel GS) dagli errori critici
        if "HTTP 404" in (err_gs or ""):
            ctx["log"].append("NOTIFICA(gs): url non presente nel gold standard")
        else:
            ctx["log"].append(f"ERRORE(gs): {err_gs}")

    # VALUTAZIONE MEDIA DEL DOMINIO
    dominio = get_dominio_da_url(url_input)
    if not dominio:
        ctx["log"].append("ERRORE(evaluate dom): url non valido o non analizzabile")
    else:
        data_dom, err_dom = api_request(
            "GET", "/full_gs_eval", params={"domain": dominio}
        )
        if data_dom:
            ctx.update(
                {
                    "precision_token_dom": data_dom["token_level_eval"]["precision"],
                    "recall_token_dom": data_dom["token_level_eval"]["recall"],
                    "f1_token_dom": data_dom["token_level_eval"]["f1"],
                    "precision_rouge_dom": data_dom["rouge_l_eval"]["precision"],
                    "recall_rouge_dom": data_dom["rouge_l_eval"]["recall"],
                    "f1_rouge_dom": data_dom["rouge_l_eval"]["f1"],
                    "precision_lev_dom": data_dom["levenshtein_eval"]["precision"],
                    "recall_lev_dom": data_dom["levenshtein_eval"]["recall"],
                    "f1_lev_dom": data_dom["levenshtein_eval"]["f1"],
                }
            )
            ctx["log"].append("Evaluation dominio avvenuta correttamente")
        else:
            ctx["log"].append(f"ERRORE(evaluate dom): {err_dom}")

    # Passiamo l'intero dizionario di contesto scartato (**ctx) al template
    return templates.TemplateResponse(name="index.html", request=request, context=ctx)
