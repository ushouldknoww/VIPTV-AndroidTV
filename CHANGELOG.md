# Changelog

## 1.0

First release of **VIPTV AndroidTV**.

- **Simpler first setup**: a new playlist is saved on the device without asking how to keep the credentials (the choice stays in Edit). With a pointer (mouse or air mouse), a button pressed while typing in a field (e.g. **Next**) works on the first press: before, the on-screen keyboard closed, the page moved and the click was lost, leaving the form open.
- **Android TV app** (Android 5.0 and later, Android TV and Google TV): full-screen interface in a WebView, video with **ExoPlayer (Media3)**: HLS, live MPEG-TS, MP4, MKV, H.265 and Dolby audio depending on the device, audio tracks and subtitles, external subtitles.
- Live TV preview drawn over the page and full-screen player under the transparent page; from the preview to full screen without reconnecting; black bars around videos that are not 16:9.
- **Requests to providers through the app** (`NetProxy`): playlists also load from panels that send no CORS headers. Redirects followed by the app with the final address passed to the page (the HTTPS rule still applies), network errors and timeouts reported as such, gzip responses decompressed.
- **Remote control**: BACK, colour keys, media keys and CH± translated for the interface; ⏭/⏮ act as CH± on remotes without them; **holding OK** opens the colour keys menu, reminded in the hint bar; OK on a field opens the keyboard.
- **Sync with Supabase** (Settings › Synchronisation): Continue watching and WATCHED marks are the same on every device with the same account (VIPTV AndroidTV, VIPTV WebOS), per playlist and family profile.
  - **Set up from the TV**: **Connect Supabase** (project address, even just its name, and publishable key in a single form, checked before saving), then **Sign in** with email and password, with **Create account** offered if the account does not exist. After signing in: Account (sign out) and Sync now. Optional `js/config.js` to have the project ready. Script `supabase/viptv_sync.sql`.
  - **Saves** every 30 s of watching and at once on pause, episode change, leaving the player and going to the background; sent within a few seconds, immediately in the background.
  - **Conflicts**: server time and part-by-part merge on the server; an old position that arrives late does not overwrite the right one.
  - **Offline** the app uses the local history and sends the changes when the connection is back.
- **Home**: mosaic of blurred images behind the Movies and Series tiles, with a readable title and an accent tint on the selected tile.
- **Icon and banner**: cream background, teal V (`#1fb5a3`) and graphite star (`#3b3d41`) on the vertical of the V's tip.
- **Player** with a new interface: large title, progress bar with a movable cursor (Left/Right, faster when held, jump on release, BACK cancels), round buttons with icons, channel guide in a box; 0–9 jump to 0–90% of a movie.
- **Series**: header with poster, plot, genre and rating; seasons as tabs that scroll horizontally (even beyond 8 seasons); episodes as horizontal cards with image, duration, plot and progress. Episode thumbnails looked up in several provider fields (`movie_image`, `cover_big`, `thumbnail`, TMDB `still_path`…), addresses with spaces fixed, and otherwise the series backdrop or poster.
- **Up next**: 90 seconds before the end of an episode a light grey box with the title of the next one appears at the bottom right; OK starts it, BACK closes it. With the controls open it moves above the progress bar and becomes one of the buttons: Up from the bar selects it (accent colour) and OK starts it. The time is chosen in Settings › Playback: 60, 90 (default), 120 or 150 seconds. Never on movies, not even on saga films that some providers list under Series (videos of 75 minutes or more).
- **Movies and Series**: search at the top left above the categories.
- **Forms**: OK on a field opens the keyboard even with remotes that present themselves as a full keyboard (before, it moved to the field below); “Done” closes the keyboard and leaves the field selected; cursor at the end of the text.
- **Xtream password**: eye button inside the field row to show or hide it.
- **Emoji** in playlist names: those typed with the keyboard or with the Google TV app on the phone are saved and shown.
- **Continue watching**: preview on the left (poster, title, progress); movies first, then the “SERIES” header (large upper-case headers) with one row per series (last episode watched); the BLUE key asks for confirmation before removing.
- **4K and slow streams**: start-up waits while data is arriving (up to 2 minutes) instead of restarting after 20 s; time-based buffer for high bitrates; message with codec and resolution when the device cannot decode the video, with the reason when known (maximum resolution of the device's decoder, no decoder for the format, Dolby Vision profile 5).
- **Dolby Vision without a Dolby Vision decoder**: profiles 4, 7 and 8 play with the normal H.265 decoder (HDR10/SDR base layer). Before, profile 7 (UHD Blu-ray remuxes) gave “cannot decode the video (video/dolby-vision…)”.
- **WATCHED** in green next to the duration of episodes (series page) and movies (movie details) watched to the end.
- **Signature** “Pane&Vì” at the bottom right.
- **Colour keys**: GREEN adds to or removes from favorites everywhere (Live TV, Movies, Series, Favorites, player); in Live TV RED moves, GREEN favorite, YELLOW Replay. Same order in the menu opened by holding OK.
- **Version 1.0** shown on the welcome screen and in Settings.
- **HLS stream quality**: with several qualities available, playback starts from the HD/4K one (initial connection estimate 15 Mbit/s instead of 1–3) instead of the lowest.
- **Live channels that cannot be decoded**: they stop with the decoder message instead of reconnecting forever.
- **Replay**: HLS archive (`.m3u8`) first, then MPEG-TS and `timeshift.php`.
- **Repository**: README, changelog and test report in English; the full remote-control keys, security and privacy and known limitations are in the README; CI on current versions of the GitHub actions, now also running the sync SQL tests on PostgreSQL; Python tests print correctly on Windows consoles.
- Interface features: Xtream and M3U playlists, Live TV with preview and guide, Movies and Series with search, Replay, TV guide, favorites and move mode, Continue watching, profiles and parental control, nine themes, eight accent colours, eight languages, backups on the device, sleep timer, Stream Health.
