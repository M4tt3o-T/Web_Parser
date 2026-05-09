from progetto.backend.src.parser.base import ParserBase
from crawl4ai.extraction_strategy import JsonCssExtractionStrategy
import asyncio
import re


class ImdbParser(ParserBase):
    """
    Parser specializzato per il dominio www.imdb.com.
    Gestisce la struttura DOM dinamica del sito utilizzando
    strategie di estrazione mirate, injection JS  e
    un filtraggio del rumore visivo e multimediale.
    """

    def __init__(self) -> None:
        super().__init__()

        # Schema JSON-CSS per forzare l'estrazione specifica della trama
        # bypassando il rumore circostante
        schema = {
            "name": "IMDb Plot",
            "baseSelector": "main",
            "fields": [
                {
                    "name": "trama",
                    "selector": "div[data-testid='storyline-plot-summary'] "
                    ".ipc-html-content-inner-div",
                    "type": "text",
                }
            ],
        }

        # Attendiamo il caricamento dei container principali nel DOM prima di agire
        self.crawler_cfg.wait_for = "main.ipc-page-wrapper, [data-testid='Storyline']"

        # Ritardo iniziale per dare tempo alla landing page di assestarsi
        self.crawler_cfg.delay_before_landing_page_access = 5.0

        # Ignoriamo gli iframe pubblicitari o di terze parti per
        # alleggerire l'estrazione
        self.crawler_cfg.process_iframes = False

        # Manteniamo la struttura HTML intatta (necessario affinché il
        # JsonCssExtractionStrategy funzioni)
        self.crawler_cfg.only_text = False

        # Assegniamo la strategia di estrazione creata precedentemente
        self.crawler_cfg.extraction_strategy = JsonCssExtractionStrategy(schema)

        # Script JS personalizzato per scorrere progressivamente la pagina e
        # cliccare sui pulsanti "Vedi altro" per caricare tutti i contenuti nascosti.
        scroll_and_click_js = """
            const scrollInterval = setInterval(() => {
                window.scrollBy(0, 500); // Scorre di 500px alla volta
            }, 200);

            // Cerca e clicca il pulsante "Load More"
            const loadMoreInterval = setInterval(() => {
                let loadMoreBtn = document.querySelector('.ipc-see-more__button');
                if (loadMoreBtn) {
                    loadMoreBtn.click();
                }
            }, 1000);

            // Ferma gli intervalli dopo 10 secondi (regola in base
            // alla lunghezza della pagina)
            setTimeout(() => {
                clearInterval(scrollInterval);
                clearInterval(loadMoreInterval);
            }, 10000);
            """
        # Iniettiamo lo script
        self.crawler_cfg.js_code = [scroll_and_click_js]

        # Attendiamo 12 secondi prima di prelevare l'HTML,
        # dando il tempo allo script JS (10s) di completare
        # l'esecuzione più un margine di 2s per il rendering finale.
        self.crawler_cfg.delay_before_return_html = 12.0

        # Attiva le misure anti-bot e tenta di chiudere in
        # automatico i banner dei cookie
        self.crawler_cfg.magic = True

        # Filtra i blocchi di testo spazzatura con meno di 5 parole
        self.crawler_cfg.word_count_threshold = 5

        # Istruisce il crawler a rimuovere dinamicamente modali e overlay
        # prima dell'estrazione
        self.crawler_cfg.remove_overlay_elements = True

        # Esclusione dell'interfaccia utente
        self.crawler_cfg.excluded_selector = (
            "button, .ipc-btn, .ipc-icon, img, alt, svg, [data-testid^='hero-rating'], "
            ".ipc-lockup-overlay, [data-testid='hero-subnav-bar-left-drawer'], "
            "[data-testid*='shoveler'], #morelikethis, #relatedinterests, "
            ".ipc-ad, figcaption, [class*='icon-link'], [class^='ipc-responsive'], "
            "[data-testid='videos-section'], [data-testid^='title-pc'], "
            "[data-testid^='Photos'], [data-tetsid='rating-histogram'], "
            "[data-testid='UserReviews'], [data-testid='MoreLikeThis'], "
            "[data-testid='RelatedInterests'], [data-testid^='faq'], "
            "[data-test-id*='right-rail'], [data-testid='contribution'], "
            "[class*='recently-viewed-items'], [class^='imdb-footer'], "
            "[data-testid^='top-picks'], .ipc-simple-select__container, "
            "[data-testid='more-from-section'], [class*='pro-upsell__link'], "
            "[class='ipc-image'], [class^='ipc-boolean'], .ipc-voting, "
            "[data-testid='reviews-author'], [data-testid='plot-xs_to_m'], "
            "[class*='ipc-html-content-button'], [data-testid*='read-all'], "
            "[data-testid='plot-l']"
        )

    def trova_titolo(self, text: str) -> str:
        """
        Estrae il titolo o costruisce un titolo composito
        basandosi sulle intestazioni markdown recuperate.

        Args:
            text (str): Il testo markdown generato dal crawler.

        Returns:
            str: Il titolo processato.
        """
        righe = text.split("\n")
        titoli = [riga.strip("# ").strip() for riga in righe if riga.startswith("#")]

        if not titoli:
            return "Senza Titolo"

        parole_generiche = [
            "biografia",
            "biography",
            "filmografia",
            "storia",
            "interpreti e troupe",
            "cast",
            "trama",
            "curiosità",
            "domande frequenti",
            "recensioni degli utenti",
        ]

        # Se il primo titolo è un titolo generico di sezione, lo combiniamo
        # con il secondo titolo disponibile per dare contesto.
        primo_titolo = titoli[0].lower()
        if any(p in primo_titolo for p in parole_generiche) and len(titoli) > 1:
            return f"{titoli[1]} - {titoli[0]}"

        return titoli[0]

    def clean_text(self, text: str) -> str:
        """
        Pulisce il testo e rimuove duplicati accidentali e sezioni non pertinenti.

        Args:
            text (str): Il testo markdown grezzo.

        Returns:
            str: Il testo pulito e normalizzato.
        """
        if not text:
            return ""

        text = re.sub(r"\[\d+\]\(https?://[^\)]+\)", "", text)
        text = re.sub(r"\[(.*?)\]\([^\)]+\)", r"\1", text)

        righe = text.split("\n")
        righe_pulite = []

        trovato_titolo_iniziale = False
        stop_sections = [
            "### Foto",
            "### Video",
            "### Altre pagine da esplorare",
            "### Visti di recente",
            "### I più visti",
            "Modifica",
            "SPONSORED",
        ]

        for riga in righe:
            r = riga.strip()
            if not r:
                continue

            # Salta tutto fino al primo titolo
            if not trovato_titolo_iniziale:
                if r.startswith("# ") or r.startswith("## "):
                    trovato_titolo_iniziale = True
                    continue
                else:
                    continue

            # Scarta eventuali intestazioni successive
            if r.startswith("# ") or r.startswith("## "):
                continue

            # Interrompi se incontriamo le sezioni di coda della pagina
            if any(r.lower().startswith(s) or s in r.lower() for s in stop_sections):
                break

            # Normalizzazione per la verifica di duplicati adiacenti
            r_confronto = r.replace("*", "").strip().lower()

            if righe_pulite:
                ultima_inserita_normalizzata = (
                    righe_pulite[-1].replace("*", "").strip().lower()
                )
                if r_confronto == ultima_inserita_normalizzata:
                    continue

            righe_pulite.append(r)

        return "\n".join(righe_pulite).strip()

    def is_valid(self, url: str) -> bool:
        """
        Verifica che l'URL sia processabile, scartando la home page di IMDb.
        """
        if "tt_nv_home" in url.lower():
            return False
        return True


# Blocco di test
async def main() -> None:
    ip = ImdbParser()
    test_url = "https://www.imdb.com/title/tt0111161/trivia/"

    if ip.is_valid(test_url):
        try:
            pagina = await ip.get_data(test_url)

            print("\nTitolo:")
            print(pagina.title)
            print("\nTesto:")
            print(pagina.parsed_text)
            print("---------------")
        except Exception as e:
            print(f"Errore durante l'estrazione: {e}")
    else:
        print("URL non valido")


if __name__ == "__main__":
    asyncio.run(main())
