<p align="center">
  <img src="app/src/main/res/mipmap-xxxhdpi/ic_launcher.png" width="110" alt="Icona di VIPTV">
</p>

<h1 align="center">VIPTV AndroidTV</h1>

<p align="center">
  Player IPTV per <b>Android TV e Google TV</b> (Android 5.0+), pensato per il telecomando.<br>
  Playlist <b>Xtream Codes</b> e <b>M3U/M3U8</b>, guida TV, Replay, film e serie con «Continua a guardare».
</p>

<p align="center">
  <img alt="Versione 1.0" src="https://img.shields.io/badge/versione-1.0-1fb5a3">
  <img alt="Android 5.0+" src="https://img.shields.io/badge/Android-5.0%2B%20(API%2021)-3b3d41">
  <img alt="Kotlin" src="https://img.shields.io/badge/Kotlin-2.1-7f52ff">
  <img alt="Media3 ExoPlayer" src="https://img.shields.io/badge/ExoPlayer-Media3%201.6.1-f4efe3">
  <img alt="Lingue" src="https://img.shields.io/badge/lingue-8-6a4c93">
  <a href="LICENSE"><img alt="Licenza MIT" src="https://img.shields.io/badge/licenza-MIT-2ea44f"></a>
</p>

<p align="center">
  <img src="docs/screenshots/home.jpg" alt="Schermata Home" width="100%">
</p>

> [!IMPORTANT]
> VIPTV **non fornisce canali, liste né abbonamenti**. È solo un lettore: usalo con sorgenti e contenuti che hai il diritto di vedere.

## Screenshot

| TV in diretta | Guida TV |
|---|---|
| ![TV in diretta: categorie, canali, anteprima e programmi](docs/screenshots/live.jpg) | ![Guida TV](docs/screenshots/guide.jpg) |
| **Film** | **Scheda del film** |
| ![Griglia dei film](docs/screenshots/movies.jpg) | ![Scheda di un film](docs/screenshots/movie-detail.jpg) |
| **Serie** | **Pagina della serie** |
| ![Griglia delle serie](docs/screenshots/series.jpg) | ![Pagina della serie con stagioni ed episodi](docs/screenshots/series-detail.jpg) |
| **Player: canale in diretta** | **Player: film** |
| ![Player di un canale con guida in onda / a seguire](docs/screenshots/player-live.jpg) | ![Player di un film](docs/screenshots/player-vod.jpg) |
| **Primo avvio** | **Impostazioni** |
| ![Schermata di benvenuto](docs/screenshots/welcome.jpg) | ![Impostazioni](docs/screenshots/settings.jpg) |

**Temi e colori d'accento** (nove temi, otto accenti, scelti in modo indipendente):

![Quattro combinazioni di tema e accento](docs/screenshots/themes.jpg)

<sub>Canali, programmi, titoli e immagini degli screenshot sono inventati e generati per la documentazione.</sub>

## Funzioni principali

- **Home a tessere**: TV in diretta, Film, Serie TV, Continua a guardare, Guida TV; data, ora, meteo facoltativo e scadenza dell'abbonamento.
- **TV in diretta** su tre colonne: categorie, canali, anteprima video con guida «in onda / a seguire». Aprendo il canale dall'anteprima lo stream passa a schermo intero **senza ricollegarsi**.
- **Guida TV** (EPG) da Xtream o XMLTV, letta in streaming anche per file molto grandi; scheda del programma con «Guarda in replay».
- **Replay** (catch-up Xtream) per i canali con archivio.
- **Film e serie** con ricerca in tutta la sezione, pagina della serie con stagioni ed episodi, «Riprendi da…», episodio successivo automatico, segni **VISTO**.
- **Player nativo ExoPlayer**: HLS, MPEG-TS, MP4, MKV; H.264, HEVC, AV1/VP9 e Dolby secondo il dispositivo; fallback Dolby Vision → HDR10/SDR; tracce audio, sottotitoli, formato immagine, timer di spegnimento, riconnessione automatica.
- **Preferiti** e **ordine personalizzato** con i tasti colorati, o con **OK tenuto premuto** sui telecomandi che non li hanno.
- **Profili familiari**, **controllo genitori** con PIN, **credenziali cifrate** (AES-256-GCM) facoltative, backup sul dispositivo.
- **Sincronizzazione** facoltativa di «Continua a guardare» e VISTO tra più dispositivi (anche con VIPTV WebOS) tramite un proprio progetto **Supabase**.
- **8 lingue**: italiano, inglese, spagnolo, tedesco, francese, olandese, arabo, albanese.
- Nessuna pubblicità, nessuna telemetria, nessun servizio cloud obbligatorio.

## Come è fatta

L'interfaccia è un'app web (HTML, CSS, JavaScript ES5) caricata da `assets/` in una WebView a schermo intero; video e rete passano dal codice nativo.

| Componente | Ruolo |
|---|---|
| [`MainActivity.kt`](app/src/main/java/com/viptv/app/MainActivity.kt) | WebView, tasti del telecomando, tastiera, OK tenuto premuto |
| [`VideoController.kt`](app/src/main/java/com/viptv/app/VideoController.kt) | Un unico ExoPlayer per anteprima e schermo intero, tracce e codec |
| [`NetProxy.kt`](app/src/main/java/com/viptv/app/NetProxy.kt) · [`HttpFetch.kt`](app/src/main/java/com/viptv/app/HttpFetch.kt) | Richieste di dati fatte dall'app, così i pannelli senza CORS funzionano |
| [`Bridge.kt`](app/src/main/java/com/viptv/app/Bridge.kt) | `window.VIPTVAndroid`: comandi del player dalla pagina |
| [`platform.js`](app/src/main/assets/js/platform.js) | Lato pagina: tasti e `NativeVideo`, stessa interfaccia di `<video>` ma riprodotto da ExoPlayer |

## Compilare l'APK

Requisiti: **Android Studio** recente con Android SDK 35 (JDK 17). Gradle 8.14, AGP 8.10, Kotlin 2.1 e Media3 si scaricano alla prima sincronizzazione.

```sh
./gradlew assembleDebug          # Windows: gradlew.bat assembleDebug
# APK: app/build/outputs/apk/debug/app-debug.apk
```

Oppure da Android Studio: **Open** › cartella del progetto › **Build › Build APK(s)**.
Per una versione firmata usa **Build › Generate Signed App Bundle / APK** con una tua chiave, da tenere **fuori** dal repository.

L'APK di debug viene compilato anche da GitHub Actions a ogni push (scheda **Actions** › ultima esecuzione › *Artifacts*).

## Installazione sul TV

1. Sul TV attiva le **Opzioni sviluppatore** (Impostazioni › Info › 7 volte su *Build*) e il **Debug USB / di rete**.
2. Dal computer, sulla stessa rete:

```sh
adb connect IP_DEL_TV:5555
adb install -r app/build/outputs/apk/debug/app-debug.apk
```

Su Google TV con «Debug wireless» serve prima `adb pair IP:PORTA`. VIPTV compare nella riga delle app con il suo banner.

## Telecomando

| Tasto | Funzione |
|---|---|
| Frecce, OK, INDIETRO | Navigazione |
| **OK tenuto premuto** | Menu dei tasti colorati (per i telecomandi che non li hanno) |
| 🔴 ROSSO | Sposta categoria, canale o titolo (frecce per muovere, OK per confermare) |
| 🟢 VERDE | Aggiungi / togli dai preferiti |
| 🟡 GIALLO | Replay del canale selezionato |
| 🔵 BLU | Rimuovi da «Continua a guardare» |
| CH± · Pagina su/giù · ⏭/⏮ | Pagina successiva/precedente; nel player, canale successivo/precedente |
| 0–9 | Numero del canale; nel player di un film, salto allo 0–90% |

L'elenco completo è nella [guida dettagliata](docs/GUIDA.md#telecomando).

## Sincronizzazione tra dispositivi (facoltativa)

1. Crea un progetto gratuito su [Supabase](https://supabase.com) ed esegui [`supabase/viptv_sync.sql`](supabase/viptv_sync.sql) nello SQL Editor.
2. Sul TV: **Impostazioni › Sincronizzazione › Collega Supabase**, con indirizzo del progetto e chiave *publishable* (mai la *secret*).
3. Accedi con email e password; ripeti sugli altri dispositivi con lo stesso account.

Sul server finisce solo un hash della playlist: indirizzo e credenziali del provider restano sul dispositivo. Dettagli nella [guida](docs/GUIDA.md#sincronizzazione-tra-dispositivi-supabase).

## Limiti noti

- **Audio Dolby (AC-3/E-AC-3)**: dipende dal dispositivo; senza decoder né passthrough HDMI il video parte senza audio.
- **Replay** solo per Xtream; il catch-up delle playlist M3U non è supportato.
- Pensata per il telecomando: su telefoni e tablet si installa, ma il tocco non è gestito.

Elenco completo nella [guida](docs/GUIDA.md#limiti-noti).

## Test

```sh
npm i --no-save acorn
node tests/core.test.js               # 49 test unitari
node tests/compat-check.js            # compatibilità WebView da Chromium 53, versione coerente con Gradle
pip install -r tests/requirements.txt && playwright install chromium
python tests/e2e_test.py              # 29 controlli dell'interfaccia con telecomando simulato (richiede ffmpeg)
python tests/android_bridge_test.py   # 32 controlli con l'app Android simulata (bridge, ExoPlayer, tasti, proxy)
python tests/supabase_test.py         # 9 controlli dello script SQL su PostgreSQL
```

Gli esiti sono in [`TEST_REPORT.md`](TEST_REPORT.md); le novità in [`CHANGELOG.md`](CHANGELOG.md).

## Documentazione

La [**guida completa**](docs/GUIDA.md) descrive ogni funzione: primo avvio, telecomando, player, EPG, sicurezza e privacy, sincronizzazione, backup e struttura dei file.

## Componenti di terze parti

- [AndroidX Media3 / ExoPlayer](https://github.com/androidx/media) 1.6.1, licenza Apache 2.0 (dipendenza Gradle).
- Font **Crimson Text**, SIL Open Font License ([`OFL-CrimsonText.txt`](app/src/main/assets/fonts/OFL-CrimsonText.txt)).

## Licenza

Rilasciato con licenza [MIT](LICENSE). I componenti di terze parti, cioè Media3/ExoPlayer (Apache 2.0) e il font Crimson Text (SIL OFL), mantengono le loro licenze.

---

<p align="center"><sub>VIPTV AndroidTV 1.0 · <i>Powered by Pane&amp;Vì</i> · esiste anche <b>VIPTV WebOS</b>, con la stessa interfaccia</sub></p>
