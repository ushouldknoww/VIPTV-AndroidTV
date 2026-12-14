# Registro modifiche

## 1.0

Prima versione di **VIPTV AndroidTV**.

- **Prima configurazione più semplice**: una playlist nuova viene salvata sul dispositivo senza chiedere come conservare le credenziali (la scelta resta in Modifica). Con il Magic Remote, un pulsante premuto mentre si scrive in un campo (es. **Avanti**) funziona alla prima pressione: prima la tastiera a schermo si chiudeva, la pagina si spostava e il clic andava perso, lasciando aperto il modulo.
- **App Android TV** (Android 5.0 e successivi, Android TV e Google TV): interfaccia a schermo intero in una WebView, video con **ExoPlayer (Media3)**: HLS, MPEG-TS in diretta, MP4, MKV, H.265 e audio Dolby secondo il dispositivo, tracce audio e sottotitoli, sottotitoli esterni.
- Anteprima di TV in diretta sopra la pagina e player a schermo intero sotto la pagina trasparente; dall'anteprima allo schermo intero senza riconnessione; bande nere intorno ai video non 16:9.
- **Richieste ai provider attraverso l'app** (`NetProxy`): le playlist si caricano anche dai pannelli che non mandano intestazioni CORS. Redirect seguiti dall'app con l'indirizzo finale passato alla pagina (la regola HTTPS resta valida), errori di rete e timeout riportati come tali, risposte gzip decompresse.
- **Telecomando**: INDIETRO, tasti colorati, tasti media e CH± tradotti per l'interfaccia; ⏭/⏮ come CH± per i telecomandi che non li hanno; **OK tenuto premuto** apre il menu dei tasti colorati, ricordato nella barra dei suggerimenti; OK su un campo apre la tastiera.
- **Sincronizzazione con Supabase** (Impostazioni › Sincronizzazione): Continua a guardare e segni VISTO uguali su tutti i dispositivi con lo stesso account (VIPTV AndroidTV, VIPTV WebOS), per playlist e profilo familiare.
  - **Configurazione dal TV**: **Collega Supabase** (indirizzo del progetto, anche solo il nome, e chiave pubblica in un solo modulo, verificati prima di salvarli), poi **Accedi** con email e password, con **Crea account** proposto se l'account non esiste. Dopo l'accesso: Account (uscita) e Sincronizza ora. Facoltativo `js/config.js` per avere il progetto già pronto. Script `supabase/viptv_sync.sql`.
  - **Salvataggi** ogni 30 s di visione e subito a pausa, cambio episodio, uscita dal player e passaggio in background; invio entro pochi secondi, immediato in background.
  - **Conflitti**: ora del server e unione parte per parte sul server; una posizione vecchia arrivata in ritardo non sovrascrive quella giusta.
  - **Senza rete** l'app usa la cronologia locale e invia le modifiche al ritorno della connessione.
- **Home**: mosaico di immagini sfocate dietro le tessere Film e Serie TV, con titolo leggibile e tinta d'accento sulla tessera selezionata.
- **Icona e banner**: fondo color panna, V verde acqua (`#1fb5a3`) e stella grafite (`#3b3d41`) sulla verticale della punta della V.
- **Player** con interfaccia nuova: titolo grande, barra di avanzamento con cursore spostabile (Sinistra/Destra, più veloce tenendo premuto, salto al rilascio, INDIETRO annulla), pulsanti rotondi con icona, guida dei canali in un riquadro; 0–9 saltano allo 0–90% di un film.
- **Serie**: intestazione con locandina, trama, genere e voto; stagioni come schede che scorrono in orizzontale (anche oltre 8 stagioni); episodi come schede orizzontali con immagine, durata, trama e avanzamento. Anteprime degli episodi cercate in più campi del provider (`movie_image`, `cover_big`, `thumbnail`, `still_path` di TMDB…), indirizzi con spazi corretti, e in mancanza lo sfondo o la locandina della serie.
- **Prossimo episodio**: 90 secondi prima della fine di un episodio compare in basso a destra un riquadro grigio chiaro con il titolo del successivo; OK lo avvia, INDIETRO lo chiude. Con i comandi aperti si sposta sopra la barra di avanzamento ed è uno dei pulsanti: Su dalla barra lo seleziona (colore d'accento) e OK lo avvia. Il tempo si sceglie in Impostazioni › Riproduzione: 60, 90 (predefinito), 120 o 150 secondi. Mai sui film, nemmeno su quelli delle saghe che alcuni provider mettono tra le Serie (video di 75 minuti o più).
- **Film e Serie**: ricerca in alto a sinistra sopra le categorie.
- **Moduli**: OK su un campo apre la tastiera anche con i telecomandi che si presentano come tastiera completa (prima scendeva al campo sotto); «Fine» chiude la tastiera e lascia il campo selezionato; cursore alla fine del testo.
- **Password Xtream**: pulsante con l'occhio dentro la riga del campo per mostrarla o nasconderla.
- **Emoji** nei nomi delle playlist: quelle scritte dalla tastiera o dall'app Google TV sul telefono vengono salvate e mostrate.
- **Continua a guardare**: anteprima a sinistra (locandina, titolo, avanzamento); prima i film, poi l'intestazione «SERIE» (intestazioni in maiuscolo e grandi) con una riga per serie (ultimo episodio visto); il tasto BLU chiede conferma prima di rimuovere.
- **4K e flussi lenti**: l'avvio aspetta finché i dati arrivano (fino a 2 minuti) invece di ricominciare dopo 20 s; buffer basato sul tempo per i bitrate alti; messaggio con codec e risoluzione se il dispositivo non decodifica il video, con il motivo quando è noto (risoluzione massima del decoder del dispositivo, nessun decoder per il formato, Dolby Vision profilo 5).
- **Dolby Vision senza decoder Dolby Vision**: i profili 4, 7 e 8 si riproducono con il normale decoder H.265 (strato base HDR10/SDR). Prima i profili 7 (remux da Blu-ray UHD) davano «non riesce a decodificare il video (video/dolby-vision…)».
- **VISTO** in verde accanto alla durata degli episodi (pagina della serie) e dei film (scheda del film) guardati fino alla fine.
- **Firma** «Pane&Vì» in basso a destra.
- **Tasti colorati**: VERDE aggiunge o toglie dai preferiti ovunque (TV in diretta, Film, Serie, Preferiti, player); in TV in diretta ROSSO sposta, VERDE preferito, GIALLO Replay. Stesso ordine nel menu di OK tenuto premuto.
- **Versione 1.0** indicata nella schermata di benvenuto e nelle Impostazioni.
- **Qualità degli stream HLS**: con più qualità disponibili si parte subito da quella HD/4K (stima iniziale della connessione 15 Mbit/s invece di 1–3) invece di iniziare dalla più bassa.
- **Canali live non decodificabili**: invece di riconnettersi all'infinito si fermano con il messaggio del decoder.
- **Replay**: prima l'archivio in HLS (`.m3u8`), poi MPEG-TS e `timeshift.php`.
- Funzioni dell'interfaccia: playlist Xtream e M3U, TV in diretta con anteprima e guida, Film e Serie con ricerca, Replay, Guida TV, preferiti e modalità spostamento, Continua a guardare, profili e controllo genitori, nove temi, otto colori d'accento, otto lingue, backup sul dispositivo, timer di spegnimento, Stream Health.
