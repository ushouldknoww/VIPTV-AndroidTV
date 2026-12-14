# VIPTV AndroidTV 1.0

Player IPTV per **Android TV** (Google TV, box e TV Android) per playlist **Xtream Codes** e **M3U** fornite dall'utente. ID app: `com.viptv.app`. VIPTV non fornisce canali né abbonamenti: usa solo sorgenti e contenuti che hai il diritto di vedere.

## Compatibilità e risoluzione

| | |
|---|---|
| Sistema | **Android 5.0 e successivi** (`minSdk 21`), Android TV e Google TV. L'interfaccia è scritta in JavaScript ES5 e CSS senza grid, `gap`, `inset`, `aspect-ratio` e `min()/clamp()`, quindi funziona anche con versioni datate di Android System WebView (Chromium 53). `tests/compat-check.js` lo verifica a ogni modifica. |
| Risoluzione | Il layout è progettato a 1920×1080 e viene scalato sulla finestra. Su un TV 1080p (960×540 dp, densità 2) viene disegnato a 1920×1080 pixel reali, e a 4K sui dispositivi con interfaccia 4K. Il video passa dal decoder hardware ed è sempre alla risoluzione nativa dello stream. |
| Video | **ExoPlayer (Media3 1.6.1)**: HLS, MPEG-TS in diretta, MP4, MKV; H.264, H.265/HEVC, AV1/VP9 se il dispositivo li decodifica; AAC, MPEG audio e Dolby (AC-3, E-AC-3) secondo il dispositivo o il passthrough HDMI. |
| Rete | Le richieste di dati della pagina le fa l'app (`NetProxy`), quindi i pannelli senza intestazioni CORS funzionano. |
| Memoria persistente | `localStorage` per stato e impostazioni, IndexedDB per la playlist M3U in cache. PIN e archivio cifrato usano WebCrypto. Backup Android disattivato (`allowBackup="false"`): le credenziali non finiscono nei backup del sistema. |

## Compilare l'APK

Requisiti: Android Studio recente (2025 o successivo), con Android SDK 35. La prima sincronizzazione scarica Gradle 8.14.3, Android Gradle Plugin 8.10.1, Kotlin 2.1.21 e Media3 1.6.1.

1. Android Studio › **Open** › la cartella **VIPTV AndroidTV**.
2. Attendi la sincronizzazione Gradle. Se chiede di installare la piattaforma SDK 35, clicca **Install**. Un eventuale invito ad aggiornare l'Android Gradle Plugin si può ignorare.
3. **Build › Build App Bundle(s) / APK(s) › Build APK(s)**. L'APK di debug esce in `app/build/outputs/apk/debug/app-debug.apk`.

Da terminale, nella cartella del progetto:

```sh
./gradlew assembleDebug        # Windows: gradlew.bat assembleDebug
```

Su Mac, se Java non viene trovato: `export JAVA_HOME="/Applications/Android Studio.app/Contents/jbr/Contents/Home"`.

Per una versione firmata da distribuire: **Build › Generate Signed App Bundle / APK** con una tua chiave. Non mettere la chiave nel progetto.

## Installare sul TV

1. Sul TV: Impostazioni › Preferenze dispositivo › Info (su Google TV: Sistema › Informazioni). Premi 7 volte **Build** per attivare le Opzioni sviluppatore, poi attiva **Debug USB** o **Debug di rete**.
2. Dal computer, sulla stessa rete:
   ```sh
   adb connect IP_DEL_TV:5555
   adb install -r app/build/outputs/apk/debug/app-debug.apk
   ```
   La prima volta il TV chiede di autorizzare il computer. Su Google TV con «Debug wireless» serve prima `adb pair IP:PORTA` con il codice mostrato sul TV.
3. In alternativa, con il TV collegato via adb, premi **▶ Run** in Android Studio: installa e avvia l'app.

VIPTV compare nella riga delle app con il suo banner. Se dopo un aggiornamento vedi ancora il banner vecchio, disinstalla l'app e reinstallala.

**Debug**: con l'APK di debug, `chrome://inspect` in Chrome sul computer apre gli strumenti per sviluppatori sulla pagina. `adb logcat -s VIPTV` mostra i messaggi della console e gli errori di riproduzione.

## Come è fatta

| Parte | Cosa fa |
|---|---|
| `MainActivity.kt` | WebView a schermo intero che apre l'interfaccia da `file:///android_asset/index.html`. Traduce i tasti del telecomando, apre la tastiera, gestisce OK tenuto premuto. |
| `VideoController.kt` | Un solo ExoPlayer per tutta l'app: stream, tracce audio, sottotitoli, codec, posizione del video sullo schermo. |
| `NetProxy.kt`, `HttpFetch.kt` | Le richieste GET di dati (API Xtream, M3U, XMLTV, meteo, sottotitoli) le fa l'app e le restituisce alla WebView con le intestazioni CORS. L'app segue i redirect e passa alla pagina l'indirizzo finale (`X-VIPTV-URL`), gli errori di rete e i timeout arrivano come tali (`X-VIPTV-Error`), le risposte compresse vengono decompresse. |
| `Bridge.kt` | `window.VIPTVAndroid` nella pagina: comandi del player, uscita, campo di testo attivo. |
| `RemoteKeys.kt` | Tasti Android → codici tasto dell'interfaccia (`Core.KEY`). |
| `assets/js/platform.js` | Lato pagina: riceve i tasti e sostituisce il `<video>` con `NativeVideo`, che ha la stessa interfaccia ma è riprodotto da ExoPlayer. |

**Video sullo schermo**:
- a schermo intero il video nativo sta *sotto* la WebView e la pagina diventa trasparente, così l'OSD e i dialoghi restano sopra il video;
- nell'anteprima di TV in diretta il video sta *sopra* la WebView, nel riquadro dell'anteprima, e viene nascosto quando un dialogo lo copre;
- aprendo il canale dall'anteprima, lo stream passa allo schermo intero **senza ricollegarsi**;
- lo User-Agent dello stream è lo stesso delle richieste della pagina (alcuni pannelli Xtream lo controllano).

Aperta in un normale browser (sviluppo e test), l'interfaccia usa un `<video>` HTML5 al posto di ExoPlayer.

## Primo avvio

Alla primissima accensione compare la schermata di **benvenuto**, nella lingua del TV se VIPTV la conosce (altrimenti in inglese). Da lì puoi:

- cambiare lingua con il pulsante «Lingua» (la schermata si ridisegna subito nella lingua scelta);
- aggiungere una playlist **Xtream Codes** o **M3U / M3U8**;
- **saltare** (pulsante «Salta per ora» o INDIETRO) e aggiungere la playlist più tardi da **Impostazioni › Playlist**.

La schermata non ricompare ai riavvii successivi. Ricompare solo dopo un ripristino completo.

Per aggiungere una playlist (dal benvenuto, oppure da Impostazioni › Playlist › **Aggiungi playlist**):

1. Scegli Xtream o M3U.
2. Compila i campi (OK su un campo apre la tastiera). Per Xtream puoi incollare l'intero link `get.php?username=…&password=…`: nome utente e password vengono letti da lì.
3. Scegli dove tenere le credenziali:
   - **Salva su questo TV**: collegamento automatico a ogni accensione. Sono in una chiave separata e **mai** incluse nei backup.
   - **Cifra con passphrase**: AES-256-GCM; all'avvio compare la richiesta di sblocco.
   - **Solo per questa sessione**: dimenticate alla chiusura.
4. Per un server HTTP compare un avviso esplicito, perché credenziali e video viaggiano in chiaro.

**Modifica** di una playlist esistente: il profilo resta lo stesso anche se cambi indirizzo o nome utente (per esempio quando il provider cambia dominio), quindi preferiti, cronologia e ordine personalizzato restano.

**Collegamento all'avvio**: se il provider non risponde (rete non ancora pronta, server momentaneamente giù), l'app riprova da sola dopo 3, 6, 15, 30 e 60 secondi e subito quando la rete torna. Nel frattempo la Home mostra «Collegamento a … in corso». Credenziali rifiutate o abbonamento scaduto non vengono ritentati.

## Telecomando

| Tasto | Funzione |
|---|---|
| Frecce, OK | Navigazione. Su/Giù escono sempre dai campi di testo; Sinistra/Destra ne escono ai bordi del testo. |
| OK su un campo di testo | Apre la tastiera sullo schermo. «Fine» sulla tastiera la chiude e il campo resta selezionato: Su/Giù passano agli altri campi. Il cursore si mette alla fine del testo, così Destra esce subito dal campo. |
| **OK tenuto premuto** | **Menu dei tasti colorati** (Rosso, Verde, Giallo, Blu), per i telecomandi che non li hanno. Il tasto scelto agisce sull'elemento selezionato. La barra dei suggerimenti lo ricorda dove servono i colori. Con OK la selezione parte al rilascio del tasto, così la pressione lunga viene riconosciuta. |
| INDIETRO | Torna alla schermata precedente. Nel player: prima nasconde i comandi, poi chiude. In Home chiede conferma per uscire. |
| ROSSO | **Modalità spostamento** della categoria, del canale o del titolo selezionato (TV in diretta, Film, Serie, Preferiti): le frecce lo spostano (CH± di una pagina), OK o ROSSO conferma, INDIETRO annulla. |
| VERDE | Aggiunge o toglie dai **preferiti**, ovunque (TV in diretta, Film, Serie, Preferiti, player). |
| GIALLO | **Replay** del canale selezionato in TV in diretta (Xtream, canali con archivio). |
| BLU | Rimuove la voce in «Continua a guardare». |
| CH+ / CH−, Pagina su/giù, ⏭ / ⏮ | Pagina successiva/precedente nelle liste. Nel player: canale successivo/precedente. ⏭/⏮ servono per i telecomandi senza CH±. |
| 0–9 | Numero del canale (TV in diretta e player). Si cerca il numero proprio del canale, anche nelle altre categorie; mai la posizione in lista. |
| ▶ ⏸ ⏯ ⏹ ◀◀ ▶▶ | Riproduzione; ±30 s nei film, negli episodi e nel Replay. |
| Sinistra/Destra nel player | Spostano il cursore sulla barra di avanzamento (più veloce tenendo premuto: 10 s, poi 30 s, 1 min, 2 min). Il salto avviene quando smetti di premere o con OK; INDIETRO annulla. |
| 0–9 nel player di un film | Salto allo 0–90% della durata. |
| Info | Pannello informazioni nel player. |
| Mouse o air mouse | Il passaggio sopra un elemento lo seleziona. Un clic fuori dal campo di testo in uso chiude la tastiera. |

## Funzioni

- **Home**: tessere TV in diretta, Film, Serie TV, Continua a guardare e Guida TV. **Film** e **Serie TV** hanno sullo sfondo un mosaico di immagini sfocate (`img/home-mosaic.jpg`, metà sinistra e metà destra), scurito per leggere il titolo e tinto con il colore d'accento quando la tessera è selezionata. In alto: data e ora (aggiornate al minuto), meteo facoltativo (Open-Meteo, senza account), scadenza dell'abbonamento Xtream, pulsanti Aggiorna catalogo e **Impostazioni** (le Impostazioni si aprono solo da qui).
- **Aggiorna catalogo**: interroga di nuovo il provider (Xtream: account e scadenza; M3U: la playlist viene riscaricata, ignorando la cache) e ricarica le categorie. Se non riesce, lo dice e mostra il motivo.
- **Barra in alto**: TV in diretta → Home, Preferiti, Guida TV, Playlist; Film e Serie → Home, Preferiti, Continua, Playlist. Impostazioni e Playlist → solo Home.
- **TV in diretta**: categorie | canali | anteprima video e guida «in onda / a seguire». La categoria «♥ Preferiti» è sempre in cima. La posizione viene ricordata. I canali con archivio mostrano «REPLAY». Premendo OK il player prende lo stesso stream dell'anteprima: il canale **non si ricollega**.
- **Film e Serie**: **campo di ricerca in alto a sinistra, sopra le categorie** (Su dalla prima categoria lo raggiunge), griglia 6×2 paginata, **ricerca in tutta la sezione** (tutte le categorie di Film o di Serie; i canali in diretta non sono inclusi). I risultati compaiono dalla terza lettera mentre si scrive; si cercano tutte le parole scritte senza distinguere maiuscole e accenti, e i titoli che iniziano con il testo vengono prima; OK porta al primo risultato. Con Xtream l'elenco completo della sezione viene scaricato una sola volta per playlist alla prima ricerca. Scheda film con trama.
- **Pagina della serie**: locandina, titolo, anno, genere, voto e trama in alto (con l'immagine di sfondo della serie, se il provider la dà); **stagioni come schede** (Sinistra/Destra cambiano stagione); **episodi come schede orizzontali** con immagine, numero, durata, trama e avanzamento. Si parte dall'ultimo episodio visto. I poster TMDB vengono chiesti nella versione da 342 px.
- **Riproduzione**:
  - per film ed episodi: «Riprendi da…» o «Dall'inizio», ed episodio successivo automatico con conto alla rovescia;
  - oltre il 92% della durata un film o un episodio è considerato visto ed esce da «Continua a guardare»;
  - per i canali: zapping con Su/Giù/CH± (il nome del canale cambia subito, lo stream parte dopo 0,4 s, così più pressioni rapide aprono una sola connessione), numero canale, guida nell'OSD;
  - **formati dei canali**: con Xtream si provano i formati scelti in Impostazioni (HLS e/o MPEG-TS), nell'ordine, solo tra quelli permessi dall'account (`allowed_output_formats`); l'HLS viene provato comunque come ultima scelta. Per le voci M3U in formato Xtream (`host/utente/password/ID`) l'indirizzo HLS viene ricavato come seconda scelta. Il formato che ha funzionato viene provato per primo ai canali successivi;
  - **interfaccia del player**: in alto titolo grande (con numero del canale o stagione/episodio), stato e ora; in basso barra di avanzamento con cursore e tempo, pulsanti rotondi con icona (il nome compare sotto il pulsante selezionato). Per i canali, al posto della barra, la guida «in onda / a seguire»;
  - **film in 4K e flussi lenti**: se i dati continuano ad arrivare, l'app aspetta che il buffer si riempia (fino a 2 minuti) invece di ricominciare da capo dopo 20 secondi; lo stesso vale per una pausa di caricamento durante la visione. Se il dispositivo non riesce a decodificare il video, compare un messaggio con il codec e la risoluzione (es. «H.265/HEVC 3840×2160»);
  - **qualità**: negli stream HLS con più qualità l'app parte da quella più alta adatta a una connessione di 15 Mbit/s e scende solo se la linea non ce la fa. La riga **Codec** del pannello Info mostra la risoluzione realmente decodificata: se è 1920×1080 ma l'immagine sembra sgranata, è il bitrate dello stream del provider;
  - **Dolby Vision**: se il TV non ha un decoder Dolby Vision, i profili 4, 7 e 8 vengono riprodotti dal decoder H.265 (immagine HDR10 o SDR dello strato base). Il profilo 5 non ha uno strato base compatibile: senza Dolby Vision compare un messaggio invece di un'immagine dai colori sbagliati;
  - **video non decodificabile**: il messaggio riporta codec e risoluzione e, quando è noto, il motivo (per esempio «Il decoder di questo dispositivo arriva fino a 1920×1080»). I decoder del dispositivo vengono scritti nel log (`adb logcat -s VIPTV`). Un canale live che non si decodifica si ferma con lo stesso messaggio invece di riconnettersi all'infinito;
  - pannello **Info**: formato, risoluzione, buffer e riga **Codec** letta da ExoPlayer (es. «H.265/HEVC 1920×1080 · Dolby AC-3»). Un audio che il dispositivo non sa decodificare compare con «✕»;
  - **tracce audio e sottotitoli** del flusso, scelti dal player; sottotitoli esterni da indirizzo, WebVTT o SRT (convertiti in WebVTT e aggiunti allo stream);
  - **riconnessione automatica** attiva di default: se un canale cade, l'app continua a riprovare (disattivabile in Impostazioni › Riproduzione);
  - **Formato** (pulsante nell'OSD e Impostazioni › Riproduzione): Adatta, Riempi (taglia i bordi), Estendi. Intorno ai video non 16:9 le bande sono nere;
  - **Timer di spegnimento** (pulsante nell'OSD): 15–120 minuti; alla scadenza un avviso di 60 s permette di annullarlo, altrimenti VIPTV si chiude. Continua anche a player chiuso;
  - schermo sempre acceso durante la riproduzione; con il tasto Home del telecomando lo stream si ferma e riparte al ritorno.
- **Replay (Xtream)**: dal tasto GIALLO in TV in diretta (o OK tenuto premuto › Giallo) o dalla scheda di un programma nella Guida. Prima viene provato l'archivio in HLS (`/timeshift/…/ID.m3u8`), che parte in fretta e si può mandare avanti e indietro, poi in MPEG-TS (`.ts`) e infine `timeshift.php`. Vale per i canali con archivio (`tv_archive`) e per i programmi conclusi entro i giorni d'archivio del canale. L'orario d'inizio viene passato nell'ora del server. Il Replay si può mandare avanti e indietro e non entra nella cronologia.
- **Continua a guardare**: a sinistra l'anteprima della voce selezionata (locandina, titolo, stagione ed episodio, avanzamento); a destra prima i **FILM**, poi sotto l'intestazione **SERIE** (intestazioni grandi, in maiuscolo) una riga per serie con l'ultimo episodio visto. Il tasto **BLU** chiede conferma in un popup; per una serie rimuove tutti i suoi episodi. I canali della TV in diretta **non** compaiono, salvo attivare Impostazioni › «TV in diretta in Continua a guardare»: in quel caso vengono mostrati gli ultimi 20 canali visti.
- **Preferiti**: si riproducono direttamente, perché logo, numero ed estensione vengono salvati insieme al preferito. Riordinabili con la modalità spostamento.
- **Guida TV**: 8 canali × 3 ore, con dati in cache. OK su un programma apre la **scheda** (orario, descrizione) con «Guarda in diretta» o «Guarda in replay». Tornando nella Guida dopo più di 10 minuti si riparte dall'ora attuale.
- **Profili familiari** con preferiti e cronologia separati; profilo bambino con PIN.
- **Emoji nei nomi**: le emoji scritte con la tastiera del TV o dall'app Google TV sul telefono vengono salvate e mostrate nei nomi delle playlist.
- **Password Xtream**: il pulsante con l'occhio, dentro la riga del campo, la mostra o la nasconde.
- **Prossimo episodio**: 90 secondi prima della fine di un episodio (60, 90, 120 o 150 secondi: Impostazioni › Riproduzione › Popup «Prossimo episodio») (se dura più di 3 minuti e il successivo esiste) compare in basso a destra un riquadro grigio chiaro con testo bianco. OK avvia subito il successivo, INDIETRO chiude il riquadro. Con i comandi del player aperti il riquadro sta sopra la barra di avanzamento: Su dalla barra lo seleziona (diventa del colore d'accento) e OK lo avvia. Non compare mai sui film, nemmeno su quelli delle saghe che alcuni provider mettono tra le Serie: un video di 75 minuti o più conta come film.
- **Versione**: «VIPTV AndroidTV · Versione 1.0» nella schermata di benvenuto e in fondo alle Impostazioni; la stessa versione (1.0, `versionCode` 1) è in `app/build.gradle.kts` e `js/boot.js` (`tests/compat-check.js` controlla che coincidano).
- **VISTO**: un episodio o un film guardato fino ai titoli di coda (oltre il 92%) è segnato «VISTO» in verde accanto alla durata, nella pagina della serie e nella scheda del film. «Cancella cronologia» azzera anche questi segni; il backup li conserva.
- **Stagioni**: le schede scorrono in orizzontale e la stagione selezionata resta sempre visibile, anche con più di 8 stagioni.
- **Controllo genitori**: PIN a 4–8 cifre, con blocco di 5 minuti dopo 5 errori; categorie protette scelte da un elenco, oppure «Proteggi tutti i contenuti».
- **Stream Health**: statistiche locali delle ultime riproduzioni.
- **Nove temi di sfondo** (Impostazioni › Tema): Grafite (predefinito), Ardesia, Salvia, Moka, Prugna; Nero (per TV OLED e stanze buie); Perla, Chiaro, Sabbia.
- **Colore d'accento** indipendente dal tema: **Verde acqua (predefinito)**, viola, verde, corallo, rosso, rosa, arancio o neutro. Tema e accento vengono applicati già dalla schermata d'avvio.
- **Logo** a lame tribali in Home, nella barra in alto, nel benvenuto e all'avvio: vettoriale, lettere nel colore d'accento e lame nel colore del testo del tema.
- **Icona e banner del launcher**: fondo color panna, V del logo in verde acqua (`#1fb5a3`) e stella a quattro punte grafite (`#3b3d41`) sopra, sulla stessa verticale della punta bassa della V.
- **Firma** «Pane&Vì» in basso a destra su ogni schermata, in corsivo (Crimson Text, incluso nell'app).
- **Memoria** (Impostazioni › Memoria): categorie Xtream tenute in memoria (1–12, predefinito 4), memoria per i cataloghi (4–24 MiB, predefinito 12), limite della playlist M3U (64–256 MiB, predefinito 128). Le voci M3U sono compatte: con una playlist di prova di 315.000 voci (83 MiB) la memoria occupata scende da 154 a 89 MiB.
- **Otto lingue** (Impostazioni › Lingua del menu): inglese, italiano, spagnolo, tedesco, francese, olandese, arabo e albanese; al primo avvio si usa quella del dispositivo. I nomi forniti dal provider non vengono mai tradotti.

## EPG

- **Xtream**: guida per canale dall'API del provider (`get_short_epg`, `get_simple_data_table`). Se imposti un URL XMLTV personale, viene usato quello.
- **M3U**: XMLTV dall'intestazione della playlist (`x-tvg-url`) o dall'URL impostato. Il file viene letto **mentre si scarica** e vengono tenuti solo i canali della playlist (per `tvg-id` o per nome), la finestra da −3 a +36 ore e descrizioni fino a 300 caratteri. Senza playlist di riferimento (XMLTV personale con Xtream) il limite è di 60.000 programmi.
- Se il download della guida non riesce, non viene ritentato per 15 minuti. Una guida più vecchia di 6 ore resta in uso mentre si scarica la nuova.
- Un server che comprime le risposte (gzip) va bene. I file `.gz` scaricati come tali non sono supportati e l'app lo segnala.

## Sicurezza e privacy

- Nessuna pubblicità, telemetria o servizio cloud obbligatorio. Il meteo, se lo attivi, contatta Open-Meteo.
- **CSP**: solo script locali, nessun gestore inline, niente oggetti o frame. La WebView non apre pagine esterne.
- **Traffico HTTP**: permesso (`network_security_config.xml`) perché le sorgenti sono dell'utente.
- **Regola HTTPS**: gli URL con credenziali (API e stream costruiti dal server Xtream) seguono il protocollo del server. Loghi, poster, EPG e voci M3U possono essere HTTP, a meno che tu non attivi «Solo HTTPS» nelle impostazioni. L'app non usa una risposta arrivata da un redirect non consentito (per esempio HTTPS → HTTP), ma la richiesta reindirizzata a quel punto è già partita.
- **Credenziali «salvate su questo TV»**: nella memoria privata dell'app, escluse dai backup Android. Proteggono dall'uso casuale, non da chi ha accesso al dispositivo con il debug attivo.
- **Cache della playlist M3U** (IndexedDB, valida 12 ore): solo per le playlist con credenziali «salvate su questo TV». La cache si svuota quando dimentichi le credenziali, elimini una playlist o fai un ripristino completo.
- **Archivio cifrato**: PBKDF2-SHA256 (310.000 iterazioni) e AES-256-GCM. La passphrase non viene mai salvata.
- **PIN**: PBKDF2-SHA256 con WebCrypto (100.000 iterazioni). Un PIN di 4–8 cifre è una protezione contro l'uso quotidiano, non contro l'accesso fisico, e non viene incluso nei backup.

## Sincronizzazione tra dispositivi (Supabase)

«Continua a guardare» (film ed episodi con il punto in cui eri arrivato) e i segni **VISTO** restano uguali su tutti i dispositivi dove accedi con lo **stesso account**: VIPTV WebOS, VIPTV AndroidTV e altri TV. Preferiti, canali e impostazioni restano su ogni dispositivo.

**Su Supabase (una volta sola, dal computer)**
1. Crea un progetto gratuito su [supabase.com](https://supabase.com).
2. In **SQL Editor › New query** incolla `supabase/viptv_sync.sql` e premi **Run** (si può rieseguire senza perdere dati).
3. Facoltativo: in **Authentication › Sign In / Providers** disattiva **Confirm email**, così l'account si usa subito senza aprire l'email di conferma.

**Sul dispositivo: Impostazioni › Sincronizzazione**
1. **Collega Supabase**: un solo modulo con l'**indirizzo del progetto** e la **chiave pubblica**, presi da Supabase › **Project Settings › API Keys**. Per l'indirizzo basta il nome del progetto (`abcd` diventa `https://abcd.supabase.co`); la chiave è la *publishable* (`sb_publishable_…`; va bene anche la vecchia *anon*, mai la *secret*). L'app li verifica prima di salvarli e segnala chiave errata o script SQL mancante.
2. Subito dopo si apre **Accedi**: email e password. Se l'account non esiste ancora, l'app propone **Crea account** con gli stessi dati. Sugli altri dispositivi si ripetono i due passi con lo stesso progetto e lo stesso account.
3. Dopo l'accesso restano due righe: **Account** (OK per uscire da questo dispositivo) e **Sincronizza ora**, con l'ora dell'ultima sincronizzazione o l'errore. Per cambiare progetto: esci, poi **Progetto Supabase** (svuotando i due campi lo si rimuove).

Chi compila l'APK può anche scrivere indirizzo e chiave una volta in `app/src/main/assets/js/config.js` (e in `apps/webos/app/js/config.js` di VIPTV WebOS): il primo passo sul dispositivo allora si salta.

**Come funziona**
- **Abbinamento**: si allineano la stessa playlist (Xtream: stesso server e utente; M3U: stesso indirizzo) e lo stesso profilo familiare. Sul server c'è solo un hash della playlist: indirizzo e credenziali non vengono inviati. La password dell'account non viene salvata: il dispositivo riceve un token suo, che «Esci» revoca.
- **Senza Internet** l'app funziona normalmente con la cronologia salvata sul dispositivo; le modifiche partono quando la rete torna.
- **Quando**: la posizione si salva ogni 30 secondi di visione e subito a pausa, cambio episodio, uscita dal player e passaggio in background (tasto Home: `onStop` della Activity, che la pagina riceve come `visibilitychange`). L'invio parte pochi secondi dopo questi eventi, al massimo una volta al minuto durante la visione e subito quando l'app va in background; poi all'avvio, ogni 5 minuti e con Sincronizza ora.
- **Conflitti**: ogni modifica porta l'ora del server e il server tiene, parte per parte (posizione, VISTO, rimozione), la più recente. Una posizione vecchia inviata in ritardo da un dispositivo rimasto offline non sovrascrive quella giusta.

**Da sapere**
- I dati si vedono solo dal pannello del tuo progetto; le tabelle sono chiuse e l'app usa solo le funzioni dello script.
- Chi conosce la chiave pubblica può creare account nel tuo progetto: dopo aver creato il tuo puoi disattivare **Allow new users to sign up** in Authentication.
- Supabase mette in pausa i progetti gratuiti inutilizzati a lungo: si riattivano dal pannello.

## Backup

Impostazioni › Backup › **Copia sul TV**: fino a 3 copie, eventualmente cifrate (passphrase di almeno 10 caratteri).

- incluso: profili playlist, archivi cifrati, preferiti, cronologia, ordine personalizzato, impostazioni;
- escluso: le credenziali «salvate su questo TV», il PIN e il blocco PIN.

Il ripristino mantiene il PIN locale. Senza PIN locale, eventuali profili bambino tornano amministratori.

## Limiti noti

- **Audio Dolby (AC-3, E-AC-3)**: dipende dal dispositivo. Senza decoder né passthrough HDMI il video parte senza audio e nel pannello Info il codec audio compare con «✕». La soluzione è aggiungere l'estensione FFmpeg di Media3.
- **Anteprima**: il riquadro video nativo ha gli angoli dritti (quello della pagina ha gli angoli arrotondati).
- **Intestazioni M3U** (`#EXTVLCOPT` user-agent/referrer, `#KODIPROP`): ignorate.
- **Richieste non GET**: non passano dal proxy dell'app (l'interfaccia non ne usa).
- **Replay**: solo Xtream (`/timeshift/…`, con `timeshift.php` come alternativa). Il catch-up delle playlist M3U non è supportato.
- **Arabo**: i testi sono scritti da destra a sinistra, ma la disposizione dell'interfaccia resta da sinistra a destra.
- **Traduzioni**: spagnolo, tedesco, francese, olandese, arabo e albanese non sono state riviste da madrelingua.
- **Telefoni e tablet**: l'app si installa, ma è pensata per il telecomando. Il tocco non è gestito.

## Test

```sh
node tests/core.test.js              # 49 test unitari (rete, parser, store, backup, player, servizi, Replay, ordine, traduzioni, sincronizzazione)
node tests/compat-check.js           # compatibilità con WebView da Chromium 53, versione uguale tra boot.js e Gradle (con acorn: npm i --no-save acorn)
python tests/e2e_test.py             # 29 controlli dell'interfaccia in Chromium con telecomando simulato (playwright, ffmpeg)
python tests/android_bridge_test.py  # 32 controlli con l'app Android simulata (bridge, ExoPlayer, tasti, proxy di rete, player, serie, moduli)
python tests/supabase_test.py        # 9 controlli dello script SQL su un PostgreSQL vero (variabili PGHOST, PGPORT, PGUSER)
```

`tests/requirements.txt` elenca le dipendenze Python. Gli esiti sono in `TEST_REPORT.md`.

## Struttura

```
VIPTV AndroidTV/
  settings.gradle.kts  build.gradle.kts  gradle.properties  gradlew  gradlew.bat  gradle/
  app/
    build.gradle.kts             versione (versionName 1.0), dipendenze Media3
    src/main/AndroidManifest.xml
    src/main/java/com/viptv/app/
      MainActivity.kt            WebView, tasti, tastiera, ciclo di vita
      VideoController.kt         ExoPlayer, anteprima e schermo intero
      NetProxy.kt  HttpFetch.kt  richieste di dati senza limiti CORS
      Bridge.kt  RemoteKeys.kt   ponte con la pagina, mappa dei tasti
    src/main/res/                banner, icone (panna, V verde acqua, stella grafite), layout, tema
    src/main/assets/             interfaccia
      index.html
      css/app.css                stile unico; colori come variabili dei nove temi; font della firma incorporato
      img/home-mosaic.jpg        sfondo delle tessere Film e Serie TV
      fonts/                     licenza OFL del font della firma (Crimson Text)
      js/boot.js                 diagnostica di avvio, splash, scala della finestra, versione, elenco temi
      js/platform.js             ponte con l'app: tasti, tastiera, uscita, NativeVideo
      js/logo.js                 logo vettoriale, colorato dal tema
      js/core.js                 utilità, tasti, SHA-256/HMAC/PBKDF2 in JS, ordine compatto
      js/i18n.js, js/lang/*.js   testi nelle otto lingue
      js/net.js                  richieste in coda, download in streaming
      js/cache.js                cache IndexedDB (playlist M3U)
      js/api.js                  client Xtream e M3U, parser M3U incrementale, Replay
      js/guide.js                parser XMLTV incrementale, servizio EPG
      js/store.js                persistenza, credenziali, backup
      js/config.js               indirizzo e chiave del progetto Supabase già pronti (facoltativo)
      js/sync.js                 sincronizzazione tra dispositivi (Supabase, account con email e password)
      js/player.js               motore di riproduzione (tentativi, riconnessione, statistiche)
      js/nav.js, js/ui.js        focus, router, dialoghi, gestore tasti unico
      js/app.js                  servizi: connessione, cache, controllo genitori, riproduzione
      js/player-ui.js            player a schermo intero con OSD, formato, timer di spegnimento
      js/views/*.js              Benvenuto, Home, TV in diretta, Film/Serie, Serie, Preferiti, Continua, Guida, Health, Playlist, Impostazioni
  tests/                         test unitari, compatibilità, interfaccia, app simulata, script SQL (tests/supabase/)
  supabase/viptv_sync.sql        script SQL per la sincronizzazione tra dispositivi
```

## Componenti di terze parti

- **AndroidX Media3 / ExoPlayer** 1.6.1, licenza Apache 2.0 (dipendenza Gradle, non inclusa nei sorgenti).
- **Crimson Text** (font della firma), SIL Open Font License (`app/src/main/assets/fonts/OFL-CrimsonText.txt`).
