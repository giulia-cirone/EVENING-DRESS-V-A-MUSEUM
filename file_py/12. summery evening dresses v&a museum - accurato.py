import base64
import glob
import json
import os
import re
from collections import Counter


def trova_file_piu_recente(pattern):
    risultati = glob.glob(f"/Users/giulia/Desktop/**/{pattern}", recursive=True)
    if not risultati:
        return None
    risultati.sort(key=os.path.getmtime, reverse=True)
    return risultati[0]


# 1. Ricerca automatica dei file nella cartella di lavoro (Desktop / V&A)
file_html_orig = trova_file_piu_recente("report_evening_dresses_v&am.html")
if not file_html_orig:
    raise FileNotFoundError("Non ho trovato 'report_evening_dresses_v&am.html' sul Desktop o nella cartella V&A.")

cartella_lavoro = os.path.dirname(file_html_orig)
file_html_aggiornato = os.path.join(cartella_lavoro, "report_evening_dresses_v&am_aggiornato.html")

# Cerca il JSON più recente per ciascuna delle due analisi (qualunque sia il suffisso)
file_json_sociale = trova_file_piu_recente("*analisi_indossatrici*.json")
file_json_stile = trova_file_piu_recente("*analisi_stilistica*.json")

# Cerca i due nuovi grafici con i nomi esatti (sia .png che .jpg/.jpeg)
img_sociale_path = trova_file_piu_recente("*confronto tra anni 50 e anni 60_accurato.*")
img_stile_path = trova_file_piu_recente("*confronto_stilistico_anni50_vs_anni60_accurato.*")

txt_commento_sociale = trova_file_piu_recente("*commento_grafico*.txt")
txt_commento_stile = trova_file_piu_recente("*sintesi_stilistica*.txt")

if not img_sociale_path or not img_stile_path:
    raise FileNotFoundError(
        "Non ho trovato uno o entrambi i grafici:\n"
        "  - '7. confronto tra anni 50 e anni 60_accurato'\n"
        "  - '8.confronto_stilistico_anni50_vs_anni60_accurato'\n"
        "Verifica che siano salvati sul Desktop o dentro la cartella V&A."
    )


def immagine_a_base64(percorso_img):
    estensione = os.path.splitext(percorso_img)[1].lower()
    mime_type = "image/jpeg" if estensione in (".jpg", ".jpeg") else "image/png"
    with open(percorso_img, "rb") as img_file:
        b64_str = base64.b64encode(img_file.read()).decode("utf-8")
    return f"data:{mime_type};base64,{b64_str}"


def formatta_testo_in_html(testo_grezzo):
    """Converte i paragrafi e il grassetto Markdown (**testo**) in tag HTML puliti."""
    paragrafi_html = []
    for riga in testo_grezzo.strip().split("\n"):
        riga = riga.strip()
        if not riga or set(riga) <= {"=", "-"}:
            continue
        riga = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", riga)
        paragrafi_html.append(f"<p>{riga}</p>")
    return "\n                ".join(paragrafi_html)


# 2. Calcolo dei nuovi indicatori aggregati (con fallback ai valori esatti dei grafici 7 e 8)
if file_json_sociale and os.path.exists(file_json_sociale):
    with open(file_json_sociale, "r", encoding="utf-8") as f:
        dati_sociali = json.load(f)
    cont_ruoli, cont_occ = Counter(), Counter()
    for rec in dati_sociali:
        r = rec.get("posizione_sociale_ruolo", "Non specificato")
        o = rec.get("occasione_uso", "Non specificata")
        if r != "Non specificato":
            cont_ruoli[r] += 1
        if o != "Non specificata":
            cont_occ[o] += 1
    top_ruolo, n_ruolo = cont_ruoli.most_common(1)[0]
    top_occ, n_occ = cont_occ.most_common(1)[0]
else:
    top_ruolo, n_ruolo = "Alta borghesia e Socialite", 25
    top_occ, n_occ = "Ballo e Serata di gala", 29

if file_json_stile and os.path.exists(file_json_stile):
    with open(file_json_stile, "r", encoding="utf-8") as f:
        dati_stilistici = json.load(f)
    cont_sil, cont_tec = Counter(), Counter()
    for rec in dati_stilistici:
        s = rec.get("silhouette", "Non specificata")
        if s != "Non specificata":
            cont_sil[s] += 1
        for t in rec.get("tecniche_e_confezione", []):
            if t != "Non specificata":
                cont_tec[t] += 1
    top_sil, n_sil = cont_sil.most_common(1)[0]
    top_tec, n_tec = cont_tec.most_common(1)[0]
else:
    top_sil, n_sil = "Linea scivolata / Svasata / Tailleur", 27
    top_tec, n_tec = "Struttura interna (stecche / sottogonne)", 81

# 3. Lettura dei testi di commento (se presenti su disco) o fallback allineato ai nuovi grafici
if txt_commento_sociale and os.path.exists(txt_commento_sociale):
    with open(txt_commento_sociale, "r", encoding="utf-8") as f:
        contenuto = f.read()
    if "COMMENTO CRITICO E STORICO" in contenuto:
        contenuto = contenuto.split("COMMENTO CRITICO E STORICO", 1)[1]
    html_commento_sociale = formatta_testo_in_html(contenuto)
else:
    html_commento_sociale = """
                <p>
                    L'analisi raffinata del profilo delle committenti restituisce un quadro storicamente
                    accurato dell'alta moda parigina tra il 1950 e il 1969. Negli anni Cinquanta prevale
                    l'<strong>Aristocrazia e Nobiltà</strong> (39,5% dei casi documentati, 17 abiti) seguita
                    dall'<strong>Alta borghesia e Socialite</strong> (34,9%, 15 abiti) e dalla
                    <strong>Diplomazia e Politica</strong> (14,0%, 6 abiti). Negli anni Sessanta si verifica il
                    sorpasso dell'<strong>Alta borghesia e Socialite</strong> (43,5%, 10 abiti) sull'aristocrazia
                    tradizionale (30,4%, 7 abiti), mentre la presenza diplomatica resta stabile (13,0%) e cresce
                    l'auto-rappresentazione legata al mondo della moda (8,7%).
                </p>
                <p>
                    Sul piano delle occasioni d'uso, negli anni Cinquanta dominano nettamente il
                    <strong>Ballo e Serata di gala</strong> (47,7%, 21 abiti) e i <strong>Ricevimenti ufficiali / Corte</strong>
                    (15,9%, 7 abiti). Negli anni Sessanta, pur restando centrale il gran gala (42,1%), la voce
                    <strong>Cena formale, Party e Stagioni mondane</strong> raggiunge la parità (42,1%, 8 abiti),
                    mentre i ricevimenti di corte scendono al 5,3% e aumentano i capi provenienti direttamente
                    da <strong>Sfilata / Archivio di Maison</strong> (10,5%).
                </p>
    """

if txt_commento_stile and os.path.exists(txt_commento_stile):
    with open(txt_commento_stile, "r", encoding="utf-8") as f:
        contenuto_stile = f.read()
    if "=" * 20 in contenuto_stile:
        contenuto_stile = contenuto_stile.split("=" * 20, 1)[1]
    html_commento_stile = formatta_testo_in_html(contenuto_stile)
else:
    html_commento_stile = """
                <p>
                    Il confronto stilistico evidenzia una rivoluzione netta nelle proporzioni: negli anni Cinquanta
                    predominano la <strong>Gonna ampia / New Look / Palloncino</strong> (45,2% dei casi documentati,
                    19 abiti) e il <strong>Tubino aderente / Colonna</strong> (35,7%, 15 abiti). Negli anni Sessanta
                    la silhouette ampia crolla al 9,1% (3 abiti), lasciando il campo alla <strong>Linea scivolata /
                    Svasata / Tailleur</strong> che balza dal 19,0% al <strong>57,6%</strong> (19 abiti), affiancata
                    dalla tenuta del tubino aderente (33,3%, 11 abiti).
                </p>
                <p>
                    Sul fronte costruttivo e materico, la <strong>Struttura interna (stecche / sottogonne)</strong>
                    resta fondamentale anche negli anni Sessanta (presente nel <strong>51,7%</strong> dei capi
                    documentati, 30 abiti, contro il 91,1% degli anni '50), mentre crollano le plissettature e i
                    drappeggi tradizionali (dal 62,5% al 15,5%). Di contro, esplodono le decorazioni tridimensionali
                    come <strong>Perline, paillettes, strass e corallo</strong>, che passano dal 12,5% (7 abiti)
                    al <strong>43,1%</strong> (25 abiti), accanto alla costante presenza di ricami e applicazioni
                    tessili (51,7%).
                </p>
    """

# 4. Lettura e aggiornamento dell'HTML originale
with open(file_html_orig, "r", encoding="utf-8") as f:
    html = f.read()

# Aggiorna le 4 righe della tabella principale specificando (1950–1969, casi documentati)
sostituzioni_tabella = [
    (
        r"<tr>\s*<td><strong>Categoria sociale / ruolo più frequente.*?</strong></td>\s*<td>.*?</td>\s*</tr>",
        f"<tr>\n                        <td><strong>Categoria sociale / ruolo più frequente (1950–1969, casi documentati)</strong></td>\n                        <td>{top_ruolo} ({n_ruolo} abiti)</td>\n                    </tr>"
    ),
    (
        r"<tr>\s*<td><strong>Occasione d'uso più frequente.*?</strong></td>\s*<td>.*?</td>\s*</tr>",
        f"<tr>\n                        <td><strong>Occasione d'uso più frequente (1950–1969, casi documentati)</strong></td>\n                        <td>{top_occ} ({n_occ} abiti)</td>\n                    </tr>"
    ),
    (
        r"<tr>\s*<td><strong>Silhouette più ricorrente \(1950–1969.*?\)</strong></td>\s*<td>.*?</td>\s*</tr>",
        f"<tr>\n                        <td><strong>Silhouette più ricorrente (1950–1969, casi documentati)</strong></td>\n                        <td>{top_sil} ({n_sil} abiti)</td>\n                    </tr>"
    ),
    (
        r"<tr>\s*<td><strong>Lavorazione / tecnica più frequente \(1950–1969.*?\)</strong></td>\s*<td>.*?</td>\s*</tr>",
        f"<tr>\n                        <td><strong>Lavorazione / tecnica più frequente (1950–1969)</strong></td>\n                        <td>{top_tec} ({n_tec} abiti)</td>\n                    </tr>"
    ),
]

for pattern, rimpiazzo in sostituzioni_tabella:
    html = re.sub(pattern, rimpiazzo, html, flags=re.DOTALL)

# Sostituisce gli ultimi due tag <figure>...</figure> con i due nuovi grafici
b64_sociale = immagine_a_base64(img_sociale_path)
b64_stile = immagine_a_base64(img_stile_path)

nuova_figure_sociale = f"""<figure>
                <img src="{b64_sociale}" alt="Confronto aggiornato tra anni '50 e anni '60: profilo sociale e occasioni d'uso">
                <figcaption>
                    Confronto diacronico aggiornato tra anni '50 e anni '60 relativo al profilo sociale delle
                    committenti e alle occasioni d'uso reali (calcolato sui casi documentati, depurando i riferimenti
                    a collezionisti, donatori ed esposizioni museali postume).
                </figcaption>
            </figure>"""

nuova_figure_stile = f"""<figure>
                <img src="{b64_stile}" alt="Confronto stilistico aggiornato tra anni '50 e anni '60: silhouette e tecniche sartoriali">
                <figcaption>
                    Confronto stilistico aggiornato tra anni '50 e anni '60 relativo all'evoluzione delle silhouette
                    (dal New Look alle linee scivolate/svasate e tailleur) e alle tecniche costruttive, con il recupero
                    delle strutture interne (stecche / sottogonne) e l'incremento di perline, paillettes, strass e corallo.
                </figcaption>
            </figure>"""

figures = list(re.finditer(r"<figure>.*?</figure>", html, flags=re.DOTALL))
if len(figures) >= 2:
    inizio_sost = figures[-2].start()
    fine_sost = figures[-1].end()
    html = html[:inizio_sost] + nuova_figure_sociale + "\n\n            " + nuova_figure_stile + html[fine_sost:]

# Elimina la figura relativa a "Profilo sociale e occasioni d'uso (1950–1969)" (ex Figura 2 / Grafico 6)
html = re.sub(
    r"\s*<figure>(?:(?!</figure>).)*?Profilo sociale e occasioni d'uso \(1950[–-]1969\)(?:(?!</figure>).)*?</figure>",
    "",
    html,
    flags=re.DOTALL | re.IGNORECASE
)

sezione_scoperte = f"""
        <section id="approfondimento-critico">
            <h2>Nuove Scoperte e Approfondimento Storico-Critico (1950–1969)</h2>
            <p>
                La revisione metodologica dell'analisi testuale ha permesso di superare i limiti della semplice
                classificazione per parole chiave, distinguendo con precisione tra <strong>chi indossava l'abito</strong>
                e chi lo ha successivamente donato o collezionato (come Cecil Beaton o gli stessi couturier),
                nonché isolando le <strong>occasioni d'uso storiche</strong> dalle mostre museali postume.
            </p>

            <h3>1. Evoluzione della committenza e dei contesti mondani</h3>
            <div class="box-testo">
                {html_commento_sociale}
            </div>

            <h3>2. Trasformazioni stilistiche, materiali e ingegneria sartoriale</h3>
            <div class="box-testo">
                {html_commento_stile}
            </div>

            <h3>3. Principali evidenze emerse dal confronto tra i due decenni</h3>
            <table>
                <thead>
                    <tr>
                        <th>Ambito di analisi</th>
                        <th>Anni '50 (1950–1959)</th>
                        <th>Anni '60 (1960–1969)</th>
                    </tr>
                </thead>
                <tbody>
                    <tr>
                        <td><strong>Tessuti e materiali</strong></td>
                        <td>Prevalenza di sete pesanti e strutturate (raso, velluto, faille, grosgrain) affiancate da chiffon e pizzo.</td>
                        <td>Affermazione di sete croccanti e architettoniche (<strong>gazar</strong>, <strong>zibellino</strong>), stampe grafiche e ingresso del nylon stampato.</td>
                    </tr>
                    <tr>
                        <td><strong>Tecniche sartoriali</strong></td>
                        <td>Corsetteria interna steccata e sottogonne rigide nel 91,1% dei casi documentati; forte uso di plissettature e drappeggi (62,5%).</td>
                        <td>Continuità delle strutture interne (stecche / sottogonne nel 51,7% dei capi) unita all'esplosione di perline, paillettes, strass e corallo (43,1%).</td>
                    </tr>
                    <tr>
                        <td><strong>Silhouette</strong></td>
                        <td>Dominio della linea ampia / New Look / palloncino (45,2%) e del tubino aderente / colonna (35,7%).</td>
                        <td>Crollo dei volumi ampi (9,1%) e affermazione della linea scivolata / svasata / tailleur (57,6%), affiancata dal tubino aderente (33,3%).</td>
                    </tr>
                    <tr>
                        <td><strong>Committenza e uso</strong></td>
                        <td>Aristocrazia europea (39,5%) e diplomazia formale (14,0%); eventi di corte (15,9%) e grandi balli di gala (47,7%).</td>
                        <td>Sorpasso dell'alta borghesia e jet-set internazionale (43,5%); parità tra gran gala (42,1%) e cene formali, party e stagioni mondane (42,1%).</td>
                    </tr>
                </tbody>
            </table>
        </section>
"""

html = html.replace("<footer>", sezione_scoperte + "\n        <footer>")

# 5. Salvataggio del nuovo file HTML
with open(file_html_aggiornato, "w", encoding="utf-8") as f:
    f.write(html)

print("Aggiornamento completato con successo!")
print(f"Grafico 7 caricato da: {os.path.basename(img_sociale_path)}")
print(f"Grafico 8 caricato da: {os.path.basename(img_stile_path)}")
print(f"Nuovo report HTML salvato in:\n  {file_html_aggiornato}")
