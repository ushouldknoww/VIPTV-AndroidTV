# Test report

VIPTV AndroidTV **1.0** · 15 December 2026

| Suite | Command | Result |
|---|---|---|
| Unit tests | `node tests/core.test.js` | **49 / 49 passed** |
| WebView compatibility | `node tests/compat-check.js` | **Passed**: strict ES5 parse (Chromium 53 and later), version in step with Gradle |
| End-to-end interface | `python tests/e2e_test.py` | **29 passed**; the video playback checks are skipped when ffmpeg is not installed |
| Android bridge | `python tests/android_bridge_test.py` | **32 / 32 passed** |
| Sync SQL script | `python tests/supabase_test.py` | **9 / 9 passed** on PostgreSQL 16 (GitHub Actions) |
| Build | `./gradlew assembleDebug assembleRelease` | **Successful**: debug APK and unsigned release APK |
| Android lint | `./gradlew lintDebug` | **No errors**; 12 warnings, all expected (see below) |

The unit, compatibility and SQL tests and the debug build also run on GitHub Actions at every push.

## What is covered

- **Unit tests**: network queue, Xtream and M3U clients, incremental M3U and XMLTV parsers, store and backups, player engine, Replay, custom order, translations, sync with Supabase (server clock, part-by-part merge, second device, offline queue).
- **End-to-end**: the interface in Chromium with a simulated remote and a fake Xtream server: welcome screen and languages, Xtream and M3U playlists, Live TV, Movies, Series, search, favorites, move mode, parental control, TV guide and Replay, settings, sync setup, provider down and expired subscription, full reset.
- **Android bridge**: the page with a simulated `window.VIPTVAndroid`: `NativeVideo` commands and events, preview to full screen without reconnecting, remote keys, OK held down, keyboard, network proxy, next episode, Continue watching, WATCHED marks, no JavaScript errors.
- **SQL**: late positions never overwrite newer ones, future times clamped, watched marks merged, two devices on one account, revoked devices refused, no direct table access, sign-in required, live channels refused, old functions removed.

## Lint warnings

| Warning | Why it stays |
|---|---|
| `networkSecurityConfig` / `usesCleartextTraffic` used only from API 24 / 23 | Harmless on Android 5–6, where cleartext is allowed anyway. |
| Newer Media3 and AndroidX versions available | Media3 1.6.1 is the tested version; an update needs a new round of playback tests on real devices. |
| Insecure base configuration (cleartext) | Intended: playlists and streams are the user's own and are often plain HTTP. |
| `allowBackup` deprecated on Android 12+ | Still honoured; credentials stay out of Android backups. |
| Overdraw, monochrome launcher icon | Cosmetic. |

## Not covered by automated tests

- Playback on real hardware (codecs, Dolby, 4K, HDR) depends on the device and is checked by hand on Android TV.
