from progetto.backend.src.parser.base import ParserBase
import re
import asyncio


class HistParser(ParserBase):
    """
    Parser specializzato per il dominio history.state.gov.
    Gestisce i documenti storici governativi, estraendo il contenuto principale
    ed eliminando sezioni di navigazione, note a piè di pagina e metadata.
    """

    def __init__(self) -> None:
        super().__init__()

        # Target mirato: intestazioni, blocchi di contenuto testuale, dati e tabelle
        self.crawler_cfg.css_selector = "h1, .content, #pocom-data, table"

        # Esclusione di elementi di navigazione, piè di pagina, form di ricerca e
        # rimandi a note usando selettori CSS
        self.crawler_cfg.excluded_selector = (
            "figure, .sidebar, .hatnote, .ambox, .infobox, nav, #note, .navigation, "
            ".shortdescription, .reflist, .mw-editsection, .wp-caption, sup, #fn, "
            ".thumb, .image, img, .references, .citation, .gallery, .footnote, "
            ".breadcrumbs, .top-nav, #side-nav, header, footer, "
            ".search-form, a[href*='#fn'], .tei-head1, [id^='fn: ']"
        )

    def clean_text(self, text: str) -> str:
        """
        Pulisce il testo markdown specifico dei documenti storici.
        Implementa una logica di estrazione che scarta il testo precedente
        al primo titolo, ignora i sottotitoli successivi e preserva le tabelle.

        Args:
            text (str): Il testo markdown grezzo generato dal crawler.

        Returns:
            str: Il testo pulito e formattato, separato da doppi a capo.
        """
        if not text:
            return ""

        # Rimozione dei link (conservando il testo visibile)
        text = re.sub(r"\[\d+\]\(https?://[^\)]+\)", "", text)
        text = re.sub(r"\[(.*?)\]\([^\)]+\)", r"\1", text)

        righe = text.split("\n")
        righe_pulite = []

        trovato_titolo_iniziale = False

        # Keyword che indicano la fine del contenuto rilevante
        stop_sections = [
            "## footnotes",
            "## policies",
            "## contact",
            "## topics",
            "## learn more",
            "## department history",
            "1. source:",
            "↩",
        ]

        for riga in righe:
            r = riga.strip()
            if not r:
                continue

            # Scarta la sintassi di separazione delle tabelle markdown
            if "| ---" in r:
                continue

            # Ignoriamo tutto finché non incontriamo il primo titolo
            if not trovato_titolo_iniziale:
                if r.startswith("# ") or r.startswith("## "):
                    trovato_titolo_iniziale = True
                    continue
                else:
                    continue

            # Ignoriamo eventuali sottotitoli successivi al primo
            if r.startswith("# ") or r.startswith("## "):
                continue

            # Interrompiamo la lettura se incontriamo una sezione di stop
            if any(r.lower().startswith(s) or s in r.lower() for s in stop_sections):
                break

            pulito = r.replace("[edit]", "").strip()

            # Preserviamo le righe delle tabelle
            if "|" in pulito:
                righe_pulite.append(pulito)
            else:
                # Rimozione di ulteriori reference testuali
                pulito = re.sub(r"\[+[\d\s,]+\]+", "", pulito)
                if pulito:
                    righe_pulite.append(pulito)

        return "\n\n".join(righe_pulite).strip()

    def is_valid(self, url: str) -> bool:
        """
        Verifica che l'URL sia un documento valido e non la homepage del dominio.

        Args:
            url (str): L'URL da validare.

        Returns:
            bool: True se l'URL è processabile, False altrimenti.
        """
        # Pulizia preventiva dell'URL
        url_pulito = url.lower().strip()

        if url_pulito == "https://history.state.gov/":
            return False

        return True


# Blocco di Test
async def main() -> None:
    hp = HistParser()
    test_url = "https://history.state.gov/milestones/1937-1945/pearl-harbor"

    if hp.is_valid(test_url):
        try:
            pagina = await hp.get_data(test_url)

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
