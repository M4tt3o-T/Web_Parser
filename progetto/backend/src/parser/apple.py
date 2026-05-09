from progetto.backend.src.parser.base import ParserBase
import re
import asyncio


class AppleParser(ParserBase):
    """
    Parser specializzato per il dominio www.apple.com.
    Gestisce le pagine di prodotto, policy e servizi Apple, scartando il layout
    grafico, i video promozionali, le gallerie interattive e i menu di navigazione.
    """

    def __init__(self) -> None:
        super().__init__()

        # Esclusione di elementi multimediali, note a piè di pagina legali, caroselli e
        # bottoni di acquisto.
        self.crawler_cfg.excluded_selector = (
            "nav, img, video, picture, footer, audio, track, button, input, "
            "[class*='reports-list'], [class^='section-sosumi-text'], "
            "[class*='image-caption'], [class^='icon-copy'], [class*='modal'], "
            "[id^='products-reports-gallery-item'], [class^='fade-gallery-sosumi'], "
            "[class^='trade-in'], [class^='section section-upgraders'], "
            "[class^='section section-contrast'], [class^='section section-incentive'],"
            "[class^='section section-values'], [class^='section section-index'], "
            "[class*='section section-environment'], [role='columnheader'], "
            "[aria-label*='Live'], [aria-label*='Audio'], [aria-label*='Subtitles'], "
            "[id='table-16']"
        )

    def clean_text(self, text: str) -> str:
        """
        Pulisce il testo markdown estratto dalle pagine Apple.
        Ignora le sezioni promozionali, le etichette dei player
        multimediali e le call-to-action all'acquisto.

        Args:
            text (str): Il testo markdown grezzo generato dal crawler.

        Returns:
            str: Il testo pulito e normalizzato.
        """
        if not text:
            return ""

        # Rimozione dei link (conservando il testo visibile)
        text = re.sub(r"\[\d+\]\(https?://[^\)]+\)", "", text)
        text = re.sub(r"\[(.*?)\]\([^\)]+\)", r"\1", text)

        righe = text.split("\n")
        righe_pulite = []

        trovato_titolo_iniziale = False

        stop = [
            "CBPR",
            "PRP",
            "Product image",
            "Live",
            "Subtitles",
            "elapsed",
            "remaning",
            "Audio",
            "Buy",
            "Watch The film",
        ]

        for riga in righe:
            r = riga.strip()
            if not r:
                continue

            # Ignoriamo tutto fino al primo titolo
            if not trovato_titolo_iniziale:
                if r.startswith("# ") or r.startswith("## "):
                    trovato_titolo_iniziale = True
                    continue
                else:
                    continue

            # Scartiamo eventuali intestazioni successive per appiattire il testo
            if r.startswith("# ") or r.startswith("## "):
                continue

            # Interrompiamo se incontriamo termini tipici dei player multimediali
            if any(r.lower().startswith(s) or s in r.lower() for s in stop):
                break

            righe_pulite.append(r)

        return "\n".join(righe_pulite).strip()

    def is_valid(self, url: str) -> bool:
        """
        Verifica che l'URL sia processabile, scartando la home page principale.
        """
        url_pulito = url.lower().strip()

        if url_pulito == "https://www.apple.com/":
            return False

        return True


# --- Blocco di Test ---
async def main() -> None:
    ap = AppleParser()
    test_url = "https://www.apple.com/apple-one/"

    if ap.is_valid(test_url):
        try:
            pagina = await ap.get_data(test_url)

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
