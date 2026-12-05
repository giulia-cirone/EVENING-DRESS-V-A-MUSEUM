import glob
import json
import os
import re
import ssl
import time
import urllib.request
from collections import Counter

# Cerca automaticamente il file JSON v3 generato dallo script precedente
possibili_json = glob.glob("/Users/giulia/Desktop/**/analisi_indossatrici_francia_1950_1969_v3.json", recursive=True)
if not possibili_json:
    raise FileNotFoundError(
        "Non ho trovato 'analisi_indossatrici_francia_1950_1969_v3.json'. "
        "Assicurati di aver eseguito prima lo script del grafico!"
    )

file_json_analisi = possibili_json[0]
cartella_lavoro = os.path.dirname(file_json_analisi)
file_output_commento = os.path.join(cartella_lavoro, "commento_grafico_anni50_vs_anni60.txt")

LLM_FREE_URL = "https://text.pollinations.ai/openai"

HEADERS = {
    "User-Agent": "ArchivioModaRicerca/1.0 (https://collections.vam.ac.uk; studio@example.org) Python-urllib/3"
}

ssl_context = ssl.create_default_context()
ssl_context.check_hostname = False
ssl_context.verify_mode = ssl.CERT_NONE


def classifica_decennio(data_str):
    if not data_str:
        return None
    anni = [int(a) for a in re.findall(r"\b(1[789]\d\d|20\d\d)s?\b", str(data_str), flags=re.IGNORECASE)]
    if any(1960 <= a <= 1969 for a in anni):
        return "anni_60"
    if any(1950 <= a <= 1959 for a in anni):
        return "anni_50"
    return None


def costruisci_riepilogo_statistico(record_totali):
    """Calcola le stesse identiche metriche mostrate nel grafico finale."""
    ruoli_50, ruoli_60 = Counter(), Counter()
    occ_50, occ_60 = Counter(), Counter()

    for rec in record_totali:
        dec = classifica_decennio(rec.get("datazione", ""))
        r = rec.get("posizione_sociale_ruolo", "Non specificato")
        o = rec.get("occasione_uso", "Non specificata")
        if dec == "anni_50":
            ruoli_50[r] += 1
            occ_50[o] += 1
        elif dec == "anni_60":
            ruoli_60[r] += 1
            occ_60[o] += 1

    tot_50 = sum(ruoli_50.values())
    tot_60 = sum(ruoli_60.values())

    # Esclude "Non specificato/a" per allinearsi alle % sui casi documentati del grafico
    r50_doc = {k: v for k, v in ruoli_50.items() if k != "Non specificato"}
    r60_doc = {k: v for k, v in ruoli_60.items() if k != "Non specificato"}
    tot_r50_doc = sum(r50_doc.values())
    tot_r60_doc = sum(r60_doc.values())

    o50_doc = {k: v for k, v in occ_50.items() if k != "Non specificata"}
    o60_doc = {k: v for k, v in occ_60.items() if k != "Non specificata"}
    tot_o50_doc = sum(o50_doc.values())
    tot_o60_doc = sum(o60_doc.values())

    righe = [
        f"CAMPIONE TOTALE: {tot_50 + tot_60} abiti da sera francesi (Anni '50: N={tot_50}; Anni '60: N={tot_60}).\n",
        f"1. POSIZIONE SOCIALE, RUOLO O PROFESSIONE (casi documentati: '50 = {tot_r50_doc}/{tot_50} | '60 = {tot_r60_doc}/{tot_60}):"
    ]

    tutte_cat_ruoli = sorted(
        set(r50_doc.keys()) | set(r60_doc.keys()),
        key=lambda c: r50_doc.get(c, 0) + r60_doc.get(c, 0),
        reverse=True
    )
    for cat in tutte_cat_ruoli:
        c50, c60 = r50_doc.get(cat, 0), r60_doc.get(cat, 0)
        p50 = (c50 / tot_r50_doc * 100) if tot_r50_doc else 0
        p60 = (c60 / tot_r60_doc * 100) if tot_r60_doc else 0
        righe.append(f"   - {cat}: Anni '50 = {c50} ({p50:.1f}%) | Anni '60 = {c60} ({p60:.1f}%)")

    righe.append(
        f"\n2. OCCASIONI D'USO PIÙ FREQUENTI (casi documentati: '50 = {tot_o50_doc}/{tot_50} | '60 = {tot_o60_doc}/{tot_60}):"
    )
    tutte_cat_occ = sorted(
        set(o50_doc.keys()) | set(o60_doc.keys()),
        key=lambda c: o50_doc.get(c, 0) + o60_doc.get(c, 0),
        reverse=True
    )
    for cat in tutte_cat_occ:
        c50, c60 = o50_doc.get(cat, 0), o60_doc.get(cat, 0)
        p50 = (c50 / tot_o50_doc * 100) if tot_o50_doc else 0
        p60 = (c60 / tot_o60_doc * 100) if tot_o60_doc else 0
        righe.append(f"   - {cat}: Anni '50 = {c50} ({p50:.1f}%) | Anni '60 = {c60} ({p60:.1f}%)")

    return "\n".join(righe)


def genera_commento_con_llm(tabella_dati):
    """Invia i dati aggregati del grafico all'LLM per produrre un commento storico e analitico."""
    prompt = (
        "Sei uno storico della moda e curatore museale (specializzato nella collezione di Haute Couture parigina "
        "del Victoria & Albert Museum). Ti vengono forniti i dati esatti rappresentati in un grafico comparativo a barre "
        "intitolato 'Confronto tra anni '50 e anni '60: profilo sociale e occasioni d'uso (abiti francesi)'.\n\n"
        "DATI DEL GRAFICO (calcolati sui casi documentati per ciascun decennio):\n"
        f"{tabella_dati}\n\n"
        "Scrivi un commento approfondito, chiaro e ben strutturato in ITALIANO (adatto a una tesi o a un catalogo museale) "
        "articolato nei seguenti punti:\n"
        "1. **Sintesi generale dell'evoluzione (1950-1969):** Cosa racconta a colpo d'occhio il grafico sul passaggio "
        "tra i due decenni e sulla composizione del campione documentato.\n"
        "2. **Analisi del profilo sociale (Pannello sinistro):** Commenta voce per voce i cambiamenti tra anni '50 e anni '60 "
        "(rapporto tra Aristocrazia/Nobiltà, Alta borghesia/Socialite, Diplomazia/Politica, Spettacolo e Moda), "
        "citando i numeri e le percentuali esatte.\n"
        "3. **Analisi delle occasioni d'uso (Pannello destro):** Commenta voce per voce l'evoluzione dei contesti d'uso "
        "(dal cerimoniale formale, ricevimenti ufficiali e balli di gala anni '50 verso cene formali, party, stagioni mondane "
        "e archivi/sfilate anni '60), citando i valori del grafico.\n"
        "4. **Nota metodologica sul campione:** Spiega brevemente il significato del rapporto tra abiti documentati e "
        "totale degli abiti catalogati nei due decenni (perché negli anni '60 la documentazione archivistica sulle indossatrici "
        "tende a essere più sintetica rispetto agli anni '50)."
    )

    payload = json.dumps({
        "model": "openai",
        "messages": [
            {
                "role": "system",
                "content": "Sei un autorevole storico della moda. Scrivi in italiano accademico ma scorrevole, basandoti rigorosamente sui numeri forniti."
            },
            {"role": "user", "content": prompt}
        ],
        "temperature": 0.3
    }).encode("utf-8")

    openai_key = os.environ.get("OPENAI_API_KEY", "").strip()
    url_llm = "https://api.openai.com/v1/chat/completions" if openai_key else LLM_FREE_URL
    headers_llm = {"Content-Type": "application/json", "User-Agent": HEADERS["User-Agent"]}
    if openai_key:
        headers_llm["Authorization"] = f"Bearer {openai_key}"

    req = urllib.request.Request(url_llm, data=payload, headers=headers_llm, method="POST")
    for tentativo in range(3):
        try:
            with urllib.request.urlopen(req, context=ssl_context, timeout=45) as resp:
                dati_resp = json.loads(resp.read().decode("utf-8"))
                testo = dati_resp.get("choices", [{}])[0].get("message", {}).get("content", "").strip()
                if testo:
                    return testo
        except Exception as e:
            print(f"Tentativo {tentativo + 1} non riuscito ({e}), nuovo tentativo...")
            time.sleep(2.0 * (tentativo + 1))

    return "Errore: impossibile contattare il servizio LLM al momento. Riprova tra qualche secondo."


# --- ESECUZIONE ---
print(f"Lettura dati da:\n  {file_json_analisi}\n")
with open(file_json_analisi, "r", encoding="utf-8") as f:
    record_totali = json.load(f)

riepilogo = costruisci_riepilogo_statistico(record_totali)
print("DATI ESTRATTI DAL GRAFICO:")
print("-" * 75)
print(riepilogo)
print("-" * 75)
print("\nGenerazione del commento tramite LLM in corso...\n")

commento = genera_commento_con_llm(riepilogo)

print("=" * 75)
print("COMMENTO AL GRAFICO")
print("=" * 75)
print(commento)
print("=" * 75)

with open(file_output_commento, "w", encoding="utf-8") as f_out:
    f_out.write("RIEPILOGO DATI DEL GRAFICO\n")
    f_out.write("=" * 75 + "\n")
    f_out.write(riepilogo + "\n\n")
    f_out.write("COMMENTO CRITICO E STORICO\n")
    f_out.write("=" * 75 + "\n")
    f_out.write(commento + "\n")

print(f"\nCommento salvato con successo in:\n  {file_output_commento}")
