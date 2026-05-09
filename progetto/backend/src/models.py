from pydantic import BaseModel


class ParseResponse(BaseModel):
    """Schema di output per i risultati del parsing di un singolo URL."""

    url: str
    domain: str
    title: str
    html_text: str
    parsed_text: str


class DomainsResponse(BaseModel):
    """Schema di output per l'elenco dei domini supportati dal sistema."""

    domains: list[str]


class GoldStandardEntry(BaseModel):
    """Rappresenta una singola voce all'interno del dataset Gold Standard."""

    url: str
    domain: str
    title: str
    html_text: str
    gold_text: str


class FullGoldStandardResponse(BaseModel):
    """Schema di output che racchiude l'intero Gold Standard di un dominio."""

    gold_standard: list[GoldStandardEntry]


class UrlAndHtmlPayload(BaseModel):
    """Payload di richiesta contenente un URL e il relativo codice HTML grezzo."""

    url: str
    html_text: str


class TextsToEvaluatePayload(BaseModel):
    """Payload di richiesta per il confronto diretto tra due testi."""

    parsed_text: str
    gold_text: str


class EvalMetrics(BaseModel):
    """Struttura standard per i punteggi delle metriche di valutazione."""

    precision: float
    recall: float
    f1: float


class EvaluationResponse(BaseModel):
    """Schema di output completo contenente i risultati di tutte le metriche."""

    token_level_eval: EvalMetrics
    rouge_l_eval: EvalMetrics
    levenshtein_eval: EvalMetrics
