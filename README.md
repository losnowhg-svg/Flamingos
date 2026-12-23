# Flamingos Studio 4.0

## Novita della 4.0
- **Home con le grafiche vere.** Le sei grafiche della settimana si vedono come usciranno; un tocco apre l'editor.
  La scheda della partita prende i colori delle due squadre.
- **Lo stile si sceglie guardando**: preset, impaginazione, atmosfera, dettagli e temi sono file di miniature
  (`gallery.py`, immagini in `static/stile`, fatte da `tools/make_thumbs.py`).
- **Sul telefono** il nome della pagina sta nella barra in alto e l'anteprima è larga come lo schermo; scorrendo si
  rimpicciolisce e resta visibile (dove il browser non lo sa fare resta piccola in alto).
- **Locandina della sfida** (`poster_ui.py`, `poster_renderer.py`): il picchiaduro della settimana già compilato con
  avversario, data, ora e campo. Un personaggio per ognuna delle 12 squadre del girone (`assets/boss`, disegnati da
  `tools/make_bosses.py`), sei fenicotteri che cambiano a ogni giornata, storia e post, spazio per il sondaggio,
  versione di Natale. Una squadra senza personaggio usa il suo stemma in pixel.
- **Classifica Camino e Condominio** (`classifica_special.py`): si riempiono da sole, post e storia in HD, e seguono la
  stagione (Natale, inverno, primavera).
- **Scontri diretti**: a pari punti decidono le partite tra le squadre (si spegne in *Classifica > Testi e zone*); vale
  anche per la nostra posizione e l'andamento.
- Wrapped: correggere una partita non blocca più le altre. Pagelle e figurine restano sull'ultima partita giocata anche
  dopo che il Full Time è passato alla prossima. Figurine costruisce solo la sezione aperta.
- Barra in basso: Home, Matchday, Convocati, Full Time, Altro.

## Novita della 3.24: molto più veloce sul telefono
Misurato con le foto automatiche da iPhone (stesso server di prova, prima e dopo):

| | prima | dopo |
|---|---|---|
| apertura dell'app | 6,5 s · 6,2 MB | 3,3 s · 3,3 MB |
| prima apertura di Matchday / Full Time / Classifica (lavoro del server) | 2,9-3,7 s | 0,25-0,35 s |
| tornare su una pagina già vista | 0,25-0,3 s | 0,01 s |
| dati scaricati a ogni tocco su una grafica | 2-3 MB | 0,02-0,08 MB |

- **Si prepara solo quello che guardi.** Negli editor *Contenuti / Stile / Esporta* sono tre pulsanti: prima
  venivano costruite tutte e tre le parti a ogni tocco, PNG finale compreso. Il PNG si crea quando apri *Esporta*.
- **Sul telefono**: anteprima a metà risoluzione (basta per lo schermo), niente editor a trascinamento (1-2 MB a
  ogni tocco: si spostano gli elementi con i numeri, il trascinamento resta al computer), la Home apre una parte
  alla volta (Dati CSI, Partita, Rosa, Grafiche, Dopo la partita, Sponsor, Kit).
- **Immagini leggere**: i PNG finiti si vedono come JPEG leggeri (il file da scaricare resta il PNG pieno); il
  catalogo dei preset e il PNG finale si aprono con un interruttore.
- **Condividi** prepara il file solo quando lo tocchi (prima il file intero viaggiava dentro la pagina a ogni tocco).
- **Dati CSI dopo la pagina**: l'app si vede subito e si aggiorna da sola un attimo dopo.
- **Archivio del browser**: con il lavoro condiviso attivo non copia più settimana e rosa nel browser; i salvataggi
  sono confermati senza rimandare indietro tutto l'archivio.
- Barra strumenti di Streamlit ridotta. `FLAMINGOS_PERF=1` (o `2` con il profilo) stampa i tempi di ogni
  caricamento nel log: le foto da telefono su GitHub li riportano insieme ai MB scaricati per tocco.

## Novita della 3.23: sul telefono sembra un'app
- **Barra in basso** sempre visibile sul telefono: Home, Matchday, Full Time, Classifica e Altro (tutte le
  altre sezioni a riquadri). Al posto del menu a tendina in alto. Al computer resta il menu laterale.
- **Home**: in cima a *La tua settimana* la scheda della prossima partita (stemmi, giorno, ora, ritrovo,
  campo, quanti giorni mancano, ultime 5 dell'avversario), le quattro grafiche della settimana con
  pronta / da fare, la nostra posizione con la linea dell'andamento e lo stato dei dati CSI.
- Stile "sportivo + neon": font Inter per i testi e Silkscreen per i titoli, riquadri arrotondati,
  pulsanti grandi per il dito.

## Novita della 3.22: salvataggi uniti
- **Due amici sull'app nello stesso momento non si cancellano più il lavoro.** Prima l'ultimo che salvava
  copriva il salvataggio dell'altro. Ora i due salvataggi si uniscono: ognuno tiene quello che ha cambiato
  (grafiche diverse, partite diverse della stagione, impostazioni diverse); solo se entrambi cambiano la
  stessa identica cosa vale l'ultimo. Il lavoro dell'amico arriva anche nella tua sessione, con l'avviso
  "Unito con il lavoro di ...".
- *Torna a questa versione* (cronologia) continua invece a rimettere la versione scelta per tutti.

## Novita della 3.21: i risultati del CSI lavorano anche per le grafiche
- **La classifica sale da sola.** Dai risultati l'app ricostruisce la classifica giornata per giornata: se
  alla giornata scorsa eravamo quinti e ora quarti, la Classifica mostra già il passaggio dal 5° al 4° posto
  (nessun numero da scrivere; si può sempre correggere a mano nell'editor).
- **Andamento nel Wrapped.** Nuova slide *Andamento in classifica*: la nostra posizione giornata per
  giornata, dal primo turno a oggi, con la miglior posizione.
- **Scheda avversario nel Matchday.** Ultime 5 partite dell'avversario (quadratini V/N/P), il suo posto in
  classifica e, al ritorno, com'è finita all'andata. Si compila da sola dal sito CSI; si spegne nell'editor.
- **Avviso se il CSI sposta la partita.** Se cambiano data, orario o campo, in cima all'app compare
  "Il CSI ha spostato la partita..." per tutti, finché qualcuno tocca *Ok, visto*.
- Gli autogol contano nei gol della stagione ma non entrano nella classifica dei bomber.

## Novita della 3.20.1: la classifica uguale a CSI LIVE
- Il sito risultati del CSI riceve da CSI LIVE anche i risultati non ancora convalidati, ma non li mostra e
  non li conta. Ora l'app li legge e li aggiunge alla classifica del sito: viene la stessa di CSI LIVE (provata
  il 17/11: punti, partite, gol e ordine identici). Gli stessi risultati vanno anche nel Full Time, nei
  risultati della giornata e nella stagione.

## Novita della 3.20: il girone arriva da solo dal sito CSI
- **Niente più segnalibro né pagina da incollare.** Quando qualcuno apre l'app, se i dati hanno più di un'ora,
  classifica, risultati, calendario e prossima partita arrivano da soli in pochi secondi dal sito risultati del
  CSI Brescia (risultati.csi.brescia.it, la fonte ufficiale: nessun account). Nella Settimana c'è anche
  *↻ Aggiorna ora*; se il sito non risponde compare un avviso e il resto dell'app funziona come sempre.
- **Si cambia solo quello che è cambiato sul sito.** Se un amico corregge il ritrovo o il campo della partita,
  l'aggiornamento non lo copre; se il CSI sposta l'orario, l'orario si aggiorna. Una partita scelta a mano
  (un'amichevole) resta finché sul sito non arriva la giornata dopo.
- **Il risultato va nel Full Time da solo.** Quando il CSI pubblica il nostro risultato, il Full Time lo prende
  (se non hai già scritto un punteggio diverso a mano) e il risultato entra nella stagione.
- **Due giorni per pubblicare il Full Time.** Dopo la partita le grafiche restano su quella giocata per due
  giorni, poi passano da sole alla prossima (nella Settimana c'è *Passa ora alla prossima partita* per farlo
  prima).
- Il vecchio segnalibro *Invia a Flamingos* non serve più: si può cancellare dai preferiti.

## Novita della 3.18: più fluida e più robusta
- **Una pagina che si inceppa non perde niente.** Se una pagina incontra un errore (un file strano, un dato
  inatteso) compare un messaggio breve con *↻ Riprova* (i dettagli tecnici sono chiusi in un riquadro, da
  mandare a Claude) invece del riquadro rosso; e il lavoro condiviso e la stagione si salvano lo stesso.
- **La memoria non si riempie.** Video e ZIP fatti restano in memoria solo i tre più recenti (e non oltre
  90 MB per persona): Streamlit gratuito ha un solo limite di memoria per tutta l'app e con più amici che fanno
  video poteva chiuderla per tutti. Un video più vecchio si rifà con un tocco.
- **Niente più "Salva" da ricordare.** La rosa, le partite e i marcatori della stagione (Wrapped) e la collezione
  degli MVP (album) si salvano da sole mentre scrivi (*✓ Salvata*). Restano i pulsanti dove sono una scelta vera
  (l'avatar che stai disegnando, i progetti delle grafiche).

## Novita della 3.17: integrazione tra schermate
Quello che scrivi in una schermata lo usano le altre, senza riscriverlo:
- **Full Time → stagione.** A partita giocata (data passata, avversario vero) il risultato e i nostri marcatori
  entrano da soli nella stagione: *Partite* e *Marcatori* del Wrapped, album e figurine. Se correggi il Full Time,
  la stagione si corregge della differenza (la stessa partita non conta mai due volte); sotto i marcatori un riquadro
  dice cosa è stato registrato, con *Togli* / *Rimetti*. Un 0-0 senza marcatori aspetta un tocco su *Aggiungi*
  (potrebbe essere l'editor non ancora toccato). Se il calendario CSI ha già la partita, vale la sua; la stessa partita
  scritta in modo diverso ("A.S.D. United Flero" / "UNITED FLERO") conta una volta sola.
- **Nuova partita, Full Time da 0-0.** Quando la partita della settimana cambia (avversario o data), il Full Time
  riparte da 0-0 senza marcatori: il risultato vecchio non finisce sulla partita nuova (quello giocato è già nella
  stagione).
- **Full Time → Risultati della giornata.** Finché il sito CSI non ha il nostro risultato, la grafica usa quello del
  Full Time (c'è scritto sotto la scelta della giornata): si pubblica la sera stessa.
- **Full Time → Classifica provvisoria.** Nell'editor Classifica, se il CSI non ha ancora la nostra partita,
  *Aggiungi* mette i nostri punti e quelli degli avversari (giocate, V/N/P, gol), riordina la tabella e scrive
  *GIORNATA 6 · PROVVISORIA*; nel video si vede la risalita. *Togli* torna a quella di prima; quando arriva la
  classifica dal CSI torna da sola quella ufficiale.

## Novita della 3.16: la presentazione per reparto nel Video con transizioni
Nel **Video con transizioni** si può scegliere anche *👥 Presentazione per reparto*: nel video diventa una
schermata per reparto (portieri, difensori, centrocampisti, attaccanti, staff) con gli sprite, presa dai Convocati.
Sotto la scelta compare quante schermate aggiunge; convocati, ruoli, pose e sfondo degli sprite si scelgono come
sempre nell'editor Convocati. Tra un reparto e l'altro le transizioni cambiano da sole; per entrare nei reparti
*✨ Transizioni a tema* sceglie le porte dello spogliatoio (o le righe che si aggiornano, se lo spogliatoio c'è già
appena prima: mai la stessa transizione a tema due volte di fila). Esempio: Matchday → Convocati → Presentazione
per reparto, circa 30 secondi.

## Novita della 3.15.1: salvataggi più calmi e archivio più chiaro
- **Un salvataggio per raffica di modifiche:** la prima modifica dopo una pausa si salva subito; quelle che
  arrivano entro 25 secondi si uniscono nel salvataggio successivo, che parte da solo anche se smetti di toccare
  l'app. Niente si perde e le *Versioni precedenti* restano leggibili (non più un salvataggio per ogni clic).
  Mentre aspetta, il riquadro ☁️ dice *"Salvo per tutti tra pochi secondi..."*.
- **Archivio: font, stemmi e backup** spiega cosa resta nel browser e cosa arriva agli amici quando il lavoro
  condiviso è attivo (font e stemmi fino a 4 MB l'uno arrivano agli amici; partita, rosa, voti e grafiche sono
  già condivisi, il backup serve solo per una copia sul tuo computer) e mostra i file arrivati dagli amici
  (*☁️ Dagli amici: ...*).

## Novita della 3.15: passaggio di consegne
Per riprendere bene il lavoro di un amico, nel riquadro ☁️ *Lavoro condiviso* della barra laterale:
- **📝 Nota per gli amici:** scrivi cosa hai fatto e cosa manca ("Pagelle fatte, manca il video"). Chi apre l'app
  dopo di te la trova in alto (sempre nella home, una volta sulle altre pagine) con chi l'ha scritta e quando;
  **✓ Fatto** la toglie per tutti.
- **🕘 Versioni precedenti:** le ultime sessioni di lavoro di tutti (chi, quando, su quali pagine, quanti
  salvataggi). *↩ Torna a questa versione* rimette tutto com'era alla fine di quella sessione; la versione di
  adesso non si perde, resta nell'elenco. Utile se qualcuno combina un pasticcio.
- **Chi sta lavorando?** ora si sceglie con un tocco dalla rosa (o si scrive, se non sei nella rosa): i salvataggi
  non sono più firmati "qualcuno".

## Novita della 3.14: lavoro condiviso tra amici
Quello che fa uno lo ritrova l'altro. Ogni modifica si salva da sola in un repo GitHub **privato**; chi apre
l'app (da qualsiasi telefono o computer) riprende dall'ultimo salvataggio di chiunque: partita della settimana,
partite CSI, rosa, impostazioni di tutte le grafiche, voti delle pagelle, figurina in preparazione, sequenza video,
didascalie, risultati, e la pagina dove si era rimasti. Anche font e loghi caricati arrivano agli altri.
- Nella barra laterale: *Chi sta lavorando?* (il nome finisce nei salvataggi), lo stato (*✓ Salvato per tutti*) e
  *↻ Prendi l'ultimo lavoro degli amici* per caricare subito quello che un amico sta facendo adesso.
- Se due salvano insieme vale l'ultimo, ma nessuno perde niente: ogni salvataggio è un commit e resta nella
  cronologia del repo. L'app avvisa se hai coperto il lavoro di un amico.
- Video e PNG già fatti non si salvano (si rifanno con un clic).

### Come attivarlo (una volta sola)
1. Su GitHub crea un repo **privato** chiamato `Flamingos-dati` (github.com/new, *Private*, con README).
2. Crea un token: github.com/settings/personal-access-tokens/new. Nome *Flamingos Studio*, una scadenza lunga;
   *Repository access*: *Only select repositories* → `Flamingos-dati`; *Permissions* → *Repository permissions* →
   *Contents*: **Read and write**. Genera e copia il token (inizia con `github_pat_`).
3. Su share.streamlit.io, nell'app: ⋮ → *Settings* → *Secrets*, incolla e salva:
   ```toml
   [condivisione]
   token = "github_pat_..."
   repo = "losnowhg-svg/Flamingos-dati"
   ```
Il token resta nei Secrets di Streamlit, mai nel codice. Senza Secrets l'app funziona come prima (solo browser).

## Novita della 3.13: figurine e pagelle nello stile del preset
Come i risultati della giornata, anche la presentazione delle figurine segue il preset scelto nel menu *Stile*
(di serie quello del Full Time): font pixel del preset, i suoi colori, riquadri e bordi.
- **Pagelle:** titolo, righe, numeri, commenti e voti nei colori del preset; la riga dell'MVP piena del suo giallo.
- **Bustina e figurina MVP:** titolo, suggerimenti (ruolo, numero, stemma) e frase sotto la carta.
- **Album:** titolo e riga della collezione.
Le carte restano le stesse, così la collezione si riconosce. La notte synthwave resta com'era.

**Dieci brani veri in più (CC0, senza diritti):** ora sono 18. Nuovi generi: punk rock (*Punk*), rock con chitarre
(*Snowboard Rock*), elettronica potente e veloce (*Uberpunch*, *Hard Mode*), eroica ed epica (*Rising Hero*,
*Epic Blockbuster 2*), disco (*Downtown Boogie*), synthwave (*Retro Synths*), positiva (*Good Vibes*), reggae dub
(*Sunday Dub*). Entrano anche nella scelta automatica (in coda, quindi la prima giornata non cambia). Crediti in
`assets/music/CREDITS.md`.

## Novita della 3.12: risultati della giornata
Nuova pagina **📋 Risultati della giornata**: tutte le partite del girone in una grafica, da pubblicare ogni
settimana. Le partite arrivano già dal sito CSI (dalla 3.20 da sole): di serie la pagina apre l'ultima giornata con almeno un risultato.
- Chi vince è in grassetto bianco, chi perde più spento; **la nostra partita è rosa** e arriva per ultima, sul drop
  della musica. Le partite non ancora giocate mostrano giorno e ora.
- Stemmi del girone dall'archivio (o le iniziali), il nostro logo per noi.
- Tabella modificabile per correggere o completare i risultati (anche senza dati dal sito), titolo e sottotitolo.
- Formati storia, post 4:5 e 1:1; stile come la Classifica (preset e tema), un altro preset o la notte synthwave.
  Con un preset le righe sono quelle delle grafiche CRT: font pixel del preset, i suoi colori, riquadri e bordi
  (verdi sul Game Boy, chiari sul gioco LCD...), la nostra riga piena del suo colore come nella Classifica.
- PNG in HD e **video** di 8 secondi con un brano vero (righe che entrano una alla volta), scarica e condividi.
- Anche nella **Sequenza video** (*📋 Risultati della giornata*), con la transizione *righe che si aggiornano*:
  per esempio Full Time → Risultati → Classifica.

## Novita della 3.11: transizioni a tema tra le grafiche della partita
Cinque transizioni nuove, che raccontano il passaggio, ognuna con il suo suono:
- **Porte dello spogliatoio** tra Matchday e Convocati (e all'inizio del video dei reparti);
- **Cronometro**: la lancetta gira da 0' a 50', con il fischio finale, verso il Full Time;
- **Righe che si aggiornano**, come una classifica, verso la Classifica;
- **Pagina del calendario** da tavolo, con gli anelli, verso il Calendario;
- **Conto alla rovescia 3-2-1** verso il Matchday.
Il pulsante *✨ Transizioni a tema* della Sequenza video sceglie per ogni passaggio quella giusta (anche le
transizioni da collezione verso figurine, pagelle e album); i passaggi nuovi partono già con quella a tema.

## Novita della 3.10: figurine nei preset e transizioni da collezione
- **Stile delle figurine:** nella pagina Figurine e pagelle il menu *Stile* mette pagelle, figurine, bustina e
  album sullo sfondo del preset (di serie quello del Full Time: TV, cassetta, Game Boy, tabellone...), con la sua
  atmosfera e il tema del periodo; bagliore e polvere prendono i colori del preset. La carta resta la stessa.
  Resta anche la notte synthwave.
- **Nella Sequenza video:** si possono scegliere anche *Pagelle*, *Figurina MVP (bustina)* e *Album*. La carta esce
  dalla bustina su un beat della musica della sequenza, l'MVP delle pagelle pure.
- **Cinque transizioni da collezione (✨):** *Diventa una figurina* (la schermata si stringe in una carta, si gira e
  dietro c'è la successiva: perfetta tra Full Time e MVP), *Strappo della bustina*, *Lampo olografico*, *Pioggia di
  figurine*, *Pagina dell'album*, ognuna con il suo suono. Il pulsante *✨ Transizioni speciali da collezione* le
  sceglie in base alle schermate vicine. Funzionano anche tra le grafiche CRT.

## Novita della 3.9: figurine e pagelle
Nuova pagina **🃏 Figurine e pagelle** (anche dal Full Time e dalla Settimana, card ⑤ Dopo la partita).

- **Le pagelle:** chi ha giocato arriva dai Convocati, i gol dai marcatori del Full Time. Dai i voti (da 4 a 10,
  con i mezzi voti 6½) e un commento: esce la grafica delle pagelle, con le facce pixel, i palloni dei gol e i voti
  colorati. L'MVP (voto più alto, a pari voto chi ha segnato di più) è illuminato d'oro. C'è anche il **video**: le
  righe entrano a tempo, l'MVP arriva sul drop della musica.
- **La figurina olografica:** una carta da collezione per ogni giocatore, con lo sprite, il voto (o il numero), il
  ruolo, tre statistiche, il numero di serie (09/15) e la stagione. Sette edizioni (MVP della partita, bomber, porta
  inviolata, capitano, nuovo acquisto, auguri, base) e quattro rarità (base, rara, epica, leggendaria) con cornici
  metalliche, riflesso olografico e brillantini che si muovono con l'inclinazione.
- **Apri la bustina (video):** una bustina cade su un pavimento synthwave con il sole al tramonto; tre indizi a tempo
  di musica (ruolo, numero, stemma), un riflesso sulla carta della bustina a ogni indizio, la camera che si avvicina,
  lo strappo, il fascio di luce e, sul drop, la carta che esce girandosi, onda d'urto e coriandoli (epiche e
  leggendarie). Poi i numeri contano fino al valore vero, la carta respira in 3D e fa una giravolta prima della fine.
  Story, 4:5 o quadrato, 30 o 60 fps, con i brani della 3.8 o il tuo.
- **Solo la carta:** PNG con lo sfondo trasparente, per WhatsApp e gli sticker.
- **L'album della stagione:** tutta la rosa come collezione. Ogni MVP segnato rende la figurina più rara (1 rara,
  2 epica, 3 o più leggendaria); i gol arrivano dai marcatori della stagione. PNG dell'album e ZIP con tutte le
  figurine. La collezione si salva nel browser con la settimana.
- Carattere: Inter Display (licenza OFL, sottoinsieme latino in `assets/fonts`).

## Novita della 3.8: musica vera
- **Otto brani veri, senza copyright (CC0):** hip-hop pesante, elettronica scura, boom bap, r&b beat, lo-fi, funk,
  veloce ed energica, cinematica. Sono estratti tagliati attorno al loro "drop", che cade sul momento clou del video
  (4 secondi). La scelta *Automatica* ora usa questi, in base a grafica, risultato e giornata. Crediti in
  `assets/music/CREDITS.md`.
- **Il mio brano:** carichi un mp3/m4a/wav/ogg (da Pixabay Music, YouTube Audio Library, FreePD o tuo); l'app trova
  da sola il momento forte e il tempo, lo allinea al drop e lo ripete se il video è più lungo. Il momento forte si
  può spostare a mano. Funziona anche nella sequenza video.
- **A tempo con la musica:** pulsazioni, camera "ritmo" e momento clou seguono il tempo vero del brano, non più solo
  i 120 bpm delle basi sintetiche. Sotto un brano vero i suoni CRT sono più bassi, così comanda la musica.
- Le basi sintetiche e gli 8-bit restano nel menu, in fondo.

## Novita della 3.7: i cambiamenti nei video

- **Full Time gol per gol:** nel video il punteggio parte da 0-0 e sale un gol alla volta. Bastano i marcatori
  (TEU x2, COCCO): a ogni gol si accende un pallino nella metà della squadra (rosa noi, azzurro loro) con il nome del
  marcatore. Senza minuti l'ordine dei gol è indicativo (distribuito in modo regolare). Se ogni gol ha il suo minuto
  (es. TEU 12', 41') l'ordine è quello vero e compare un orologio che corre su una linea del tempo. Con i marcatori
  nascosti resta il contatore.
- **Calendario, il mese in numeri:** alla fine il mese sotto il titolo diventa i punti del mese e le partite
  (es. 7 PT 2V 1N 0P), poi torna.
- **Classifica:** il campo si chiama *Posizione della settimana scorsa* e sotto dice cosa succedera nel video
  (es. *dal 5° al 2°, ▲ 3*).

## Novita della 3.6: dal telefono

- **Menu in alto:** sul telefono le pagine si cambiano dal menu a tendina in cima, senza aprire la barra laterale.
- **Anteprima sempre visibile:** negli editor una piccola anteprima resta ferma in alto mentre scorri i comandi
  (Contenuti, Stile, Esporta): ogni modifica si vede subito.
- **📲 Condividi:** sotto Scarica PNG e Scarica MP4 (e per caroselli, video dei reparti, Wrapped, sequenza e foto di
  squadra) un pulsante apre il menu di condivisione del telefono: Instagram, WhatsApp, Foto. I caroselli si condividono
  con tutte le slide insieme. Dove il browser non lo permette il pulsante non compare.
- **Piu compatto:** intestazione ridotta, didascalie del post in un riquadro che si apre, pulsanti piu grandi da
  toccare, nella Settimana prima CSI e partita, poi la rosa.
- Per gli sviluppatori: `tools/mobile_audit.py` e il workflow *Schermate mobile* fotografano ogni pagina come su un
  iPhone (rami `mobile-*`).

## Novita della 3.5: la posta in gioco

- **Matchday (video):** dopo lo scontro degli stemmi i riquadri dei nomi si trasformano in **posizione e punti** delle
  due squadre (es. 2° 17 PT contro 1° 19 PT) e sotto il VS compare la distanza, con la freccia verso chi sta davanti
  (o PARI). Poi tornano i nomi. I dati arrivano da soli dalla Classifica: basta che l'avversario ci sia. Il cambio
  avviene in tre modi diversi (si gira, scorre, glitch) che ruotano per giornata.
- **Classifica (video):** dopo l'indicatore, una parentesi collega la nostra riga a quella sopra con i punti che
  mancano (**-2 PT**); se siamo primi, il vantaggio sulla seconda (**+3 PT**, verde).

## Novita della 3.4: lo stesso dettaglio ovunque, con senso e con varieta

Ogni messa in evidenza risponde a "cosa e cambiato?". Lo **zoom** si usa solo dove serve: su cio che e piccolo sullo
schermo (una riga della lista) o che si muove (la classifica). Per le cose grandi ci sono altri modi:

- **Riflettore:** tutto il resto si abbassa e resta acceso il soggetto; nel Calendario il riflettore scivola
  dall'ultimo risultato alla prossima partita.
- **Evidenziatore:** un tratto colorato sottolinea il soggetto (nel Full Time l'esito, nel Calendario prima l'ultimo
  risultato e poi la partita NEXT).
- **Timbro:** il soggetto si stacca, si ingrandisce e batte giu con un anello.

Dove: **Full Time** (la partita e il suo esito, poi il chip punti verde +3 / giallo +1 / rosso +0, che a sua volta
puo volare dal punteggio, contare da +0 o stamparsi), **Calendario** (ultimo risultato e prossima partita),
**Convocati** (il capitano, con la fascia C gialla che resta; qui lo zoom ha senso perche la riga e piccola).

**Varieta:** il modo cambia da solo a ogni giornata e non e lo stesso tra grafiche diverse della stessa settimana. In
Video MP4 > *Messa in evidenza* si puo anche fissare.

## Novita della 3.3: i dettagli delle animazioni

- **Classifica che si riordina** (video, con *Posizione settimana scorsa* compilata): la tabella entra
  nell'ordine della settimana prima, la camera si avvicina alla nostra riga, la riga sale (o scende) superando le altre
  che le fanno spazio, atterra con un lampo e a destra compare l'indicatore: verde ▲ con i posti guadagnati, giallo = se
  siamo rimasti li, rosso ▼ con i posti persi. Poi la camera torna indietro e l'indicatore resta. Con la musica
  l'atterraggio cade sul drop o sulla battuta. Nel PNG resta la freccina accanto al nome (ora anche = in giallo).
- **Movimenti piu morbidi:** le entrate che cadono, si tuffano o rimbalzano hanno una breve scia di movimento; la camera
  di focus usa curve senza scatti all'inizio e alla fine.

## Novita della 3.2: Reel pro

- **Zona sicura di Instagram.** Con il formato Story 9:16 l'editor mostra a righe le parti che nei Reel e nelle Storie
  restano sotto l'interfaccia (intestazione, nome e didascalia, colonna dei mi piace). Se trascini un testo o uno stemma
  li sotto compare un avviso con **📲 Sposta dentro la zona sicura**. In *Guarda il PNG finale* puoi vedere la grafica
  con sopra un'interfaccia di Reel finta, solo per controllare (non finisce nel file).
- **Animazioni a tempo di musica.** Con la musica attiva il momento forte cade sul *drop* del brano (a 4 secondi) o sulla
  battuta successiva: lo scontro degli stemmi nel Matchday, il punteggio nel Full Time, la tabella o la scalata in
  classifica, la lista dei convocati. Sul drop lo schermo da un colpo e la camera *A ritmo* fa lo zoom piu forte.
- **60 fotogrammi al secondo** tra le scelte (anche nella Sequenza). La Modalita Reel usa 30.
- **Controllo Streamlit Cloud** (`python tools/cloud_check.py`, e in automatico su GitHub a ogni PR): installa solo
  `requirements.txt`, come il cloud, e genera tutte le grafiche e i video. L'errore *No module named 'scipy'* della 3.1
  non puo piu arrivare online.

## Correzione 3.1.1

- Su Streamlit Cloud le musiche nuove davano *No module named 'scipy'* e bloccavano la grafica: ora sono generate
  solo con NumPy (gia installato). Se un brano avesse comunque un problema, il video usa la musica 8-bit invece di
  fermarsi.

## Novita della 3.1: le musiche

Sei brani nuovi, originali e generati dall'app (niente diritti), con un suono pieno e non piu solo 8-bit:

| Brano | Com'e |
|-------|-------|
| Synthwave | notte al neon: basso che pompa, arpeggio, pad larghi, melodia col delay |
| House | pre-partita: cassa dritta, accordi d'organo sincopati, filtro che si apre |
| Trap | cupa e decisa: 808 che scivola, rullate di charleston, campanelle scure |
| Disco funk | basso a ottave, chitarra funky, archi e fiati |
| Carica | rock da stadio: power chord, battiti di mani, coro di testa |
| Lo-fi | tranquilla: piano elettrico, beat morbido, fruscio del vinile |

Tutti a 120 bpm come i vecchi (gli ingressi restano a tempo), con due battute di intro, salita e *drop* a 4 secondi.
I quattro 8-bit di prima restano. **Automatica** ora cambia brano a ogni giornata in base a grafica e risultato.
In Video MP4 > Musica c'e **▶ Ascolta il brano**: lo senti subito, senza generare il video.

## Novita della 3.0: varieta pro

Tutto si sceglie nell'editor; ogni menu ha anche *A rotazione*, che cambia da solo a ogni giornata.
Un progetto vecchio si apre con l'aspetto di sempre.

**Preset (Stile > Preset e Atmosfera e dettagli)**

- **8 preset nuovi, 31 in tutto:**

  | N. | Preset | Il mondo intorno allo schermo |
  |----|--------|-------------------------------|
  | 24 | Acquario | acqua turchese, raggi di luce, pesci pixel, alghe, un pallone sulla sabbia |
  | 25 | Spogliatoio | armadietti arancioni (il 7 e rosa), maglia appesa, panca, scarpini |
  | 26 | Fumetto | vignette con i retini, SBAM e POW, linee cinetiche, didascalia |
  | 27 | Distributore | macchinetta rosa con le lattine in vetrina, tastierino, gettoniera |
  | 28 | Graffiti | muro di cemento, pezzo FLAMINGOS con le colature, tag, manifesto col nastro |
  | 29 | Cartolina | montagne innevate, lago con la barca a vela, francobollo e timbro |
  | 30 | Cruciverba | griglia con le caselle nere e le parole della squadra scritte a penna |
  | 31 | Curva | coreografia di cartoncini rosa e bianchi, bandiere, fumogeni, striscione |

- **Atmosfera:** lo stesso preset di giorno, al tramonto, di notte (luci sfocate e stelle) o sotto i neon. Cambia solo il
  mondo intorno: lo schermo e i testi restano identici.
- **Dettagli:** stelle, coriandoli, griglia in prospettiva, adesivi pixel o scritte che corrono sui bordi. Mai sopra
  lo schermo; con *A rotazione* cambiano tipo e posizione ogni giornata.

**Design (Stile > Design)**

- **Riquadri:** smussati (i classici), a gradini pixel, arrotondati, doppio bordo, neon luminoso, angoli HUD, ombra piena.
- **Effetto del titolo:** ombra (classico), contorno spesso, ombra lunga, rilievo 3D, sfumato tramonto, neon, cromato,
  glitch RGB. Vale per il titolo di ogni grafica, reparti, Wrapped e sponsor compresi.
- **Cornice:** Polaroid, pellicola, angoli arrotondati, tubo al neon, biglietto, pixel art. Si appoggia sui bordi del
  formato scelto (Story, 4:5, 1:1). Con il televisore attivo non c'e: la cornice e il televisore.
- **Texture:** grana da pellicola, retino da stampa, carta, nastro VHS, polvere e graffi. Nei video grana, VHS e
  polvere si muovono.
- **🎲 Mischia lo stile** prova una combinazione nuova di tutto questo; preset e colori restano.

**Video (Esporta > Video MP4, animazione Retro)**

- **Ingresso degli elementi:** misto (come prima) oppure tutti in glitch, pixel che si compongono, macchina da
  scrivere, caduta con rimbalzo, tendina, zoom. Lo scontro degli stemmi, il punteggio a slot machine e la tabella riga
  per riga restano.
- **Movimento di camera:** zoom lento, oscillazione, carrellata, parallasse 3D (sfondo, testi e luci in primo piano si
  muovono a velocita diverse) e *A ritmo di musica* (un colpo di zoom a ogni battuta, uno stacco a ogni battuta di 4).
- **Effetti continui:** bagliore che pulsa a tempo, sfarfallio CRT, particelle, riflesso di luce che attraversa lo schermo.
- **Finali nuovi:** si sgretola in pixel, glitch finale, zoom nello schermo, tendina che si chiude (con il loro suono).
- **Intro *Logo che si compone*:** il nostro stemma arriva in pixel a spirale, lampo, poi FLAMINGOS.
- **⚡ Modalita Reel:** un clic e il video e pronto per i Reel: intro col logo, parallasse 3D, particelle, bagliore a
  tempo, riflesso, musica, finale in loop, Story 9:16, 10 secondi.


## Novita della 2.8: gli stemmi del girone

- **12 stemmi gia nell'app** (`assets/stemmi/`): UMC, Sporting Leno, United Flero, Pirati, Caste United, GSO Poncarale,
  FC Mustangs, AS Ardens 2002, Castel Mella, GSO Verolan, Lions 25, Galba FC. Ritagliati dagli screenshot, sfondo tolto,
  colori ripuliti e risoluzione aumentata. Sono disponibili su ogni dispositivo, senza caricarli nell'archivio.
- **Stemma avversario automatico:** quando la partita della settimana arriva dal CSI (o la scrivi a mano) e l'avversario
  e una squadra del girone, il suo stemma va da solo in Matchday, Full Time e nelle altre grafiche. I nomi si
  riconoscono anche scritti diversi (G.S.O. PONCARALE, ORATORIO CASTELMELLA CALCIO, LIONS25...). Uno stemma scelto a mano
  dall'archivio resta.
- Nella Settimana, card *Partita della settimana*, c'e la galleria *Stemmi del girone*.


## Novita della 2.7: dodici preset nuovi (23 in tutto)

Si scelgono come sempre in editor > Stile > Preset (e ruotano con *Cambia preset da solo a ogni giornata*):

| N. | Preset | Il mondo intorno allo schermo |
|----|--------|-------------------------------|
| 12 | Calcio da tavolo | panno verde con le linee del campo, omini sulle basette, scatola di legno |
| 13 | Album figurine | pagina dell'album con le caselle numerate, figurina lucida che si stacca |
| 14 | Radiolina | radio di legno con la scala delle frequenze, manopole, carta da parati |
| 15 | PC anni 90 | monitor beige, schermo blu con il prompt, tastiera, post-it della partita |
| 16 | Bar Sport | muro di mattoni, insegna al neon, bancone con la sciarpa |
| 17 | Flipper | vetro illuminato, display a punti arancioni, bumper e palette |
| 18 | Gioco LCD | piastra rossa spazzolata e schermo LCD chiaro con scritte scure |
| 19 | Cinema | sipario di velluto, insegna PRIMA VISIONE con le lampadine, poltrone |
| 20 | Spazio 8-bit | nebulose, pianeta con l'anello, alieni pixel, navicella |
| 21 | Tabellone partenze | palette della stazione, orologio sulle 21, binario 7 |
| 22 | Prima pagina | quotidiano sportivo rosa: testata, titolone, colonne di testo |
| 23 | Vaporwave | sole a righe, mare, palme e scacchi, dentro una vecchia finestra |

Gioco LCD e il primo preset con lo schermo chiaro: numeri, righe evidenziate e badge scelgono da soli
l'inchiostro chiaro o scuro per restare leggibili. Il catalogo (*Guarda tutti i 23 preset*) e aggiornato.

Nella Settimana, *Installa o aggiorna il segnalibro* ora spiega anche Windows (Chrome, Edge, Firefox) e Android.


## Novita della 2.6: varieta

Parola d'ordine: niente piu post tutti uguali.

- **Impaginazioni alternative** (editor > Stile > Impaginazione): Matchday *Classica / Duello / Locandina*,
  Full Time *Classica / Tabellone / Esito in alto*, Convocati *Classica / Logistica in alto*, Classifica
  *Classica / Titolo in fondo*. Scegliendone una le posizioni ripartono da quelle dell'impaginazione (poi si
  possono spostare a mano). Con *Cambia impaginazione da sola a ogni giornata* ruotano quando applichi la partita.
- **Titoli a rotazione** (Contenuti, vicino al Titolo): 🎲 *Altro titolo* (GAME DAY, PLAYER SELECT, HIGH SCORES,
  LEVEL 7...) oppure *Titolo diverso a ogni giornata*.
- **Intro nuove** (Esporta > Video MP4 > Intro): PRESS START, *Cartuccia* che entra nella console, *Caricamento* con
  barra e suggerimenti, *VS da picchiaduro* (Matchday e Full Time), *Mappa dei livelli* con la giornata, oppure
  *A rotazione*. Ognuna ha i suoi suoni.
- **Quattro musiche chiptune**: Arcade, Epica, Tensione, Festa, tutte originali e a 120 bpm (gli ingressi restano a
  tempo). In *Automatica* la Full Time vinta suona Festa, la sconfitta Tensione, il derby Tensione, Convocati Epica.
  Anche nella Sequenza video si sceglie il brano.
- **Nuove transizioni**: *Pixel che si sgranano*, *Cerchio (fine livello)*, *Blocchi che cadono*, *Tendina a scalini*.
  Nella Sequenza c'e 🎲 *Transizioni tutte diverse*; i video dei reparti e Wrapped cambiano transizione a ogni
  schermata.
- **Pose degli sprite**: esultanza, braccia conserte, pollice su, palleggio, saluto, guanti da portiere, ognuna con
  il suo movimento nei video. *Variate* le sceglie in base al ruolo (portieri con i guanti, attaccanti che esultano...).
- **Sfondi pixel dietro gli sprite**: stadio, notte, pioggia, neve, oppure uno diverso per reparto. Pose e sfondi si
  scelgono nella presentazione per reparti (Convocati > Esporta) e nella Foto di squadra.


## Correzioni della 2.5.1

- **Musica nei video dei reparti (e in Wrapped, Sequenza, editor):** prima la musica chiptune si sentiva solo se
  erano accesi anche i Suoni CRT; ora parte anche da sola. Sopra i pulsanti dei reparti c'e scritto quale audio
  avra il video (musica + suoni, solo musica, solo suoni, muto).
- **Via la foto profilo:** la pagina diventa *Squadra e copertine*, con foto di squadra pixel e copertine in evidenza.

## Novita della 2.5: gli sprite della squadra

- **Sprite gia pronti per tutta la rosa.** "Carica la rosa ufficiale" (Settimana, card La rosa) porta giocatori,
  mister e dirigenti con il loro personaggio pixel, ispirato ai tratti di ognuno (capelli, barba, occhiali,
  cappelli). Nella lista base ci sono ora anche i dirigenti **Manu**, **Choppa** e **Bana**.
  Gli sprite che hai gia personalizzato restano; "Rimetti gli sprite ufficiali a tutti" li riporta all'originale.
- **Editor piu ricco.** Nuove acconciature (ricci, ricci lunghi, mossi, frangia, stempiato...), baffi e pizzetto,
  occhiali spessi, forma del viso (normale, tondo, magro), colore degli occhi, espressione, accessori
  (cappello da pescatore, cappellino al contrario, cappuccio, fascia) con il loro colore e orecchini.
  L'anteprima e animata: vedi subito come si muove lo sprite.
- **Sprite vivi nei video dei reparti.** Oltre a sbattere le palpebre, ogni giocatore fa a turno una mossa sua:
  occhiolino, sorriso, sopracciglia alzate, riflesso sugli occhiali (chi ha gli occhiali da sole non sbatte le
  palpebre). Ogni card fa un saltello quando atterra e uno piccolo a ogni mossa.
- **Foto di squadra pixel.** Tutta la rosa per reparto, con numeri e staff, in 4:5, storia o quadrato, in stile
  Arcade neon o Game Boy: pagina Squadra e copertine (e un download veloce nella card La rosa).

Le foto dei giocatori non sono nel repository: gli sprite sono solo tratti stilizzati scritti in `team_looks.py`.

## Novita della 2.4: Wrapped, sponsor, profilo e copertine

- **🎁 Flamingos Wrapped** (nuova pagina): la stagione, il girone d'andata o un mese in slide retro -
  partite giocate con barra V/N/P, gol fatti e subiti, la vittoria piu bella, la serie migliore, casa e
  trasferta, bomber con avatar, posizione in classifica, finale "GAME SAVED". Le partite arrivano dal
  sito CSI e si possono correggere o aggiungere; i marcatori si scrivono nella pagina. Carosello ZIP e
  video con cambio canale; stile, tema, musica e televisore dall'editor Classifica. I numeri contano nei video.
- **🤝 Sponsor** (Settimana > Sponsor): il logo, scelto dall'archivio, va in un adesivo sotto lo schermo di
  tutte le grafiche, sul televisore del mockup e in una slide "Grazie a" alla fine di sequenze, reparti e Wrapped.
- **📱 Profilo e copertine** (nuova pagina): foto profilo in 4 stili (Neon CRT, Synthwave, Stemma a pixel,
  Rosa pieno) e 10 copertine per le storie in evidenza con icone pixel (Partite, Risultati, Rosa, Classifica,
  Calendario, Matchday, Allenamenti, Foto, Sponsor, Stemma), scaricabili in ZIP.


## Novita della 2.3: la pagina Didascalie

- Nuova pagina **✍️ Didascalie** nel menu: scegli la grafica (Matchday, Convocati, Presentazione reparti,
  Full Time, Classifica, Calendario) e l'app scrive da 6 a 60 didascalie alla volta, tutte diverse,
  con i dati veri della settimana (avversario, giorno, orario, campo, risultato, marcatori, doppiette,
  porta inviolata, posizione, punti dalla vetta, posizioni guadagnate, serie di vittorie, derby, temi).
- **Sei toni**: epico, ironico, retro gamer, telecronaca anni '90, sobrio, da spogliatoio.
- Lunghezza corta / media / lunga, emoji si/no, hashtag nessuno / pochi / tanti (mai oltre i 30 di Instagram).
- **🎲 Altre** per un nuovo giro, ricerca per parola, **⭐ preferite** da tenere da parte.
- Migliaia di combinazioni per tono; le frasi che chiedono un dato mancante vengono saltate.
- **Tag Instagram**: nuova colonna *Instagram* nella rosa; marcatori e convocati vengono taggati.
- Negli editor, in *Esporta*: tre proposte veloci, *Altre tre* e il pulsante per aprire la pagina.


## Novita della 2.2: piu veloce, qualche dettaglio in piu

Velocita (misurata sullo stesso computer, prima/dopo):
- PNG HD: da 0,8-1,3 s a circa 0,17 s (compressione PNG piu rapida, file solo ~3% piu grandi).
- Anteprima trascinabile: da 0,16-0,28 s a 0,01 s, e da 0,8-1,3 MB a 0,2 MB trasferiti al telefono
  a ogni modifica (sfondo in JPEG); se non cambia niente l'anteprima non viene ricalcolata.
- Video: circa 1,5 volte piu veloce (fotogrammi composti direttamente, codifica veryfast).
- Meno memoria occupata su Streamlit Cloud (cache piu piccole), anteprime dei reparti ridisegnate
  solo per il reparto che cambia.

Dettagli:
- **Anteprima veloce** del video (540 px, senza audio) in pochi secondi, accanto a *Genera video HD*.
- Tempo rimanente durante ogni rendering ("62% · circa 4 s").
- Nomi dei file parlanti: `flamingos_matchday_vs-united-flero_29-10.png`; peso del PNG sul pulsante.
- Nella Settimana: conto alla rovescia alla partita ("Mancano 4 giorni...", "Oggi si gioca!",
  "Partita giocata: inserisci il risultato") e barra delle grafiche pronte.


## Novita della 2.1: momenti forti nei video

Tutto nell'animazione **Retro** (Esporta > Video):
- **Matchday**: gli stemmi arrivano dai lati, si scontrano al centro con lampo e schermo che trema, poi il VS.
- **Full Time**: punteggio a slot machine, **GOAL!** se abbiamo segnato, poi **STAGE CLEAR!**, **DRAW GAME**
  o **GAME OVER / CONTINUE?** con fanfara, jingle o musichetta da sconfitta.
- **Classifica**: la nostra riga sale (o scende) dalla posizione della settimana scorsa, con freccia ▲/▼ anche
  nel PNG; corona e coriandoli se siamo primi. La posizione precedente si salva da sola quando aggiorni dal CSI
  (o si scrive a mano in Classifica > Testi e zone).
- **Calendario**: ogni risultato entra con un "ding", la prossima partita lampeggia.
- **Convocati**: luce dorata sul capitano. **Reparti**: i portieri si tuffano, i difensori cadono con un tonfo,
  gli attaccanti scattano, gli avatar sbattono le palpebre e ondeggiano, scintillii sul capitano.
- **Intro PRESS START / PLAYER 1 READY**, **finale** con TV che si spegne o dissolvenza per Reel in loop.
- **Dettagli VHS**: REC che lampeggia, contatore e disturbi di tracking.
- **Musica chiptune** originale generata dall'app, con le entrate a tempo; anche sotto le sequenze video.
- Il video si allunga da solo se intro, animazioni e finale non stanno nella durata scelta.


## Novita della 2.0: facce pixel e reparti

- **Avatar pixel dei giocatori** (Settimana > La rosa > *Avatar pixel dei giocatori*): personaggi stilizzati
  32x32 costruiti con pochi tratti - capelli (ciuffo, corti, rasati, lunghi, ricci, pelato), barba (corta,
  piena, pizzetto, baffi), occhiali (da vista, da sole), sopracciglia - e tre colori. Una foto facoltativa
  suggerisce i colori di pelle, capelli e barba e non viene salvata. Due stili: **Arcade luce neon** (maglia
  rosa, riflesso ciano e rosa) per tutti i preset e **Game Boy** a quattro verdi, usato da solo con il preset
  Pocket verde. Si salva solo la descrizione del personaggio nella rosa del browser.
- **Convocati per reparti** (Convocati > *Esporta*): dopo il riepilogo, una schermata per portieri,
  difensori, centrocampisti, attaccanti e staff, con gli avatar, il numero e il capitano.
  Carosello ZIP (riepilogo + reparti) e video presentazione con cambio canale, suoni e, se attivo, il televisore.
- **Staff nella rosa**: nuovi ruoli ALL (allenatore) e DIR (dirigente); non compaiono tra i convocati.
  Pulsante *Carica la rosa ufficiale* con la rosa 2026/27 (gli avatar gia fatti restano).
- **Import CSI nella Settimana anche incollando la pagina**: apri il girone, *Seleziona tutto* > *Copia*,
  incolla in *Incolla la pagina*: arrivano classifica, prossima partita e calendario come con il segnalibro.
  Tolta la lettura dal link (CSI la blocca).
- **Starting 7 rimosso** dal menu, dalla Settimana e dal kit.


## Novita della 1.9: televisore, animazioni, temi

- **Dentro un vecchio televisore**: in *Esporta* di ogni grafica CRT c'e "📺 Dentro un vecchio televisore".
  La grafica va sullo schermo curvo di un TV a tubo in una stanza buia, con antenna, manopole e
  videoregistratore; la luce dello schermo colora la stanza. Vale per PNG, video e kit, in tutti i formati.
  Nella *Sequenza video* c'e lo stesso interruttore: la manopola dei canali gira a ogni transizione.
- **Animazioni Retro** (predefinite nei video): testi scritti come su un terminale con il cursore,
  stemmi che entrano con un glitch RGB, VS e esito che esplodono, punteggio del Full Time che conta
  fino al risultato, classifica e calendario che si riempiono riga per riga, accensione del TV
  all'inizio (si puo togliere) e un leggero sfarfallio. I suoni seguono ogni effetto.
  *Classica* rimette la vecchia dissolvenza.
- **Temi per eventi e stagioni** (*Stile* > *Tema*): Derby, Big match, Ultima giornata, Halloween,
  Natale, Capodanno. Cambiano accenti e dettagli intorno allo schermo (ragnatele, lucine, nastro di
  pericolo, angoli dorati, bandiera a scacchi) e aggiungono particelle che si muovono nei video
  (pipistrelli, neve, scintille, coriandoli, fuochi). Il rosa Flamingos non cambia mai.
  In *Automatico* il tema si sceglie da solo: dalla partita (campo "Che partita e?" nella Settimana:
  big match se siamo entrambe in alto in classifica, ultima giornata se il calendario CSI non ha altre
  nostre partite, derby a mano), altrimenti dalla data (Halloween 24/10-2/11, Natale 1-28/12,
  Capodanno 29/12-6/1).


## Novita della 1.8: tutto in ordine

- **Pagina "La tua settimana"** come punto di partenza: ① aggiorna dal sito CSI
  (link al girone e segnalibro), ② partita della settimana, ③ la rosa,
  ④ le sei grafiche con anteprima, stato (Pronta / Da completare) e pulsante
  Apri, e il kit ZIP di tutte le grafiche.
- **Editor in tre schede**: *Contenuti*, *Stile*, *Esporta* a sinistra,
  anteprima trascinabile sempre visibile a destra. La barra laterale contiene
  solo il menu e l'archivio. Didascalie, PNG, video e progetti stanno in Esporta.
- **La rosa salvata una volta**: nome, numero e ruolo dei giocatori nel browser.
  I Convocati si scelgono dalla rosa (e si correggono in una tabella unica), i
  sette della Starting 7 da un menu per ruolo, i gol del Full Time con
  *+ Gol* (giocatore e minuto).
- **Memoria della settimana**: partita, classifica, calendario e partite lette
  dal CSI si salvano da soli nel browser e tornano alla riapertura dell'app.
- **Fix**: l'archivio del browser rifiutava i progetti Classifica e Calendario
  (e i backup che li contenevano). Ora accetta tutti i modelli.


## Novita della 1.7

- **Prossima partita in automatico.** Il segnalibro *Invia a Flamingos* (versione 2)
  manda all'app tutta la pagina del girone CSI LIVE: con un tocco arrivano
  classifica, prossima partita (avversario, casa o trasferta, data, orario, campo
  e giornata, ritrovo un'ora prima) e calendario del mese. La partita viene
  copiata in tutti gli editor come la *Partita della settimana*. La lettura avviene
  nell'app: i miglioramenti arrivano senza reinstallare il segnalibro. Chi aveva
  la prima versione deve sostituirla una volta.
- **Calendario del mese**, nuovo editor: fino a 8 partite con giorno, data, casa
  o trasferta, orario o risultato. Vittorie in verde, pareggi in giallo,
  sconfitte in rosso, prossima partita in rosa con NEXT. Si riempie dal sito o a mano.
- **Classifica a zone:** prime tre in verde (promozione diretta), quarta e quinta
  in viola (spareggio), noi sempre in rosa, con legenda. Posti, colori ed
  etichette si cambiano in *Testi e contenuti* e *Palette e atmosfera*.
- **Suoni CRT** nei video, generati dal codice (nessun file audio o diritto):
  fruscio del cambio canale, spegnimento e accensione del tubo, glitch, nastro
  che si riavvolge, rolling, bip arcade quando compaiono gli elementi e un
  leggero ronzio. Attivi di default, con volume, nelle sequenze e in ogni editor.
- **Didascalie per Instagram** in stile pixel retro, da copiare con un clic:
  almeno tre proposte per ogni grafica. Full Time cambia testi con il risultato
  (goleada, vittoria, pareggio, sconfitta, rigori) e cita i marcatori; la
  Classifica con la nostra posizione (vetta, promozione, spareggio, rimonta).


## Novita della 1.6

- **Grafiche piu luminose per Instagram.** Nuovo cursore *Luminosita per
  Instagram* (Palette e atmosfera, valore consigliato 55): schiarisce sfondo e
  cornice con una curva che apre le ombre, senza toccare i testi. La luminosita
  media del post e passata da circa 30 a 70-175 su 255 secondo il preset.
  I progetti salvati con la 1.5 ricevono automaticamente il valore 55; con 0
  ritrovi l'aspetto della 1.5.
- **11 preset davvero diversi.** I sei preset esistenti hanno ora sfondi propri
  (righe pastello, bande corallo, notte synthwave, carta millimetrata, prato a
  strisce) e si aggiungono cinque mondi nuovi: **VHS Play**, **Televideo**,
  **Pocket verde**, **Tabellone stadio** e **Poster riso** (il preset chiaro).
- **Classifica**, nuovo editor: la classifica del girone su qualsiasi preset,
  con la nostra squadra evidenziata, fino a 16 squadre, colonne complete
  (G V N P GF GS PT) o compatte (G, DR, PT). I dati si caricano dal link
  (Tuttocampo o simili), incollando la tabella copiata dal sito o a mano.
- **Sequenza video** con transizioni CRT: scegli da 2 a 5 grafiche in ordine
  (es. Matchday > Convocati) e tra una e l'altra *Cambio canale*, *Spegni e
  riaccendi*, *Glitch RGB*, *Riavvolgimento VHS*, *Rolling verticale* o *Taglio
  netto*. Anteprima a fotogrammi e MP4 in 1:1, 4:5 o 9:16.
- **Partita della settimana** nella barra laterale: avversario, casa/trasferta,
  data, giornata, orari, campo e stemma avversario si scrivono una volta e si
  applicano a tutti gli editor. Layout, colori e preset restano i tuoi.
- **Kit partita**: tutte le grafiche scelte in un file ZIP con un clic.

### La classifica con un tocco: il segnalibro "Invia a Flamingos"

CSI LIVE e Tuttocampo rifiutano le letture fatte dal server dell'app (errore
403). Per questo la scheda **Dal sito CSI (un tocco)** della Classifica offre un
segnalibro: sulla pagina del girone (per noi CSI LIVE, Serie C Girone D) lo
tocchi e l'app si apre con la classifica gia caricata, senza copiare nulla.

- **Mac:** trascina il pulsante *Invia a Flamingos* nella barra dei Preferiti.
- **iPhone / iPad:** aggiungi un segnalibro qualsiasi, poi in *Modifica* sostituisci
  l'indirizzo con il codice mostrato nell'app.

Il segnalibro legge solo la tabella che il browser sta mostrando e la passa
all'app nell'indirizzo; non usa account o password. Restano disponibili
*Incolla la tabella*, *Modifica a mano* e la lettura dal server per i siti che
la permettono. Controlla sempre i numeri prima di pubblicare.

## Aggiornare dalla 1.4

Estrai lo ZIP e sostituisci **tutto il contenuto del progetto**, mantenendo le
sottocartelle. Non basta cambiare `app.py`: servono anche i nuovi renderer,
`crt_presets.py`, `crt_common.py`, `pixel_fonts.py`, i frontend e gli asset.
Lo ZIP contiene i file direttamente nella radice, come quello della 1.4.
Il punto di ingresso resta `app.py`.

Prima di aggiornare, scarica un backup dall'archivio dell'app. Il database browser
mantiene nome e schema precedenti; i progetti e i backup 1.4 sono importabili.
Un backup con i nuovi modelli non e invece destinato alla vecchia app 1.4.

Servono Python 3.10 o successivo e le dipendenze aggiornate:

```bash
python -m pip install --upgrade -r requirements.txt
streamlit run app.py
```

Il requisito minimo Streamlit passa a 1.54. Le altre dipendenze rimangono Pillow,
NumPy, imageio e imageio-ffmpeg. Nessuna credenziale da configurare. Il pacchetto
contiene il codice aggiornato: non modifica automaticamente un repository o
un'app gia distribuita online.

## Gli editor

### Full Time

Il preset iniziale usa **lo stesso televisore originale del Matchday**. Il file
`assets/matchday_crt.png` non e stato sostituito. Sono modificabili titolo,
competizione / giornata, data, squadre, stemmi e punteggio da 0 a 99 per lato.

La scelta **La nostra squadra e: Casa / Ospiti** rende corretto l'esito automatico
Vittoria, Pareggio o Sconfitta anche in trasferta. L'esito puo essere nascosto.
Per una partita decisa ai rigori, inserisci il punteggio pari prima della serie e
i rigori realizzati: compare una riga separata `D.C.R.` e l'esito tiene conto
anche dei rigori. Se il punteggio di gioco non e pari, la riga dei rigori non viene
esportata e viene mostrato un avviso. Un pareggio nella serie viene segnalato.

I marcatori hanno due colonne indipendenti e possono essere nascosti. Usa al
massimo **6 righe per squadra**, per esempio:

```text
ROSSI 12', 38'
BIANCHI 26'
VERDI 51'
```

Le righe oltre la sesta sono segnalate e non vengono disegnate. I minuti e i nomi
sono testo libero: il punteggio non e calcolato dai marcatori. La dimensione viene
adattata allo spazio disponibile, con righe separate anche nel caso di 6 nomi.

**Riusa i dati degli altri editor** copia squadre, data, stemmi e lato della nostra
squadra dal Matchday aperto nella sessione. Non cambia punteggio e marcatori.
Prima di copiare dati da un progetto salvato, aprilo nell'editor Matchday.

### Convocati

Un editor distinto dalla formazione Starting 7: serve a pubblicare **l'elenco dei
convocati, compresa la panchina**, e le informazioni per la partita.

Gestisce da **7 a 18 giocatori**, con numero, nome, ruolo e capitano. I ruoli sono
P, D, C e A; `-` permette di non indicarlo. Un asterisco identifica il capitano.
Nella grafica compare una legenda. Ogni riga e trascinabile individualmente.
Ridurre il numero dei convocati nasconde le ultime righe senza cancellarne i dati.
Numeri duplicati, piu capitani e nomi vuoti vengono segnalati.

La testata include squadra, avversari e data; il pannello inferiore contiene
**ritrovo, calcio di inizio e campo / indirizzo**. I nomi iniziali sono segnaposto.

Puoi copiare i sette giocatori da Starting 7 senza cancellare i posti dall'ottavo
in poi, oppure copiare la partita dal Matchday. La copia usa i dati della sessione
corrente, non un progetto salvato che non e stato aperto. Il ritrovo resta da
compilare separatamente.

### Matchday Screen e Starting 7

Matchday mantiene squadre, stemmi, VS, data, orario, luogo e animazione. Ora usa
anche i nuovi preset, i due font e il formato Post 4:5. Nelle nuove grafiche il
font iniziale e CRT Terminal; i progetti 1.4 conservano la scelta salvata.

Starting 7 mantiene l'impaginazione sul campo, i sette giocatori e l'export Story.
Ha accesso ai nuovi font; i preset degli oggetti CRT si applicano invece a
Matchday, Full Time e Convocati, non sostituiscono il campo di Starting 7.

## I preset da alternare nella stagione (11 originali + 12 della 2.7 + 8 della 3.0)

La sezione **Preset CRT e rotazione di stagione** offre:

| Preset | Oggetto e carattere visivo |
| --- | --- |
| TV CRT originale | Stesso televisore del Matchday, neon rosa e ghiaccio |
| Console portatile | Scocca lilla, croce direzionale, pulsanti pixel |
| Mixtape | Musicassetta, bobine e palette corallo |
| Arcade club | Cabinato, marquee, joystick e pulsanti |
| Save the game | Floppy disk turchese, etichetta e otturatore |
| Tactics board | Lavagna tattica, clip e magneti da calcio a 7 |
| VHS Play | Blu del videoregistratore, PLAY, contatore e tracking |
| Televideo | Pagina 101, mosaici e i quattro tasti colorati |
| Pocket verde | Console grigio chiaro, schermo a quattro verdi |
| Tabellone stadio | Tabellone in acciaio, LED ambra, riflettori e tifosi |
| Poster riso | Carta crema, retini e inchiostri sfalsati: il preset chiaro |

Le cinque nuove cornici sono pixel art originale disegnata dal renderer, non
semplici cambi di colore della tele. Tutte mantengono schermo scuro, neon e
scanline regolabili. Il catalogo visivo e incluso nell'app.

In **Manuale** scegli un preset o premi Preset successivo. In **Per giornata**
imposta il numero della giornata: 1 usa TV, 2 Console, 3 Mixtape, 4 Arcade,
5 Floppy, 6 Lavagna, 7 VHS, 8 Televideo, 9 Pocket, 10 Stadio, 11 Poster,
12 ricomincia da TV. Il numero arriva fino a 80. La giornata della Partita della
settimana aggiorna anche questo valore.
La rotazione e una regola di selezione grafica, **non un calendario di
pubblicazione automatica su Instagram**.

Il cambio di preset modifica cornice e palette, ma conserva testi, risultati,
rose, stemmi, font e coordinate. Per abbinare anche il carattere suggerito premi
**Abbina il font del preset**. Puoi poi personalizzare ogni colore. Un successivo
cambio di preset applichera la nuova palette. Preset, giornata e modalita di
rotazione sono salvati nel progetto.

## Due nuovi caratteri pixel

**CRT Terminal** usa un alfabeto monospaziato 5 x 7. **CRT Scoreboard** usa un
alfabeto separato compatto 3 x 5, con proporzioni allargate da tabellone. Entrambi
includono lettere, cifre, punteggiatura e accenti italiani; il testo viene portato
in maiuscolo. Simboli non supportati sono sostituiti da `?`.

Sono caratteri bitmap disegnati dal codice in `pixel_fonts.py`, non file TTF / OTF
scaricati o font di sistema distribuiti nel pacchetto. Funzionano senza rete e non
richiedono caricamenti. Restano disponibili Sans Bold, Monospace Bold, Pixel Arcade
e i font personali salvati nell'archivio. I font personali mantengono le minuscole.

Sans e Monospace cercano i font sul computer dell'app, con fallback incorporato
in Pillow. Il risultato di questi fallback puo variare tra sistemi; un font
personale caricato rende esplicita la scelta. Nessun file di font di sistema e
incluso nello ZIP.

## Editor ed esportazione

Trascina contenuti, stemmi e giocatori; cornice e pannelli restano nello sfondo.
Puoi usare coordinate numeriche, frecce, Maiusc + frecce, annulla / ripeti,
aggancio agli assi, guide e zoom. Le guide non vengono esportate. Le coordinate
logiche rimangono 540 x 960, anche nelle esportazioni ad alta risoluzione.

Per i tre editor CRT sono disponibili **Post 1:1 (1080 x 1080), Post 4:5
(1080 x 1350) e Story 9:16 (1080 x 1920)**. I Post sono ritagli centrali della
stessa composizione, non impaginazioni indipendenti. Tutti i layout iniziali
rientrano nel quadrato; spostamenti fuori formato generano avvisi. Starting 7
mantiene Story 9:16.

PNG Fine compone a 2160 px di larghezza e riduce a 1080 con antialias. PNG Standard
lavora direttamente a 1080, riduce il carico e puo dare un bordo pixel piu netto.
La cornice fotografica originale non acquisisce dettagli nuovi aumentando
l'esportazione. Apri il file scaricato al 100% per valutare le scritte.

L'export MP4 usa H.264 / CRF 18, senza audio, 12 / 15 / 24 / 30 FPS e 5-18 secondi
per i modelli CRT, 7-18 per Starting 7. Sono disponibili larghezza 1080 o 540.
Per l'MP4 ridotto 4:5 la misura e **540 x 676**, con una riga di bordo aggiunta per
avere dimensioni pari: il contenuto non viene stirato. A 1080 il 4:5 resta
esattamente 1080 x 1350. Il pulsante di download appare dopo la generazione.

Le animazioni fanno comparire i contenuti e una scansione CRT; non sono modelli
con effetti audio, montaggio di filmati o generazione AI.

## Archivio, progetti e backup

Font TTF / OTF (massimo 5 MB) e stemmi PNG / JPEG / WebP (massimo 12 MB e
20 megapixel) sono caricabili dall'archivio della barra laterale. Il limite e
24 file e 32 MB complessivi. I file vengono validati nel browser e dal renderer.

La libreria usa **IndexedDB dello stesso browser, profilo, sito e dispositivo**.
Non e cloud e non sincronizza telefono e computer. I file raggiungono la sessione
Python per essere renderizzati e possono rimanere nelle cache in memoria; non
vengono aggiunti al repository o a una libreria pubblica sul server.

**Salva progetto nel browser**, sotto l'editor, conserva la grafica corrente; lo
stesso nome nello stesso modello aggiorna il progetto. Il limite e 50 progetti.
Non c'e salvataggio automatico. Passare da un editor all'altro nella sessione
conserva i dati, ma chiudere una sessione senza salvare puo perderli.

**Scarica backup** crea un JSON con file e progetti, non con i PNG o gli MP4.
**Importa backup** unisce l'archivio chiedendo conferma. I riferimenti a file mancanti
mostrano un avviso e usano un sostituto: il progetto non ricrea un font rimosso.
Condividi i font personali nei backup solo quando la loro licenza lo permette.

Il cambio di indirizzo dell'app, la cancellazione dei dati del sito e le sessioni
private possono rendere indisponibile la libreria. La richiesta di conservazione
al browser non sostituisce un backup. Se lo storage e bloccato, l'app segnala
**Solo sessione / Non salvato**, senza dichiarare una persistenza che non c'e.

## Verifiche

**1.6:** 47 test automatici (`tests/test_v16.py` piu quelli della 1.5) passano:
undici preset distinti tra loro, luminosita superiore a 55 su ogni preset,
lettura della classifica da quattro formati diversi, classifica senza tagli in
ogni preset fino a 16 squadre, partita condivisa in casa e trasferta, tutte le
transizioni e un MP4 di sequenza. Tutte le pagine sono state eseguite con un
sostituto di Streamlit, pulsanti compresi. Non sono stati verificati in questo
ambiente l'avvio del server Streamlit reale e la lettura del link Tuttocampo,
che il sandbox di sviluppo non poteva raggiungere.

I risultati effettivi e i limiti dell'ambiente sono in `TEST_REPORT.md`.
Il rendering, i nuovi schemi e i protocolli dei componenti sono stati verificati.
L'avvio completo del server Streamlit e la persistenza reale di IndexedDB non
sono stati verificati in questo ambiente: installazione di Streamlit e accesso
browser al server locale erano bloccati. Non e una certificazione del deploy.

```bash
python -m unittest discover -s tests -v
python tests/editor_smoke.py
python tests/v15_browser_smoke.py
python tests/browser_smoke.py
```

I test browser richiedono Playwright e Chromium; l'ultimo richiede anche accesso
a un server HTTP locale. Il test AppTest viene saltato se Streamlit non e presente.
I test non distribuiscono o conservano font di sistema nei file di progetto.

Per ricostruire il catalogo dai renderer:

```bash
python tools/build_previews.py
```

I contenuti del catalogo sono esempi dimostrativi, non partite o risultati reali.
Le dipendenze API sono documentate dalle fonti primarie:

- Streamlit: https://docs.streamlit.io/develop/api-reference
- AppTest: https://docs.streamlit.io/develop/api-reference/app-testing/st.testing.v1.apptest
- Pillow: https://pillow.readthedocs.io/en/stable/reference/Image.html
- Storage browser: https://developer.mozilla.org/en-US/docs/Web/API/Storage_API/Storage_quotas_and_eviction_criteria
