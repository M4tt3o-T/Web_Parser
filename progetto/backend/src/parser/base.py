from crawl4ai import AsyncWebCrawler, BrowserConfig, CrawlerRunConfig, CacheMode
from progetto.backend.src.models import ParseResponse
import re
from urllib.parse import urlparse


class ParserBase:
    """
    Classe base per i parser di dominio. Definisce le configurazioni
    standard del web crawler e i metodi comuni per l'estrazione e la
    pulizia del testo. Progettata per essere estesa dai parser specifici.
    """

    def __init__(self) -> None:
        # Abilitiamo JS per garantire il rendering di pagine dinamiche anche se
        # operiamo in modalità headless.
        self.browser_cfg = BrowserConfig(headless=True, java_script_enabled=True)

        # Configuriamo il crawler per un'estrazione focalizzata
        # esclusivamente sul testo.
        # Bypassiamo la cache per evitare dati stantii ed escludiamo tutti i link e
        # media esterni per velocizzare drasticamente il processo di download.
        self.crawler_cfg = CrawlerRunConfig(
            cache_mode=CacheMode.BYPASS,
            stream=False,
            exclude_external_images=True,
            exclude_social_media_links=True,
            exclude_internal_links=True,
            exclude_external_links=True,
        )

    def clean_text(self, text: str) -> str:
        """
        Metodo base per la pulizia del testo markdown.
        Deve essere sovrascritto dalle classi figlie per
        gestire il rumore e le peculiarità strutturali di ogni dominio.

        Args:
            text (str): Il testo grezzo generato dal crawler.

        Returns:
            str: Il testo base privato degli spazi bianchi iniziali e finali.
        """
        return text.strip() if text else ""

    def trova_titolo(self, text: str) -> str:
        """
        Estrae il titolo principale scansionando il testo markdown alla
        ricerca di intestazioni di livello 1 o 2 (# o ##).

        Args:
            text (str): Il testo markdown generato dal crawler.

        Returns:
            str: Il titolo pulito, oppure una stringa di fallback se non trovato.
        """
        righe = text.split("\n")
        for riga in righe:
            pr = riga.strip()
            if pr.startswith("# ") or pr.startswith("## "):
                # Rimuove pattern residui come [1](url) che spesso sporcano i titoli
                titolo_pulito = re.sub(r"\[\d+\]\(.*?\)", "", pr)
                return titolo_pulito.replace("#", "").strip()

        return "Titolo non trovato"

    async def get_data(self, url: str) -> ParseResponse:
        """
        Esegue il crawling asincrono della pagina web, processa i risultati
        e popola il modello dati di output.

        Args:
            url (str): L'URL della pagina web da analizzare.

        Returns:
            ParseResponse: Un'istanza del modello Pydantic contenente i dati estratti
            (url, dominio, titolo, html grezzo e testo markdown pulito).

        Raises:
            RuntimeError: Se il crawler fallisce il download o il parsing della pagina.
        """
        async with AsyncWebCrawler(config=self.browser_cfg) as crawler:
            result = await crawler.arun(url=url, config=self.crawler_cfg)

        if not result.success:
            # Solleviamo un'eccezione esplicita invece di restituire oggetti parziali
            raise RuntimeError(
                f"Errore nel parsing dell'URL {url}: {result.error_message}"
            )

        # Estrazione pulita del dominio
        dominio = urlparse(url).netloc

        testo_pulito = self.clean_text(result.markdown)
        titolo = self.trova_titolo(result.markdown)

        # Restituisce direttamente il modello popolato, delegando eventuali errori di
        # validazione dei tipi direttamente a Pydantic
        return ParseResponse(
            url=url,
            domain=dominio,
            title=titolo,
            html_text=result.html,
            parsed_text=testo_pulito,
        )
