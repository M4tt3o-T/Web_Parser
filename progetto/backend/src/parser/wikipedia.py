from progetto.backend.src.parser.base import ParserBase
import re
import asyncio


class WikiParser(ParserBase):
    """
    Parser specializzato per il dominio en.wikipedia.org.
    Estende ParserBase per gestire la struttura specifica del DOM di MediaWiki
    e pulire il testo dai tipici artefatti (citazioni, tabelle, sezioni finali).
    """

    def __init__(self) -> None:
        super().__init__()

        # Etraiamo solo il titolo principale e il corpo del testo
        self.crawler_cfg.css_selector = "#firstHeading, #mw-content-text"

        # Esclusione del rumore tipico di Wikipedia per snellire il parsing
        self.crawler_cfg.excluded_selector = (
            "figure, .sidebar, .hatnote, .ambox, .infobox, .navbox, note, "
            ".shortdescription, .reflist, .metadata, .mw-editsection, .wp-caption, "
            ".thumb, .image, img, .references, .citation, .gallery, theader"
        )

    def clean_text(self, text: str) -> str:
        """
        Pulisce il testo markdown estratto da Wikipedia, rimuovendo link testuali,
        citazioni, tabelle e troncando le sezioni bibliografiche finali.

        Args:
            text (str): Il testo markdown grezzo generato dal crawler.

        Returns:
            str: Il testo pulito e normalizzato.
        """
        if not text:
            return ""

        # Pulizia strutturale tramite Regex
        text = re.sub(r"\[\(https?://.*?\"Edit section.*?\)+\]", "", text)
        text = re.sub(r"\[\d+\]", "", text)
        text = re.sub(r"\[\s*\]\([^\)]+\)", "", text)
        # Conserviamo il testo visibile dei link markdown e scartiamo l'URL
        text = re.sub(r"\[\[(.*?)\]\]\([^\)]+\)", r"\1", text)
        text = re.sub(r"\[(.*?)\]\([^\)]+\)", r"\1", text)

        righe = text.split("\n")

        # Sezioni dopo le quali interrompere l'estrazione
        stop_sections = [
            "## notable people",
            "## references",
            "## bibliography",
            "## see also",
            "## notes",
            "## external links",
        ]

        # Rimozione della prima riga se rappresenta il titolo già estratto altrove
        if righe and righe[0].strip().startswith("# "):
            righe = righe[1:]

        # Filtraggio per riga (Rimozione tabelle in formato Markdown)
        righe_senza_tabelle = []
        for riga in righe:
            # Le tabelle in Markdown usano il carattere '|'. Le scartiamo in blocco.
            if "|" not in riga:
                pulito = riga.replace("[edit]", "")
                righe_senza_tabelle.append(pulito)

        # Assemblaggio finale e troncamento
        righe_pulite = []
        for riga in righe_senza_tabelle:
            temp = riga.strip()

            # Interrompiamo la lettura se raggiungiamo i blocchi bibliografici
            if temp.lower() in stop_sections:
                break

            # Rimozione di ulteriori blocchi di citazioni multiple
            temp = re.sub(r"\[+[\d\s,]+\]+", "", temp)

            if temp:
                righe_pulite.append(temp)

        return "\n".join(righe_pulite).strip()

    def is_valid(self, url: str) -> bool:
        """
        Verifica che l'URL appartenga a una pagina enciclopedica valida,
        escludendo la pagina principale.

        Args:
            url (str): L'URL da validare.

        Returns:
            bool: True se l'URL è processabile, False altrimenti.
        """
        url_pulito = url.lower().strip()

        if "main_page" in url_pulito:
            return False

        return True


# Blocco di Test
async def main() -> None:
    wp = WikiParser()
    test_url = "https://en.wikipedia.org/wiki/Quantum_mechanics"

    if wp.is_valid(test_url):
        try:
            pagina = await wp.get_data(test_url)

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
