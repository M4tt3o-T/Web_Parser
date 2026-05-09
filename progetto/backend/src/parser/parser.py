from urllib.parse import urlparse

from progetto.backend.src.parser.wikipedia import WikiParser
from progetto.backend.src.parser.history import HistParser
from progetto.backend.src.parser.imdb import ImdbParser
from progetto.backend.src.parser.apple import AppleParser

# Mappatura statica dei parser
PARSERS_SUPPORTATI = {
    "en.wikipedia.org": WikiParser,
    "history.state.gov": HistParser,
    "www.imdb.com": ImdbParser,
    "www.apple.com": AppleParser,
}


async def parse_json(url: str) -> dict[str, str]:
    """
    Esegue il parsing completo di una pagina web e formatta i risultati
    nello schema JSON richiesto dalle specifiche dell'API.

    Args:
        url (str): L'URL della pagina web da elaborare.

    Returns:
        dict[str, str]: Un dizionario contenente i metadati estratti
        (url, domain, title, html_text) e il testo pulito (parsed_text).

    Raises:
        ValueError: Se il dominio estratto dall'URL non è supportato.
    """

    dominio = urlparse(url).netloc

    ParserClass = PARSERS_SUPPORTATI.get(dominio)

    if not ParserClass:
        raise ValueError(f"Dominio non supportato per il parsing: {dominio}")

    parser = ParserClass()

    # Recupero del modello Pydantic popolato dal parser
    model = await parser.get_data(url)

    # Costruzione del payload di risposta garantendo lo schema esatto
    return {
        "url": model.url,
        "domain": model.domain,
        "title": model.title,
        "html_text": model.html_text,
        "parsed_text": model.parsed_text,
    }


async def parse_html(url: str, html: str) -> dict[str, str]:
    """
    Esegue il parsing completo di una pagina web partendo dall'html fornito
    e formatta i risultati nello schema JSON richiesto dalle specifiche dell'API.

    Args:
        url (str): L'URL della pagina web da elaborare.
        html (str): L'HTML della pagina web da elaborare

    Returns:
        dict[str, str]: Un dizionario contenente i metadati estratti
        (url, domain, title, html_text) e il testo pulito (parsed_text).

    Raises:
        ValueError: Se il dominio estratto dall'URL non è supportato.
    """

    dominio = urlparse(url).netloc

    ParserClass = PARSERS_SUPPORTATI.get(dominio)

    if not ParserClass:
        raise ValueError(f"Dominio non supportato per il parsing: {dominio}")

    parser = ParserClass()

    # Recupero del modello Pydantic popolato dal parser
    raw_string = f"raw:{html}"
    model = await parser.get_data(raw_string)

    # Costruzione del payload di risposta garantendo lo schema esatto
    return {
        "url": model.url,
        "domain": dominio,
        "title": model.title,
        "html_text": model.html_text,
        "parsed_text": model.parsed_text,
    }
