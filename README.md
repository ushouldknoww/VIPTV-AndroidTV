<p align="center">
  <img src="app/src/main/res/mipmap-xxxhdpi/ic_launcher.png" width="110" alt="VIPTV icon">
</p>

<h1 align="center">VIPTV AndroidTV</h1>

<p align="center">
  IPTV player for <b>Android TV and Google TV</b> (Android 5.0+), designed for the remote control.<br>
  <b>Xtream Codes</b> and <b>M3U/M3U8</b> playlists, TV guide, Replay, movies and series with “Continue watching”.
</p>

<p align="center">
  <img alt="Version 1.0" src="https://img.shields.io/badge/version-1.0-1fb5a3">
  <img alt="Android 5.0+" src="https://img.shields.io/badge/Android-5.0%2B%20(API%2021)-3b3d41">
  <img alt="Kotlin" src="https://img.shields.io/badge/Kotlin-2.1-7f52ff">
  <img alt="Media3 ExoPlayer" src="https://img.shields.io/badge/ExoPlayer-Media3%201.6.1-f4efe3">
  <img alt="Languages" src="https://img.shields.io/badge/languages-8-6a4c93">
  <a href="LICENSE"><img alt="MIT license" src="https://img.shields.io/badge/license-MIT-2ea44f"></a>
  <a href="https://github.com/ushouldknoww/VIPTV-AndroidTV/actions/workflows/ci.yml"><img alt="CI" src="https://github.com/ushouldknoww/VIPTV-AndroidTV/actions/workflows/ci.yml/badge.svg"></a>
</p>

<p align="center">
  <img src="docs/screenshots/home.jpg" alt="Home screen" width="100%">
</p>

> [!IMPORTANT]
> VIPTV **does not provide channels, playlists or subscriptions**. It is only a player: use it with sources and content you have the right to watch.

## Screenshots

| Live TV | TV guide |
|---|---|
| ![Live TV: categories, channels, preview and programmes](docs/screenshots/live.jpg) | ![TV guide](docs/screenshots/guide.jpg) |
| **Movies** | **Movie details** |
| ![Movie grid](docs/screenshots/movies.jpg) | ![Movie details](docs/screenshots/movie-detail.jpg) |
| **Series** | **Series page** |
| ![Series grid](docs/screenshots/series.jpg) | ![Series page with seasons and episodes](docs/screenshots/series-detail.jpg) |
| **Player: live channel** | **Player: movie** |
| ![Live channel player with now / next guide](docs/screenshots/player-live.jpg) | ![Movie player](docs/screenshots/player-vod.jpg) |
| **First launch** | **Settings** |
| ![Welcome screen](docs/screenshots/welcome.jpg) | ![Settings](docs/screenshots/settings.jpg) |

**Themes and accent colours** (nine themes, eight accents, chosen independently):

![Four combinations of theme and accent](docs/screenshots/themes.jpg)

<sub>Channels, programmes, titles and images in the screenshots are made up and generated for the documentation.</sub>

## Main features

- **Tiled Home**: Live TV, Movies, Series, Continue watching, TV guide; date, time, optional weather and subscription expiry.
- **Live TV** in three columns: categories, channels, video preview with a “now / next” guide. Opening the channel from the preview takes the stream to full screen **without reconnecting**.
- **TV guide** (EPG) from Xtream or XMLTV, read as a stream even for very large files; programme details with “Watch replay”.
- **Replay** (Xtream catch-up) for channels with an archive.
- **Movies and series** with search across the whole section, series page with seasons and episodes, “Resume from…”, automatic next episode, **WATCHED** marks.
- **Native ExoPlayer**: HLS, MPEG-TS, MP4, MKV; H.264, HEVC, AV1/VP9 and Dolby depending on the device; Dolby Vision → HDR10/SDR fallback; audio tracks, subtitles, picture format, sleep timer, automatic reconnection.
- **Favorites** and **custom order** with the colour keys, or by **holding OK** on remotes that do not have them.
- **Family profiles**, **parental control** with a PIN, optional **encrypted credentials** (AES-256-GCM), backups on the device.
- Optional **sync** of “Continue watching” and WATCHED marks across devices (VIPTV WebOS included) through your own **Supabase** project.
- **8 languages**: Italian, English, Spanish, German, French, Dutch, Arabic, Albanian.
- No ads, no telemetry, no required cloud service.

## How it is built

The interface is a web app (HTML, CSS, ES5 JavaScript) loaded from `assets/` in a full-screen WebView; video and network go through native code.

| Component | Role |
|---|---|
| [`MainActivity.kt`](app/src/main/java/com/viptv/app/MainActivity.kt) | WebView, remote keys, on-screen keyboard, OK held down |
| [`VideoController.kt`](app/src/main/java/com/viptv/app/VideoController.kt) | A single ExoPlayer for preview and full screen, tracks and codecs |
| [`NetProxy.kt`](app/src/main/java/com/viptv/app/NetProxy.kt) · [`HttpFetch.kt`](app/src/main/java/com/viptv/app/HttpFetch.kt) | Data requests made by the app, so panels without CORS headers work |
| [`Bridge.kt`](app/src/main/java/com/viptv/app/Bridge.kt) | `window.VIPTVAndroid`: player commands from the page |
| [`RemoteKeys.kt`](app/src/main/java/com/viptv/app/RemoteKeys.kt) | Android key codes translated to the ones the interface uses |
| [`platform.js`](app/src/main/assets/js/platform.js) | Page side: keys and `NativeVideo`, same interface as `<video>` but played by ExoPlayer |

## Building the APK

Requirements: a recent **Android Studio** with Android SDK 35 (JDK 17). Gradle 8.14, AGP 8.10, Kotlin 2.1 and Media3 are downloaded at the first sync.

```sh
./gradlew assembleDebug          # Windows: gradlew.bat assembleDebug
# APK: app/build/outputs/apk/debug/app-debug.apk
```

Or from Android Studio: **Open** › project folder › **Build › Build APK(s)**.
For a signed build use **Build › Generate Signed App Bundle / APK** with your own key, kept **outside** the repository.

GitHub Actions also builds the debug APK on every push (**Actions** tab › latest run › *Artifacts*). Ready-made APKs are attached to the [releases](https://github.com/ushouldknoww/VIPTV-AndroidTV/releases).

## Installing on the TV

1. On the TV enable **Developer options** (Settings › About › press *Build* 7 times) and **USB / network debugging**.
2. From a computer on the same network:

```sh
adb connect TV_IP:5555
adb install -r VIPTV-AndroidTV-1.0.apk
```

On Google TV with “Wireless debugging”, run `adb pair IP:PORT` first. VIPTV appears in the apps row with its banner.

## Remote control

| Key | Action |
|---|---|
| Arrows, OK | Navigation. Up/Down always leave text fields; Left/Right leave them at the edges of the text. |
| OK on a text field | Opens the on-screen keyboard. **Done** closes it and the field stays selected; the cursor goes to the end of the text. |
| **OK held down** | **Colour keys menu** (Red, Green, Yellow, Blue) for remotes that have none; the chosen key acts on the selected item. The hint bar reminds you where colours are useful. |
| BACK | Previous screen. In the player it first hides the controls, then closes. On Home it asks before exiting. |
| 🔴 RED | **Move mode** for the selected category, channel or title: arrows move it (CH± by a page), OK or RED confirms, BACK cancels. |
| 🟢 GREEN | Add to / remove from favorites, everywhere (player included). |
| 🟡 YELLOW | Replay of the selected channel in Live TV (Xtream, channels with an archive). |
| 🔵 BLUE | Remove an item from “Continue watching”, after a confirmation. |
| CH+ / CH−, Page up/down, ⏭ / ⏮ | Next/previous page in lists; in the player, next/previous channel. ⏭/⏮ stand in for CH± on remotes without them. |
| 0–9 | Channel number (Live TV and player), looked up by the channel's own number; in a movie's player, jump to 0–90%. |
| ▶ ⏸ ⏯ ⏹ ◀◀ ▶▶ | Playback; ±30 s in movies, episodes and Replay. |
| Left/Right in the player | Move the cursor on the progress bar (faster when held: 10 s, then 30 s, 1 min, 2 min); the jump happens on release or with OK, BACK cancels. |
| Info | Information panel in the player (format, resolution, codecs, buffer, reconnections). |
| Mouse or air mouse | Hovering selects. A click outside the text field closes the keyboard. |

## Sync between devices (optional)

1. Create a free project on [Supabase](https://supabase.com) and run [`supabase/viptv_sync.sql`](supabase/viptv_sync.sql) in the SQL Editor.
2. On the TV: **Settings › Synchronisation › Connect Supabase**, with the project address and the *publishable* key (never the *secret* one).
3. Sign in with email and password (**Create account** is offered if the account does not exist yet); repeat on the other devices with the same account.

Only a hash of the playlist reaches the server: the provider's address and credentials stay on the device, and the account password is not stored (each device gets its own token, revoked when you sign out). Without Internet the app keeps working with the local history and sends the changes when the network is back.

Good to know:
- Optionally turn off **Confirm email** (Authentication › Sign In / Providers), so the account works at once.
- Anyone who knows the publishable key can create accounts in your project: once yours exists, turn off **Allow new users to sign up**.
- Supabase pauses free projects that stay unused for a long time; they can be resumed from the dashboard.
- If you build from source, you can put the project address and key in `app/src/main/assets/js/config.js` to skip the first step on the TV.

## Security and privacy

- No ads, no telemetry, no required cloud service. The optional weather contacts Open-Meteo.
- **Content-Security-Policy**: local scripts only, no inline handlers, no objects or frames. The WebView never opens external pages.
- **HTTP traffic** is allowed (`network_security_config.xml`) because the sources belong to the user; a server on plain HTTP must be confirmed explicitly, because credentials and video travel unencrypted.
- **HTTPS rule**: URLs that carry credentials follow the server's protocol; logos, posters, EPG and M3U entries may be HTTP unless **HTTPS only for logos, EPG and M3U entries** is enabled in Settings. The app never uses a response that came from a redirect that is not allowed (e.g. HTTPS → HTTP), but the redirected request has already been sent at that point.
- **Credentials**, three choices per playlist:
  - **Save on this TV**: stored in the app's private storage, excluded from Android backups (`allowBackup="false"`). This protects against casual use, not against someone with debugging access to the device.
  - **Encrypt with passphrase**: PBKDF2-SHA256 (310,000 iterations) and AES-256-GCM; the passphrase is never stored.
  - **This session only**: forgotten when the app closes.
- **M3U cache** (IndexedDB, 12 hours): only for playlists whose credentials are saved on the TV; cleared when the credentials are forgotten, the playlist is deleted or the app is reset.
- **Parental PIN** (4–8 digits): PBKDF2-SHA256 with 100,000 iterations, never included in backups. It protects against everyday use, not against physical access.

## Known limitations

- **Dolby audio (AC-3, E-AC-3)**: depends on the device. Without a decoder or HDMI passthrough the video plays without sound, and the Info panel marks the audio codec with “✕”.
- **Replay** is Xtream only (`/timeshift/…`, with `timeshift.php` as a fallback); catch-up for M3U playlists is not supported.
- **M3U headers** (`#EXTVLCOPT` user-agent/referrer, `#KODIPROP`) are ignored.
- **Preview**: the native video box has square corners (the page's box has rounded ones).
- **Arabic**: texts are right-to-left, but the layout stays left-to-right.
- **Translations**: Spanish, German, French, Dutch, Arabic and Albanian have not been reviewed by native speakers.
- **Phones and tablets**: the app installs, but it is designed for the remote control; touch is not handled.

## Tests

```sh
npm i --no-save acorn
node tests/core.test.js               # 49 unit tests
node tests/compat-check.js            # WebView compatibility from Chromium 53, version in step with Gradle
pip install -r tests/requirements.txt && playwright install chromium
python tests/e2e_test.py              # 29 interface checks with a simulated remote (playback checks need ffmpeg)
python tests/android_bridge_test.py   # 32 checks with a simulated Android app (bridge, ExoPlayer, keys, proxy)
python tests/supabase_test.py         # 9 checks of the SQL script on PostgreSQL
```

Results are in [`TEST_REPORT.md`](TEST_REPORT.md); release notes in [`CHANGELOG.md`](CHANGELOG.md).

## Project structure

```
app/src/main/java/com/viptv/app/   native code (Kotlin): activity, player, network proxy, bridge, keys
app/src/main/assets/               the interface: index.html, css/, js/ (views in js/views/, languages in js/lang/)
app/src/main/res/                  icons, TV banner, layout, network security config
supabase/                          SQL script for sync between devices (viptv_sync.sql)
tests/                             unit, compatibility, end-to-end and Android bridge tests, SQL tests (tests/supabase/)
docs/screenshots/                  screenshots used in this README
```

## Third-party components

- [AndroidX Media3 / ExoPlayer](https://github.com/androidx/media) 1.6.1, Apache 2.0 license (Gradle dependency).
- **Crimson Text** font, SIL Open Font License ([`OFL-CrimsonText.txt`](app/src/main/assets/fonts/OFL-CrimsonText.txt)).

## License

Released under the [MIT](LICENSE) license. Third-party components, i.e. Media3/ExoPlayer (Apache 2.0) and the Crimson Text font (SIL OFL), keep their own licenses.

---

<p align="center"><sub>VIPTV AndroidTV 1.0 · <i>Powered by Pane&amp;Vì</i> · also available: <b><a href="https://github.com/ushouldknoww/VIPTV-WebOS">VIPTV WebOS</a></b>, with the same interface</sub></p>
