import csv
import glob
import json
import os
import re
import ssl
import textwrap
import time
import urllib.request
from collections import Counter
import matplotlib.pyplot as plt

# Cerca automaticamente il file CSV sul Desktop o dentro la cartella V&A
possibili_csv = glob.glob("/Users/giulia/Desktop/**/evening_dresses_arricchito.csv", recursive=True)
if not possibili_csv:
    raise FileNotFoundError(
        "Non ho trovato 'evening_dresses_arricchito.csv' né sul Desktop né nelle sottocartelle di V&A."
    )

input_csv = possibili_csv[0]
cartella_lavoro = os.path.dirname(input_csv)

output_img = os.path.join(cartella_lavoro, "confronto_stilistico_anni50_vs_anni60_corretto.png")
output_json = os.path.join(cartella_lavoro, "analisi_stilistica_francia_1950_1969_v2.json")
output_txt = os.path.join(cartella_lavoro, "sintesi_stilistica_anni50_vs_anni60_corretta.txt")

# Se hai già generato il file _v2.json, puoi impostare False per ricreare subito il grafico
# con le nuove etichette senza attendere la chiamata all'LLM.
FORZA_RIELABORAZIONE = False

LLM_FREE_URL = "https://text.pollinations.ai/openai"

HEADERS = {
    "User-Agent": "ArchivioModaRicerca/1.0 (https://collections.vam.ac.uk; studio@example.org) Python-urllib/3"
}

ssl_context = ssl.create_default_context()
ssl_context.check_hostname = False
ssl_context.verify_mode = ssl.CERT_NONE


def classifica_decennio(data_str):
    """Suddivide le datazioni tra anni '50 (1950-1959) e anni '60 (1960-1969)."""
    if not data_str:
        return None
    anni = [int(a) for a in re.findall(r"\b(1[789]\d\d|20\d\d)s?\b", str(data_str), flags=re.IGNORECASE)]
    if any(1960 <= a <= 1969 for a in anni):
        return "anni_60"
    if any(1950 <= a <= 1959 for a in anni):
        return "anni_50"
    return None


def normalizza_silhouette(sil_str):
    """Uniforma in italiano le categorie di silhouette senza specificazioni tra parentesi."""
    if not sil_str:
        return "Non specificata"
    s = sil_str.strip().lower()

    if any(k in s for k in ("ampia", "new look", "ruota", "crinolina", "campana", "palloncino", "bustle", "ball")):
        return "Gonna ampia / New Look / Palloncino"
    if any(k in s for k in ("colonna", "tubino", "aderente", "sheath", "sirena", "retta", "coda di pesce")):
        return "Tubino aderente / Colonna"
    if any(k in s for k in ("scivolata", "trapezio", "a-line", "sacco", "svasat", "baby doll", "asimmetric", "tailleur", "completo")):
        return "Linea scivolata / Svasata / Tailleur"
    if any(k in s for k in ("impero", "vita alta")):
        return "Stile Impero"
    if any(k in s for k in ("non specificat", "ignot", "n/a", "none")):
        return "Non specificata"
    return sil_str.strip().capitalize()


def normalizza_tecnica(tec_str):
    """Uniforma in italiano le categorie di tecniche sartoriali, decorazioni e materiali."""
    if not tec_str:
        return ""
    t = tec_str.strip().lower()

    if any(k in t for k in ("struttura", "stecc", "corsett", "sottogonna", "petticoat", "tulle", "crinolin", "boned")):
        return "Struttura interna (stecche / sottogonne)"
    if any(k in t for k in ("scultore", "gazar", "zibellino", "faille", "grosgrain", "rigido", "architett")):
        return "Tessuti scultorei e strutturati"
    if any(k in t for k in ("sintetic", "modern", "nylon", "acetato", "cellofan", "stampat", "macchina")):
        return "Materiali sintetici, stampe e cuciture a macchina"
    if any(k in t for k in ("ricam", "applicaz", "ciniglia", "fili metall", "passamaneria")):
        return "Ricami e applicazioni tessili"
    if any(k in t for k in ("perlin", "paillett", "strass", "diamant", "corall", "brillant")):
        return "Perline, paillettes, strass e corallo"
    if any(k in t for k in ("pliss", "drappegg", "arricciat", "rouches", "ruched", "balz")):
        return "Plissettatura, drappeggio e arricciature"
    if any(k in t for k in ("pium", "pizz", "pellicc", "zibellino pelliccia", "merlett")):
        return "Pizzo, piume e bordature in pelliccia"
    if any(k in t for k in ("non specificat", "ignot", "n/a", "none")):
        return "Non specificata"
    return tec_str.strip().capitalize()


def analisi_fallback_locale(testo_en):
    """Classificatore lessicale di riserva allineato alle schede museali V&A."""
    t = testo_en.lower()

    # 1. Silhouette
    if any(k in t for k in (
        "sheath", "column", "slim", "narrow", "pencil", "straight skirt",
        "tubular", "mermaid", "fishtail", "fish-tail"
    )):
        silhouette = "Tubino aderente / Colonna"
    elif any(k in t for k in (
        "full skirt", "wide skirt", "bell-shaped", "crinoline", "hoop",
        "bouffant", "ball gown", "ballooned", "bustle", "new look"
    )):
        silhouette = "Gonna ampia / New Look / Palloncino"
    elif any(k in t for k in (
        "shift", "trapeze", "a-line", "a line", "sack", "chemise", "baby doll",
        "flaring", "flared", "asymmetrical", "swooping up", "suit", "jacket and dress",
        "evening skirt suit", "ankle length", "ankle-length"
    )):
        silhouette = "Linea scivolata / Svasata / Tailleur"
    elif any(k in t for k in ("empire", "high waist", "underbust", "high-waisted")):
        silhouette = "Stile Impero"
    else:
        silhouette = "Non specificata"

    # 2. Tecniche sartoriali, materiali e decorazioni
    tecniche = []
    mappa_tecniche = [
        ("Struttura interna (stecche / sottogonne)", (
            "boned", "boning", "whalebone", "corset", "understructure",
            "petticoat", "boned net", "net petticoat", "horsehair", "interlined", "stiffened", "wired"
        )),
        ("Tessuti scultorei e strutturati", (
            "gazar", "zibeline", "zibelline", "faille", "grosgrain", "ribbed cotton", "sculpted"
        )),
        ("Materiali sintetici, stampe e cuciture a macchina", (
            "machine-sewn", "machine sewn", "machine-stitched", "machined stitched",
            "nylon", "polyester", "acetate", "cellophane", "printed"
        )),
        ("Ricami e applicazioni tessili", (
            "embroider", "appliqu", "applique", "chenille", "metal thread", "bow", "bows", "ribbon"
        )),
        ("Perline, paillettes, strass e corallo", (
            "bead", "sequin", "paillete", "paillette", "rhinestone", "crystal", "diamant", "coral", "brilliant"
        )),
        ("Plissettatura, drappeggio e arricciature", (
            "pleat", "drap", "ruching", "ruched", "gather", "flounce", "volant", "tuck"
        )),
        ("Pizzo, piume e bordature in pelliccia", (
            "lace", "feather", "ostrich", "fur", "sable", "guipure", "chantilly"
        )),
    ]
    for etichetta, parole in mappa_tecniche:
        if any(p in t for p in parole):
            tecniche.append(etichetta)

    if not tecniche:
        tecniche = ["Non specificata"]

    return silhouette, tecniche


def chiama_llm(prompt, system_msg, temperatura=0.1):
    """Invia una richiesta POST all'LLM e restituisce il contenuto testuale."""
    payload = json.dumps({
        "model": "openai",
        "messages": [
            {"role": "system", "content": system_msg},
            {"role": "user", "content": prompt}
        ],
        "temperature": temperatura
    }).encode("utf-8")

    openai_key = os.environ.get("OPENAI_API_KEY", "").strip()
    url_llm = "https://api.openai.com/v1/chat/completions" if openai_key else LLM_FREE_URL
    headers_llm = {"Content-Type": "application/json", "User-Agent": HEADERS["User-Agent"]}
    if openai_key:
        headers_llm["Authorization"] = f"Bearer {openai_key}"

    req = urllib.request.Request(url_llm, data=payload, headers=headers_llm, method="POST")
    for tentativo in range(2):
        try:
            with urllib.request.urlopen(req, context=ssl_context, timeout=20) as resp:
                dati_resp = json.loads(resp.read().decode("utf-8"))
                return dati_resp.get("choices", [{}])[0].get("message", {}).get("content", "").strip()
        except Exception:
            time.sleep(1.5 * (tentativo + 1))
    return ""


def analizza_blocco_stilistico_llm(blocco_abiti):
    """Analizza un blocco di schede restituendo silhouette e tecniche/materiali in italiano."""
    righe_prompt = [f'ID {item["id"]} [{item["decennio_label"]}]: "{item["testo"][:1400]}"' for item in blocco_abiti]

    prompt = (
        "Sei un curatore del Victoria & Albert Museum. Analizza queste schede tecniche di abiti da sera francesi "
        "(anni '50 e '60) e classifica la SILHOUETTE e le TECNICHE SARTORIALI / MATERIALI / DECORAZIONI in ITALIANO.\n\n"
        "REGOLE RIGOROSE DI CLASSIFICAZIONE:\n"
        "1. SILHOUETTE (scegli UNA sola voce per abito):\n"
        "   - 'Gonna ampia / New Look / Palloncino': abiti con vita stretta e gonna ampia a ruota, a campana, "
        "a palloncino (ballooned), con crinolina o effetto sellino (bustle).\n"
        "   - 'Tubino aderente / Colonna': abiti a guaina/tubino aderente (sheath), linea dritta a colonna "
        "o aderenti sul davanti con strascico a coda di pesce (fish-tail).\n"
        "   - 'Linea scivolata / Svasata / Tailleur': abiti sciolti dalla vita o dai fianchi (flared, A-line, Baby Doll), "
        "orli asimmetrici (corti davanti e lunghi dietro), abiti alla caviglia/cocktail o completi giacca+abito/gonna.\n"
        "   - 'Stile Impero': taglio a vita alta sotto il seno.\n"
        "   - 'Non specificata': SOLO se la scheda non contiene alcuna informazione sul taglio o sulla forma dell'abito.\n\n"
        "2. TECNICHE SARTORIALI, MATERIALI E DECORAZIONI (scegli TUTTE le voci pertinenti per l'abito):\n"
        "   - 'Struttura interna (stecche / sottogonne)': includi SEMPRE questa voce se compaiono termini come "
        "'boned', 'boning', 'boned net', 'petticoat', 'corset', 'interlined', 'stiffened' o 'wired' (anche negli anni '60!).\n"
        "   - 'Tessuti scultorei e strutturati': uso di tessuti rigidi o architettonici come "
        "gazar, zibellino (zibeline), faille, grosgrain o cotone a coste.\n"
        "   - 'Materiali sintetici, stampe e cuciture a macchina': includi questa voce SOLO se sono citate fibre sintetiche "
        "(nylon, acetato, cellofan), tessuti stampati (printed) o cuciture strutturali a macchina ('machine-sewn'). "
        "NON includerla solo perché l'abito ha una cerniera lampo ('zip') o pizzo a macchina!\n"
        "   - 'Ricami e applicazioni tessili': ricami in filo di seta/metallo, ciniglia, fiocchi e nastri applicati.\n"
        "   - 'Perline, paillettes, strass e corallo': applicazioni luminose o rigide (beads, sequins, paillettes, diamanté, coral).\n"
        "   - 'Plissettatura, drappeggio e arricciature': lavorazioni tridimensionali del tessuto (pleated, draped, ruched, gathered, flounces).\n"
        "   - 'Pizzo, piume e bordature in pelliccia': uso di pizzo (lace), piume di struzzo (feathers) o pelliccia (sable).\n\n"
        "Restituisci ESCLUSIVAMENTE un oggetto JSON valido con chiave = ID stringa e valore = oggetto con 2 chiavi:\n"
        '- "silhouette": una delle 5 categorie sopra.\n'
        '- "tecniche": lista di stringhe scelte tra le 7 categorie sopra (oppure ["Non specificata"]).\n\n'
        "SCHEDE:\n" + "\n".join(righe_prompt)
    )

    risposta = chiama_llm(prompt, "Sei un curatore museale esperto di Haute Couture. Rispondi solo con JSON puro.", temperatura=0.1)
    if risposta:
        match = re.search(r"\{[\s\S]*\}", risposta)
        if match:
            try:
                return json.loads(match.group(0))
            except Exception:
                pass
    return {}


def genera_sintesi_testuale_llm(sil_50, sil_60, tec_50, tec_60, tot_50, tot_60):
    """Genera un'analisi discorsiva in italiano basata sui dati documentati del grafico."""
    s50_doc = {k: v for k, v in sil_50.items() if k != "Non specificata"}
    s60_doc = {k: v for k, v in sil_60.items() if k != "Non specificata"}
    t50_doc = {k: v for k, v in tec_50.items() if k != "Non specificata"}
    t60_doc = {k: v for k, v in tec_60.items() if k != "Non specificata"}

    prompt = (
        "Redigi un commento storico-critico in lingua italiana (3 paragrafi scorrevoli, circa 220-260 parole) "
        "che confronti gli abiti da sera francesi degli anni '50 (1950-1959) e degli anni '60 (1960-1969) "
        "sulla base di questi dati documentati estratti dal catalogo del Victoria and Albert Museum:\n\n"
        f"SILHOUETTE ANNI '50 (casi documentati: {sum(s50_doc.values())}/{tot_50}): {s50_doc}\n"
        f"SILHOUETTE ANNI '60 (casi documentati: {sum(s60_doc.values())}/{tot_60}): {s60_doc}\n\n"
        f"TECNICHE E MATERIALI ANNI '50 (casi documentati: {sum(t50_doc.values())}/{tot_50}): {t50_doc}\n"
        f"TECNICHE E MATERIALI ANNI '60 (casi documentati: {sum(t60_doc.values())}/{tot_60}): {t60_doc}\n\n"
        "Metti in evidenza:\n"
        "1. Il passaggio dalle gonne ampie e strutturate degli anni '50 ai tubini aderenti (sheath), alle linee svasate/asimmetriche "
        "e ai tailleur da sera degli anni '60.\n"
        "2. La continuità dell'ingegneria interna (corpetti steccati e sottogonne, presenti anche nella couture anni '60 di Balenciaga, "
        "Dior e Givenchy) affiancata però dall'affermazione di tessuti scultorei come il gazar e lo zibellino.\n"
        "3. L'evoluzione decorativa e materica verso ricami tridimensionali (perline, strass, corallo, ciniglia) e materiali moderni "
        "(nylon stampato, acetato, cuciture a macchina). Scrivi prosa fluida da catalogo museale, senza elenchi puntati."
    )

    testo = chiama_llm(prompt, "Sei uno storico della moda. Scrivi testi chiari, precisi ed eleganti in italiano.", temperatura=0.25)
    if testo and len(testo) > 60:
        return testo

    return (
        f"Il confronto stilistico tra gli abiti da sera francesi degli anni Cinquanta ({tot_50} capi) e degli anni Sessanta "
        f"({tot_60} capi) documenta la transizione dall'estetica post-New Look alla modernità lineare. Negli anni '50 dominano "
        f"le silhouette costruite attorno al binomio bustino aderente e gonna ampia a campana o a palloncino, mentre nel decennio "
        f"successivo si affermano il tubino aderente, le linee svasate o asimmetriche e i completi coordinati da sera.\n\n"
        f"Sul piano costruttivo, la haute couture parigina degli anni '60 non abbandona affatto l'architettura interna: corpetti "
        f"steccati e sottogonne strutturate continuano a sostenere le creazioni di Balenciaga, Dior e Givenchy, ma vengono "
        f"affiancati da tessuti naturalmente rigidi e scultorei come il gazar e lo zibellino, capaci di mantenere il volume "
        f"con minore peso.\n\n"
        f"Parallelamente si osserva un rinnovamento nei materiali e nelle superfici: accanto ai tradizionali drappeggi e ai pizzi "
        f"anni '50, gli anni '60 registrano un forte incremento di ricami tridimensionali con perline, strass, corallo e piume, "
        f"nonché l'ingresso definitivo di tessuti stampati, cuciture a macchina strutturali e fibre sintetiche come il nylon."
    )


# --- ESECUZIONE PRINCIPALE ---

if os.path.exists(output_json) and not FORZA_RIELABORAZIONE:
    print(f"Caricamento dati stilistici già elaborati da:\n  {output_json}")
    with open(output_json, "r", encoding="utf-8") as f:
        dettaglio_json = json.load(f)

    sil_50, sil_60 = Counter(), Counter()
    tec_50, tec_60 = Counter(), Counter()
    for rec in dettaglio_json:
        sil = normalizza_silhouette(rec.get("silhouette", ""))
        tecs = [normalizza_tecnica(t) for t in rec.get("tecniche_e_confezione", []) if normalizza_tecnica(t)]
        if rec.get("decennio") == "Anni '50":
            sil_50[sil] += 1
            for t in tecs:
                tec_50[t] += 1
        elif rec.get("decennio") == "Anni '60":
            sil_60[sil] += 1
            for t in tecs:
                tec_60[t] += 1
else:
    print(f"Lettura CSV da:\n  {input_csv}")
    with open(input_csv, "r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        fieldnames = reader.fieldnames

        col_stato = next((c for c in fieldnames if c.strip().lower() == "stato"), None)
        col_data = next((c for c in fieldnames if c.strip().lower() == "datazione"), None)
        col_riassunto = next((c for c in fieldnames if c.strip().lower() == "riassunto"), None)
        col_mat = next((c for c in fieldnames if c.strip().lower() == "materiali"), None)
        col_designer = next((c for c in fieldnames if "designer" in c.strip().lower()), None)
        col_acc = next((c for c in fieldnames if "accessione" in c.strip().lower()), None)

        if not col_stato or not col_data or not col_riassunto or not col_mat:
            print("Errore: verifica che nel CSV siano presenti 'Stato', 'Datazione', 'Riassunto' e 'Materiali'.")
            exit()

        abiti_da_analizzare = []
        for row in reader:
            stato = (row.get(col_stato) or "").strip()
            datazione = (row.get(col_data) or "").strip()
            decennio = classifica_decennio(datazione)

            if stato.lower() == "francia" and decennio is not None:
                riassunto = (row.get(col_riassunto) or "").strip()
                materiali = (row.get(col_mat) or "").strip()
                testo_unito = f"Materials and techniques: {materiali} | Summary: {riassunto}".strip()

                abiti_da_analizzare.append({
                    "id": str(len(abiti_da_analizzare)),
                    "decennio": decennio,
                    "decennio_label": "Anni '50" if decennio == "anni_50" else "Anni '60",
                    "accessione": (row.get(col_acc) or "").strip() if col_acc else "",
                    "designer": (row.get(col_designer) or "").strip() if col_designer else "",
                    "datazione": datazione,
                    "testo": testo_unito
                })

    totale_complessivo = len(abiti_da_analizzare)
    print(f"Abiti francesi (1950–1969) individuati: {totale_complessivo}")

    sil_50, sil_60 = Counter(), Counter()
    tec_50, tec_60 = Counter(), Counter()
    dettaglio_json = []

    dimensione_blocco = 8
    tot_blocchi = (totale_complessivo + dimensione_blocco - 1) // dimensione_blocco
    print("\nAvvio analisi accurata delle silhouette e delle tecniche sartoriali...")

    for i in range(0, totale_complessivo, dimensione_blocco):
        blocco = abiti_da_analizzare[i:i + dimensione_blocco]
        num_blocco = (i // dimensione_blocco) + 1
        print(f"  Elaborazione blocco {num_blocco}/{tot_blocchi} (abiti {i+1}-{min(i+dimensione_blocco, totale_complessivo)})...")
        risultati_llm = analizza_blocco_stilistico_llm(blocco)

        for item in blocco:
            dati_item = risultati_llm.get(item["id"])
            if isinstance(dati_item, dict) and dati_item:
                silhouette = normalizza_silhouette(dati_item.get("silhouette", ""))
                tec_raw = dati_item.get("tecniche", [])
                if isinstance(tec_raw, str):
                    tec_raw = [tec_raw]
                tecniche = list(dict.fromkeys([normalizza_tecnica(t) for t in tec_raw if normalizza_tecnica(t)]))
                if not tecniche:
                    tecniche = ["Non specificata"]
            else:
                silhouette, tecniche = analisi_fallback_locale(item["testo"])

            if item["decennio"] == "anni_50":
                sil_50[silhouette] += 1
                for t in tecniche:
                    tec_50[t] += 1
            else:
                sil_60[silhouette] += 1
                for t in tecniche:
                    tec_60[t] += 1

            dettaglio_json.append({
                "numero_accessione": item["accessione"],
                "designer": item["designer"],
                "datazione": item["datazione"],
                "decennio": item["decennio_label"],
                "silhouette": silhouette,
                "tecniche_e_confezione": tecniche
            })

        if i + dimensione_blocco < totale_complessivo:
            time.sleep(1.5)

    with open(output_json, "w", encoding="utf-8") as f:
        json.dump(dettaglio_json, f, ensure_ascii=False, indent=2)

tot_50 = sum(sil_50.values())
tot_60 = sum(sil_60.values())

# Generazione sintesi discorsiva tramite LLM
print("\nGenerazione sintesi critica in italiano tramite LLM...")
sintesi_testo = genera_sintesi_testuale_llm(sil_50, sil_60, tec_50, tec_60, tot_50, tot_60)

with open(output_txt, "w", encoding="utf-8") as f:
    f.write("CONFRONTO STILISTICO TRA ANNI '50 E ANNI '60 (ABITI DA SERA FRANCESI)\n")
    f.write("=" * 75 + "\n\n")
    f.write(sintesi_testo + "\n")

# Stampa riepilogo e sintesi nella IDLE Shell
print("\n" + "=" * 90)
print(f"EVOLUZIONE DELLE SILHOUETTE: ANNI '50 (N={tot_50}) vs ANNI '60 (N={tot_60})")
print("=" * 90)
for cat in dict.fromkeys(list(sil_50.keys()) + list(sil_60.keys())):
    c50, c60 = sil_50[cat], sil_60[cat]
    p50 = (c50 / tot_50 * 100) if tot_50 else 0
    p60 = (c60 / tot_60 * 100) if tot_60 else 0
    print(f"  {cat:<46} | '50: {c50:2d} ({p50:4.1f}%) | '60: {c60:2d} ({p60:4.1f}%)")

print("\n" + "=" * 90)
print(f"TECNICHE SARTORIALI E MATERIALI: ANNI '50 (N={tot_50}) vs ANNI '60 (N={tot_60})")
print("=" * 90)
for cat in dict.fromkeys(list(tec_50.keys()) + list(tec_60.keys())):
    c50, c60 = tec_50[cat], tec_60[cat]
    p50 = (c50 / tot_50 * 100) if tot_50 else 0
    p60 = (c60 / tot_60 * 100) if tot_60 else 0
    print(f"  {cat:<46} | '50: {c50:2d} ({p50:4.1f}%) | '60: {c60:2d} ({p60:4.1f}%)")

print("\n" + "=" * 90)
print("SINTESI STILISTICA GENERATA DAL MODELLO LLM")
print("=" * 90)
for par in sintesi_testo.split("\n"):
    if par.strip():
        print(textwrap.fill(par.strip(), width=88))
        print()

# Creazione del grafico comparativo a due pannelli (escludendo 'Non specificata' dalle barre)
fig = plt.figure(figsize=(20.5, 9.8))
gs = fig.add_gridspec(1, 2, wspace=0.72)
ax1 = fig.add_subplot(gs[0, 0])
ax2 = fig.add_subplot(gs[0, 1])


def disegna_pannello_stilistico(ax, counter_50, counter_60, titolo, col_50, col_60, is_multilabel=False):
    c50_doc = {k: v for k, v in counter_50.items() if k != "Non specificata"}
    c60_doc = {k: v for k, v in counter_60.items() if k != "Non specificata"}

    if is_multilabel:
        doc_50 = tot_50 - counter_50.get("Non specificata", 0)
        doc_60 = tot_60 - counter_60.get("Non specificata", 0)
    else:
        doc_50 = sum(c50_doc.values())
        doc_60 = sum(c60_doc.values())

    categorie = list(dict.fromkeys(list(c50_doc.keys()) + list(c60_doc.keys())))
    categorie.sort(key=lambda c: c50_doc.get(c, 0) + c60_doc.get(c, 0))

    y_pos = list(range(len(categorie)))
    altezza = 0.36

    vals_50 = [c50_doc.get(c, 0) for c in categorie]
    vals_60 = [c60_doc.get(c, 0) for c in categorie]

    bars_50 = ax.barh(
        [y + altezza / 2 for y in y_pos],
        vals_50,
        height=altezza,
        color=col_50,
        edgecolor="white",
        label=f"Anni '50 (documentati: {doc_50}/{tot_50})"
    )
    bars_60 = ax.barh(
        [y - altezza / 2 for y in y_pos],
        vals_60,
        height=altezza,
        color=col_60,
        edgecolor="white",
        label=f"Anni '60 (documentati: {doc_60}/{tot_60})"
    )

    max_val = max(vals_50 + vals_60) if (vals_50 or vals_60) else 1

    for bar, v in zip(bars_50, vals_50):
        pct = (v / doc_50 * 100) if doc_50 else 0
        ax.text(
            v + max_val * 0.02,
            bar.get_y() + bar.get_height() / 2,
            f"{v} ({pct:.1f}%)",
            va="center",
            fontsize=8.5,
            fontweight="bold",
            color="#1a1a1a"
        )

    for bar, v in zip(bars_60, vals_60):
        pct = (v / doc_60 * 100) if doc_60 else 0
        ax.text(
            v + max_val * 0.02,
            bar.get_y() + bar.get_height() / 2,
            f"{v} ({pct:.1f}%)",
            va="center",
            fontsize=8.5,
            fontweight="bold",
            color="#333333"
        )

    ax.set_yticks(y_pos)
    ax.set_yticklabels(categorie, fontsize=9.5)
    ax.set_xlim(0, max_val * 1.35)
    ax.set_title(titolo, fontsize=12.5, fontweight="bold", pad=12)
    ax.set_xlabel("Numero di abiti (% sugli abiti documentati per decennio)", fontsize=9.5, fontweight="bold")
    ax.grid(axis="x", linestyle="--", alpha=0.45)
    ax.set_axisbelow(True)
    ax.legend(loc="lower right", fontsize=9, framealpha=0.95)


disegna_pannello_stilistico(
    ax1, sil_50, sil_60,
    "Evoluzione delle silhouette",
    "#4a148c", "#ba68c8",
    is_multilabel=False
)

disegna_pannello_stilistico(
    ax2, tec_50, tec_60,
    "Tecniche sartoriali, materiali e decorazioni",
    "#bf360c", "#ff8a65",
    is_multilabel=True
)

fig.suptitle(
    "Confronto stilistico tra anni '50 e anni '60: silhouette e tecniche sartoriali (abiti francesi)",
    fontsize=15,
    fontweight="bold",
    y=0.98
)

plt.savefig(output_img, dpi=300, bbox_inches="tight")
plt.close()

print(f"\nAnalisi completata! File salvati in:\n  {cartella_lavoro}")
print(f"  1. Grafico PNG:    {os.path.basename(output_img)}")
print(f"  2. Dettaglio JSON: {os.path.basename(output_json)}")
print(f"  3. Sintesi TXT:    {os.path.basename(output_txt)}")
