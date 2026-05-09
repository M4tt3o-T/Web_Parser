import re


def maschera_displaystyle(testo: str) -> str:
    """
    Sostituisce i blocchi LaTeX `{\displaystyle ... }` con un token segnaposto,
    gestendo il bilanciamento delle parentesi graffe annidate.

    Questa operazione evita che le metriche di valutazione vengano distorte
    dalla sintassi o dalla punteggiatura interna alle formule matematiche.

    Args:
        testo (str): Il testo grezzo da cui estrarre le formule.

    Returns:
        str: Il testo con le formule matematiche oscurate dal token
        ' tokenformulamatematica '.
    """
    risultato = []
    i = 0
    lunghezza = len(testo)
    marker = r"{\displaystyle"

    while i < lunghezza:
        # Trova l'indice della prossima occorrenza del marker
        start_idx = testo.find(marker, i)

        if start_idx == -1:
            # Nessun altro blocco trovato: aggiungi tutto il
            # testo rimanente in un colpo solo
            risultato.append(testo[i:])
            break

        # Aggiungi in blocco tutto il testo che precede il marker
        risultato.append(testo[i:start_idx])

        conteggio_graffe = 0
        # Inizia a contare le graffe esattamente dall'inizio del blocco trovato
        for j in range(start_idx, lunghezza):
            if testo[j] == "{":
                conteggio_graffe += 1
            elif testo[j] == "}":
                conteggio_graffe -= 1

            if conteggio_graffe == 0:
                risultato.append(" tokenformulamatematica ")
                i = j + 1
                break
        else:
            # Se il blocco è troncato senza graffa di chiusura, ripristina la prima
            # parentesi graffa e fai ripartire la ricerca dal carattere successivo.
            risultato.append(testo[start_idx])
            i = start_idx + 1

    return "".join(risultato)


def pulisci_testo(testo: str) -> str:
    """
    Pulisce e normalizza una stringa di testo per prepararla all'estrazione
    dei token e al calcolo delle metriche di valutazione.

    Esegue il masking delle formule LaTeX, converte in minuscolo, rimuove
    la punteggiatura (sintassi Markdown inclusa) e normalizza gli spazi.

    Args:
        testo (str): Il testo grezzo da processare.

    Returns:
        str: Il testo normalizzato. Restituisce una stringa vuota se l'input
        è nullo o vuoto.
    """
    if not testo:
        return ""

    testo_mascherato = maschera_displaystyle(testo)
    testo_pulito = testo_mascherato.lower()

    # Rimuoviamo la punteggiatura e i caratteri speciali sostituendoli con uno spazio
    # (e non con stringa vuota) per evitare la fusione accidentale di parole adiacenti.
    # Nota: la classe \w include nativamente l'underscore, quindi lo intercettiamo ed
    # eliminiamo esplicitamente aggiungendo `|_` alla regex.
    testo_pulito = re.sub(r"[^\w\s]|_", " ", testo_pulito)

    testo_pulito = re.sub(r"\s+", " ", testo_pulito)

    return testo_pulito.strip()


if __name__ == "__main__":
    # Testo di prova
    testo = """
    # TITOLO_PRINCIPALE: L'era del Web 3.0!
    
    > "Questo è un test... davvero 'utile'?" (Sì/No)
    
    * Lista puntata con  doppi   spazi
    - [Link a caso](https://www.apple.com)
    
    | Spec_Tecnica | Valore |
    |:---|---:|
    | Caffè\tEspresso | 2,50 |
    | RAM | 16GB |
    
    **Nota_Bene**: L'estrazione deve essere al 100% pulita!
    
    Formula: {\displaystyle \psi (t)=e^{-iHt/\hbar }\psi (0).}
    Formula finta: {1 + 1 = 3}
    """

    print("Testo originale:")
    print(testo)
    print("-" * 30)
    print("Testo pulito:")
    print(pulisci_testo(testo))
