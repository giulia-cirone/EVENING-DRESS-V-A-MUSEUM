import glob
import os


def trova_cartella_lavoro():
    """Individua automaticamente la cartella del progetto sul Desktop / V&A."""
    file_trovati = glob.glob("/Users/giulia/Desktop/**/evening_dresses_arricchito.csv", recursive=True)
    if file_trovati:
        return os.path.dirname(file_trovati[0])
    cartella_va = "/Users/giulia/Desktop/V&A"
    return cartella_va if os.path.exists(cartella_va) else "/Users/giulia/Desktop"


cartella_lavoro = trova_cartella_lavoro()
file_readme_md = os.path.join(cartella_lavoro, "README.md")
file_readme_txt = os.path.join(cartella_lavoro, "README.txt")

contenuto_readme_aggiornato = """# Analisi della collezione di Abiti da Sera del Victoria and Albert Museum (V&A)

Progetto di analisi dati e storia del costume dedicato agli abiti da sera conservati presso il **Victoria and Albert Museum** di Londra (783 abiti da sera), con un approfondimento specifico sulla produzione di alta moda francese realizzata tra il **1950 e il 1969**.

---

## Obiettivi e percorso metodologico

1. **Analisi esplorativa dell'archivio complessivo:** mappatura della distribuzione geografica, dell'andamento cronologico per decenni e dei designer più ricorrenti (con individuazione degli abiti privi di attribuzione). Dai risultati preliminari è emerso che, oltre al Regno Unito (46,7%), la Francia rappresenta il secondo nucleo più rilevante della collezione (41,4%, pari a 324 capi), raggiungendo il massimo picco quantitativo proprio nei decenni 1950 e 1960 (rispettivamente 61 abiti francesi su 104 totali negli anni '50 e 71 abiti francesi su 134 totali negli anni '60, per un complesso di 132 capi). Questa evidenza strutturale ha motivato la scelta di concentrare l'analisi successiva sull'alta moda francese del ventennio 1950–1969.
2. **Arricchimento del catalogo:** integrazione dei dati di base con le schede tecniche ufficiali del museo (*Object history*, *Summary*, *Materials and techniques* e *Physical description*) tramite abbinamento sul numero di accessione.
3. **Mappatura biografica dei designer principali:** individuazione dei 20 couturier più ricorrenti nell'archivio e ricostruzione del loro profilo biografico (luogo di nascita, nazione principale di attività e periodo di carriera).
4. **Analisi dell'alta moda francese (1950–1969):**
   - studio dei materiali tessili e decorativi più utilizzati;
   - profilazione sociale delle indossatrici e analisi delle occasioni d'uso più frequenti;
   - confronto diacronico tra gli anni Cinquanta (1950–1959) e gli anni Sessanta (1960–1969) per committenza, occasioni d'uso, evoluzione delle silhouette e tecniche sartoriali.
5. **Validazione storico-critica e affinamento dei parametri (Fase di revisione):**
   - **Verifica qualitativa sul campione:** confronto diretto tra i grafici iniziali generati automaticamente e le schede catalografiche originali del V&A, individuando distorsioni dovute alla ricerca lessicale grezza (falso positivo della *confezione a macchina* negli anni '50 causato dalla presenza delle cerniere lampo; scambio tra *mostre museali postume* e *sfilate/occasioni d'uso*; confusione tra *donatori/collezionisti* come Cecil Beaton o gli stilisti stessi e *indossatrici*; sottostima delle strutture interne steccate negli anni '60 e della componente diplomatica).
   - **Ricalibrazione del prompt LLM e dei classificatori:** introduzione di regole di deduzione storica e contestuale (distinzione tra chi indossa e chi dona/colleziona, priorità alla diplomazia prima della nobiltà per figure come Lady Gladwyn, Baronne de Courcel e Mrs Walther Moreira Salles, esclusione delle esposizioni museali postume, isolamento delle strutture interne *stecche/sottogonne* e dei tessuti scultorei come *gazar* e *zibellino*).
   - **Normalizzazione sui casi documentati:** rimozione delle barre *"Non specificato/a"* dai grafici comparativi per calcolare le percentuali reali sui singoli decenni documentati, evidenziando il sorpasso dell'*Alta borghesia e Socialite* negli anni '60 (43,5%), l'affermazione delle *linee scivolate/svasate/tailleur* (57,6%) e la crescita di *perline, paillettes, strass e corallo* (43,1%).
6. **Sintesi divulgativa:** generazione automatica di relazioni critiche in lingua italiana e di un report HTML navigabile offline aggiornato con le nuove scoperte.

---

## Fonti dei dati

- **Victoria and Albert Museum (V&A) Collections API** (`api.vam.ac.uk/v2`): dati catalografici, descrizioni fisiche, materiali, tecniche e storia degli oggetti.
- **Wikidata API & Wikipedia API:** dati biografici, luoghi di nascita, sedi di attività e cronologia delle carriere dei designer.
- **Elaborazione semantica via LLM:** estrazione, classificazione storica e traduzione in italiano di materiali, ruoli sociali, occasioni d'uso, silhouette e tecniche di confezione.

---

## Struttura dei file del progetto

### 1. Dataset principali (CSV)
- `evening_dresses_iniziale.csv`: dataset iniziale ottenuto dall'API del V&A Museum.
- `evening_dresses_pulito.csv`: dataset ripulito con le informazioni essenziali dei capi.
- `evening_dresses_arricchito.csv`: dataset completo arricchito con le colonne *Materiali*, *Storia dell'oggetto* e *Riassunto*.

### 2. Dati strutturati e sintesi testuali (JSON e TXT)
- `dati biografici 20 designer più diffusi.json`: dati biografici (luogo di nascita, nazione di attività, periodo di carriera) dei 20 stilisti più frequenti nell'archivio.
- `analisi_indossatrici_francia_1950_1969.json` / `analisi_indossatrici_francia_1950_1969_v3.json`: classificazione per singolo abito francese (1950–1969) di posizione sociale/ruolo e occasione d'uso (versione `v3` depurata da donatori, collezionisti e mostre postume).
- `analisi_stilistica_francia_1950_1969.json` / `analisi_stilistica_francia_1950_1969_v2.json`: classificazione stilistica per singolo abito francese (1950–1969) relativa a silhouette e tecniche sartoriali/costruttive (versione `v2` con parametri affinati).
- `descrizione_indossatrici_e_occasioni.txt`: sintesi discorsiva iniziale in italiano su committenza, profilo sociale e occasioni d'uso.
- `commento_grafico_anni50_vs_anni60.txt`: commento storico-critico aggiornato sui dati depurati del confronto sociale e delle occasioni d'uso tra anni '50 e anni '60.
- `sintesi_stilistica_anni50_vs_anni60.txt` / `sintesi_stilistica_anni50_vs_anni60_corretta.txt`: sintesi critica in italiano sull'evoluzione delle silhouette e delle tecniche di confezione tra anni '50 e anni '60.

### 3. Visualizzazioni e Tabelle (PNG / JPG)

**Fase 1 — Composizione generale dell'archivio (analisi esplorativa iniziale)**
- `provenienza geografica.png`: grafico a torta sulla distribuzione geografica complessiva dell'archivio (Regno Unito 46,7%, Francia 41,4%, Stati Uniti 4,7%, Italia 3,2%, ecc.).
- `datazione archivio.png`: istogramma impilato per decenni (dal 1760 al 2010) con suddivisione per provenienza geografica, allineato ai criteri cronologici delle analisi successive (61 abiti francesi nel 1950 e 71 nel 1960, con picco complessivo di 134 capi nel decennio 1960).
- `designer più frequenti.png`: grafico a barre orizzontali sui 20 designer più ricorrenti e sul peso degli abiti senza designer assegnato (*Ignoti / Unknown*: 130 capi su 783, pari al 16,6%, su un totale di 225 designer distinti censiti).

**Fase 2 — Approfondimento biografico, materiali e analisi preliminare Francia 1950–1969**
- `tabella_top20_designer.png`: tabella riepilogativa dei 20 designer più frequenti dell'archivio con luogo di nascita, nazione di attività e periodo di carriera.
- `materiali_francia_1950_1969.png`: grafico a torta dei materiali più impiegati negli abiti francesi (1950–1969).
- `indossatrici_e_occasioni_francia_1950_1969.png`: grafici a barre orizzontali preliminari su posizione sociale/professione e occasioni d'uso (1950–1969).
- `confronto tra anni 50 e anni 60.png`: primo confronto comparativo tra 1950–1959 (61 abiti) e 1960–1969 (71 abiti) su profilo sociale e occasioni d'uso.
- `confronto_stilistico_anni50_vs_anni60.png`: primo confronto comparativo tra 1950–1959 (61 abiti) e 1960–1969 (71 abiti) su silhouette e tecniche sartoriali.

**Fase 3 — Visualizzazioni raffinate sui casi documentati (parametri storico-critici aggiornati)**
- `7. confronto tra anni 50 e anni 60_accurato.jpg`: confronto diacronico aggiornato su profilo sociale e occasioni d'uso reali (calcolato sui casi documentati: 43/61 negli anni '50 e 23/71 negli anni '60 per i profili; 44/61 e 19/71 per le occasioni), depurato da collezionisti e mostre museali.
- `8.confronto_stilistico_anni50_vs_anni60_accurato.jpg`: confronto stilistico aggiornato su silhouette e tecniche costruttive (calcolato sui casi documentati: 42/61 negli anni '50 e 33/71 negli anni '60 per le silhouette; 56/61 e 58/71 per tecniche e materiali), con etichette normalizzate e recupero delle strutture interne (*stecche / sottogonne*).

### 4. Report finali (HTML)
- `report_evening_dresses_v&am.html`: prima versione del report HTML navigabile offline.
- `report_evening_dresses_v&am_aggiornato.html`: report HTML finale autonomo (con CSS interno e grafici incorporati in Base64) aggiornato con i nuovi indicatori depurati (1950–1969), i grafici accurati della Fase 3 e la sezione di approfondimento storico-critico sul confronto tra i due decenni.

---

## Requisiti e utilizzo

- **Linguaggio:** Python 3.x (eseguibile tramite IDLE su macOS o da terminale).
- **Librerie richieste:** moduli standard di Python (`csv`, `json`, `urllib`, `re`, `html`, `collections`, `textwrap`, `ssl`, `time`, `glob`, `base64`, `os`) e `matplotlib` per la generazione dei grafici e delle tabelle.
- **Ordine consigliato di esecuzione:**
  1. Analisi esplorativa iniziale dell'archivio (`provenienza geografica.png`, `datazione archivio.png`, `designer più frequenti.png`).
  2. Estrazione biografica dei 20 designer più frequenti (`dati biografici 20 designer più diffusi.json` e relativa tabella).
  3. Arricchimento del CSV con i dati V&A (*Materiali*, *Storia dell'oggetto*, *Riassunto*).
  4. Prima analisi dei materiali, delle indossatrici/occasioni e del confronto stilistico anni '50 vs anni '60.
  5. Rielaborazione accurata con prompt LLM affinato per profilo sociale/occasioni (`analisi_indossatrici_francia_1950_1969_v3.json`, `7. confronto tra anni 50 e anni 60_accurato.jpg`) e generazione del relativo commento critico (`commento_grafico_anni50_vs_anni60.txt`).
  6. Rielaborazione accurata per silhouette e tecniche sartoriali (`analisi_stilistica_francia_1950_1969_v2.json`, `8.confronto_stilistico_anni50_vs_anni60_accurato.jpg`, `sintesi_stilistica_anni50_vs_anni60_corretta.txt`).
  7. Aggiornamento automatico della pagina finale `report_evening_dresses_v&am_aggiornato.html` e del file `README.md`.
"""

with open(file_readme_md, "w", encoding="utf-8") as f_md:
    f_md.write(contenuto_readme_aggiornato.strip() + "\n")

with open(file_readme_txt, "w", encoding="utf-8") as f_txt:
    f_txt.write(contenuto_readme_aggiornato.strip() + "\n")

print("README aggiornato con successo!")
print(f"  - Versione Markdown: {file_readme_md}")
print(f"  - Versione Testo:    {file_readme_txt}")
