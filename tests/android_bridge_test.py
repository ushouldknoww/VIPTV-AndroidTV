"""The Android app, simulated in Chromium: the page runs with a fake window.VIPTVAndroid bridge
that records the calls and answers like VideoController (ExoPlayer) would. Checks the interface side
of the app: key delivery, keyboard hints, exit, NativeVideo events, preview/full-screen
layout and hand-over, track lists, subtitles, codecs.
Requirements: pip install playwright && playwright install chromium (or CHROME=/path/to/chrome).
Run: python tests/android_bridge_test.py"""
import json, os, pathlib, sys, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs
from playwright.sync_api import sync_playwright

# Windows consoles default to a legacy code page that cannot print '−' or '›'.
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    sys.stderr.reconfigure(encoding='utf-8', errors='replace')

APP = pathlib.Path(__file__).resolve().parents[1] / 'app' / 'src' / 'main' / 'assets'
NOW = int(time.time())

UPNEXT_SHOWN = "(function(){var e=document.getElementById('upNext'); return !!e && getComputedStyle(e).display !== 'none' && e.getBoundingClientRect().width > 0;})()"  # what the viewer sees, not just the attribute

FAKE_BRIDGE = r"""
(function () {
  var calls = [], sessions = {};
  function emit(id, type, data) { setTimeout(function () { if (window.VIPTVPlatform) VIPTVPlatform._ev(id, type, data || null); }, 0); }
  window.__calls = calls;
  window.__native = { current: 0, emit: emit, sessions: sessions };
  window.VIPTVAndroid = {
    exit: function () { calls.push(['exit']); },
    fieldFocus: function (on) { calls.push(['fieldFocus', on]); },
    hideKeyboard: function () { calls.push(['hideKeyboard']); },
    playerLoad: function (id, json) {
      var o = JSON.parse(json); calls.push(['load', id, o]);
      var live = /\/live\//.test(o.url), t = 0, dur = live ? -1 : /\/40\d\d\./.test(o.url) ? 7200 : 600;  /* 40xx: films of a saga listed as a series */
      __native.current = id; sessions[id] = { url: o.url, playing: o.play, muted: o.muted, t: 0 };
      setTimeout(function () {
        if (__native.current !== id) return;
        if (/\/7[78]\.[a-z0-9]+$/.test(o.url)) {   /* a 4K film (77) or live channel (78) this device cannot decode */
          emit(id, 'codecs', { s: 'H.265/HEVC 3840×2160 · Dolby E-AC-3', limit: '1920×1080' });
          emit(id, 'error', { code: 3, msg: 'ERROR_CODE_DECODER_INIT_FAILED' });
          return;
        }
        emit(id, 'tracks', { audio: [{ g: 0, i: 0, label: '', lang: 'ita', on: true }, { g: 1, i: 0, label: 'English', lang: 'eng', on: false }], text: [{ g: 2, i: 0, label: '', lang: 'ita', on: false }] });
        emit(id, 'codecs', { s: 'H.265/HEVC 1920×1080 · Dolby AC-3' });
        emit(id, 'meta', { t: 0, d: dur, b: 5, w: 1920, h: 1080 });
        if (o.play) emit(id, 'playing');
        sessions[id].timer = setInterval(function () {
          if (__native.current !== id) { clearInterval(sessions[id].timer); return; }
          if (sessions[id].playing) sessions[id].t += 0.25;
          t = sessions[id].t;
          emit(id, 'time', { t: t, d: dur, b: t + 5, w: 1920, h: 1080 });
        }, 250);
      }, 150);
    },
    playerPlay: function (id) { calls.push(['play', id]); if (sessions[id]) { sessions[id].playing = true; emit(id, 'playing'); } },
    playerPause: function (id) { calls.push(['pause', id]); if (sessions[id]) sessions[id].playing = false; },
    playerSeek: function (id, ms) { calls.push(['seek', id, ms]); if (sessions[id]) sessions[id].t = ms / 1000; },
    playerMute: function (id, m) { calls.push(['mute', id, m]); },
    playerLayout: function (id, json) { calls.push(['layout', id, JSON.parse(json)]); },
    playerSelectTrack: function (id, type, g, i) { calls.push(['track', id, type, g, i]); },
    playerAddSubtitle: function (id, vtt, label) { calls.push(['subs', id, vtt.slice(0, 6), label]); },
    playerStop: function (id) { calls.push(['stop', id]); if (__native.current === id) __native.current = 0; }
  };
}());
"""


class Fake(BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def send(self, status, body, mime='application/json'):
        body = json.dumps(body).encode() if isinstance(body, (dict, list)) else body.encode()
        self.send_response(status)
        self.send_header('Content-Type', mime)
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Access-Control-Allow-Origin', '*')
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        u = urlparse(self.path)
        q = {k: v[0] for k, v in parse_qs(u.query).items()}
        if u.path == '/subs.srt':
            return self.send(200, '1\n00:00:01,000 --> 00:00:02,000\nCiao\n', 'text/plain')
        if u.path != '/player_api.php':
            return self.send(404, {})
        a = q.get('action', '')
        data = {
            '': {'user_info': {'auth': 1, 'status': 'Active', 'exp_date': str(NOW + 10 * 86400), 'allowed_output_formats': ['ts', 'm3u8']}, 'server_info': {'timestamp_now': NOW}},
            'get_live_categories': [{'category_id': '1', 'category_name': 'Notizie'}],
            'get_live_streams': [{'stream_id': 100 + i, 'num': i, 'name': 'Canale %d' % i, 'category_id': '1'} for i in (1, 2, 3)],
            'get_short_epg': {'epg_listings': []},
            'get_vod_categories': [{'category_id': '10', 'category_name': 'Film'}],
            'get_vod_streams': [{'stream_id': i, 'name': 'Film %02d' % i, 'category_id': '10', 'container_extension': 'mkv'} for i in range(1, 4)],
            'get_vod_info': {'info': {'plot': 'Trama', 'duration': '01:52:00'}},
            'get_series_categories': [{'category_id': '20', 'category_name': 'Serie'}], 'get_series': [{'series_id': 300, 'name': 'Show', 'category_id': '20'}],
            'get_series_info': {'info': {}, 'episodes': {str(n): [{'id': '9%02d1' % n, 'title': 'S%d E1' % n, 'episode_num': 1, 'container_extension': 'mkv', 'info': {}}] for n in range(1, 13)}} if q.get('series_id') == '301' else {'info': {}, 'episodes': {'1': [{'id': '4001', 'title': 'First film', 'episode_num': 1, 'container_extension': 'mkv', 'info': {}}, {'id': '4002', 'title': 'Second film', 'episode_num': 2, 'container_extension': 'mkv', 'info': {}}]}} if q.get('series_id') == '302' else {'info': {'plot': 'Series plot', 'genre': 'Drama'}, 'episodes': {
                '1': [{'id': '3001', 'title': 'Pilot', 'episode_num': 1, 'container_extension': 'mkv', 'info': {'plot': 'Primo', 'duration_secs': 2700}},
                      {'id': '3002', 'title': 'Second', 'episode_num': 2, 'container_extension': 'mkv', 'info': {}}],
                '2': [{'id': '3101', 'title': 'Ritorno', 'episode_num': 1, 'container_extension': 'mkv', 'info': {}}]}},
        }.get(a)
        return self.send(200 if data is not None else 404, data if data is not None else {})


server = ThreadingHTTPServer(('127.0.0.1', 0), Fake)
threading.Thread(target=server.serve_forever, daemon=True).start()
BASE = 'http://127.0.0.1:%d' % server.server_port
passed = 0


def ok(name):
    global passed
    passed += 1
    print('PASS', name)


with sync_playwright() as p:
    opts = {'args': ['--no-sandbox']}
    if os.environ.get('CHROME'):
        opts['executable_path'] = os.environ['CHROME']
    browser = p.chromium.launch(**opts)
    # An Android TV WebView: 960×540 CSS pixels at device pixel ratio 2 (1080p screen).
    page = browser.new_page(viewport={'width': 960, 'height': 540}, device_scale_factor=2, bypass_csp=True)
    page.add_init_script(FAKE_BRIDGE)
    errors = []
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.on('console', lambda m: errors.append(m.text) if m.type == 'error' and 'Failed to load resource' not in m.text else None)

    def calls(kind=None):
        return [c for c in page.evaluate('__calls') if kind is None or c[0] == kind]

    def clear():
        page.evaluate('__calls.length = 0')

    def native_key(code, wait=200):
        assert page.evaluate('VIPTVPlatform.key(%d)' % code) == 'ok'
        page.wait_for_timeout(wait)

    def key(name, wait=150):
        page.keyboard.press(name)
        page.wait_for_timeout(wait)

    def focused():
        return page.evaluate("document.activeElement ? document.activeElement.textContent : ''")

    def view():
        return page.evaluate('VIPTVUI.current && VIPTVUI.current.id')

    def wait_for(js, timeout=8000):
        page.wait_for_function(js, timeout=timeout)

    page.goto((APP / 'index.html').as_uri())
    page.evaluate('localStorage.clear(); VIPTVStore.reset()')
    page.reload()
    page.wait_for_timeout(900)
    assert page.evaluate('VIPTVPlatform.android') is True
    scale = page.evaluate("getComputedStyle(document.getElementById('stage')).transform")
    assert scale.startswith('matrix(0.5, 0, 0, 0.5'), scale
    ok('Android platform detected; 1920×1080 stage scaled to the 960×540 CSS viewport (full 1080p pixels at DPR 2)')

    native_key(461, 400)
    assert view() == 'home', view()
    ok('BACK from the app (key 461) closes the welcome screen')

    # Xtream playlist with the form: text fields tell the app when they have the focus.
    page.evaluate("VIPTVUI.go('playlists')")
    page.wait_for_timeout(300)
    key('Enter', 300)
    key('Enter', 300)  # Xtream (first option)
    page.evaluate("document.activeElement && document.activeElement.blur()")
    clear()
    page.focus('[data-field="name"]')
    page.wait_for_timeout(50)
    assert calls('fieldFocus')[-1] == ['fieldFocus', True], calls('fieldFocus')
    page.fill('[data-field="name"]', 'Prova')
    page.fill('[data-field="url"]', BASE + '/get.php?username=u&password=p')
    page.evaluate("document.querySelector('.vp-dialog .btn-primary').focus()")
    page.wait_for_timeout(50)
    assert calls('fieldFocus')[-1] == ['fieldFocus', False], calls('fieldFocus')
    ok('Text fields report focus in/out to the app (OK then opens the on-screen keyboard)')
    key('Enter', 300)
    for _ in range(10):
        if page.query_selector('.vp-dialog') is None or view() == 'home':
            break
        key('Enter', 400)
    wait_for("VIPTVUI.current.id==='home' && !VIPTVApp.demo", 10000)
    ok('Xtream provider added and connected')

    bg = page.evaluate('''Promise.all(['movies', 'series'].map(function (id) {
      var img = getComputedStyle(document.querySelector('[data-home=' + id + ']')).backgroundImage;
      var m = /url\\("?([^")]+)"?\\)/.exec(img);
      return new Promise(function (ok) { var i = new Image(); i.onload = function () { ok(i.naturalWidth); }; i.onerror = function () { ok(0); }; i.src = m ? m[1] : ''; });
    }))''')
    assert bg == [1280, 1280], bg
    ok('Home: photo mosaic behind the Film and Serie TV tiles (img/home-mosaic.jpg, 1280×720)')

    # ---------- Live preview (native video over the WebView) ----------
    clear()
    page.evaluate("VIPTVUI.go('live')")
    page.wait_for_timeout(600)
    key('ArrowDown', 600)   # Notizie (first row is ♥ Favorites, empty)
    key('ArrowRight', 300)  # channels
    wait_for("__calls.some(function(c){return c[0]==='load'})", 8000)
    load = calls('load')[0]
    sid = load[1]
    assert load[2]['url'].endswith('/live/u/p/101.m3u8') and load[2]['format'] == 'm3u8' and load[2]['muted'] is True and load[2]['play'] is True, load
    cands = page.evaluate("VIPTVPlayer.owner().list.map(function(c){return c.url.split('/').pop() + ':' + (c.engine||'native')})")
    assert cands == ['101.m3u8:native', '101.ts:native'], cands
    wait_for("VIPTVLive && document.querySelector('#livePreview .native-video')")
    page.wait_for_timeout(700)
    lay = [c for c in calls('layout') if c[1] == sid]
    assert lay and lay[-1][2]['full'] is False and lay[-1][2]['visible'] is True, lay[-1:]
    box = page.evaluate("(function(){var r=document.getElementById('livePreview').getBoundingClientRect();return [r.left,r.top,r.width,r.height]})()")
    last = lay[-1][2]
    assert abs(last['x'] - box[0]) < 1 and abs(last['w'] - box[2]) < 1 and last['vw'] == 960, (last, box)
    assert 'native-full' not in page.evaluate('document.documentElement.className')
    ok('Live preview: HLS then TS to ExoPlayer, one try per address, muted, box position sent in CSS pixels, page stays opaque')

    stats_codecs = page.evaluate("VIPTVPlayer.owner() && VIPTVPlayer.owner().stats.codecs")
    page.evaluate("void VIPTVUI.confirm({title:'x', text:'y'})")
    page.wait_for_timeout(500)
    assert [c for c in calls('layout') if c[1] == sid][-1][2]['visible'] is False
    native_key(461, 400)
    page.wait_for_timeout(400)
    assert [c for c in calls('layout') if c[1] == sid][-1][2]['visible'] is True
    ok('A dialog over the preview hides the native video; it comes back when the dialog closes')

    # ---------- Colour keys as a menu (OK held down) ----------
    assert 'Hold OK: color keys' in page.inner_text('#hints'), page.inner_text('#hints')
    def colour_menu(downs):
        assert page.evaluate('VIPTVPlatform.colorMenu()') == 'ok'
        page.wait_for_timeout(300)
        assert 'Color keys' in page.inner_text('.vp-dialog')
        for _ in range(downs):
            key('ArrowDown', 80)
        key('Enter', 500)
    opts = page.evaluate("VIPTVPlatform.colorMenu() && [].map.call(document.querySelectorAll('.vp-dialog .pick-row, .vp-dialog button'), function (b) { return b.innerText.replace(/\\s+/g, ' '); })")
    assert any('Green' in o and 'Favorite' in o for o in opts) and any('Yellow' in o and 'Replay' in o for o in opts), opts
    native_key(461, 300)
    colour_menu(1)  # Green
    assert page.evaluate("VIPTVStore.isFavorite('live', 101)") is True
    colour_menu(1)
    assert page.evaluate("VIPTVStore.isFavorite('live', 101)") is False
    ok('Hold OK: colour-key menu (Green favourite, Yellow replay) with a hint in the key bar; Green from the menu toggles the focused channel as favourite')

    # ---------- Full-screen player takes over the preview ----------
    clear()
    page.evaluate("document.querySelector('#chList .focusable, #chList [data-idx]') && document.querySelector('#chList .focusable, #chList [data-idx]').focus()")
    key('Enter', 900)
    assert page.evaluate('VIPTVUI.player.isOpen()')
    assert not calls('load') and not calls('stop'), 'no reconnection: ' + str(calls())
    full = [c for c in calls('layout') if c[1] == sid]
    assert full and full[-1][2]['full'] is True, full[-1:]
    assert ['mute', sid, False] in calls('mute')
    assert 'native-full' in page.evaluate('document.documentElement.className')
    bg = page.evaluate("[getComputedStyle(document.body).backgroundColor, getComputedStyle(document.querySelector('.player-host')).backgroundColor, getComputedStyle(document.getElementById('app')).visibility]")
    assert bg == ['rgba(0, 0, 0, 0)', 'rgba(0, 0, 0, 0)', 'hidden'], bg
    page.screenshot(path='/tmp/android-player.png')
    ok('OK on the channel: the player takes over the same native stream (no reload), unmuted, full screen with a transparent page')

    page.wait_for_timeout(1300)
    assert page.evaluate('VIPTVUI.player.engine.stats.codecs') == 'H.265/HEVC 1920×1080 · Dolby AC-3'
    assert page.evaluate('VIPTVUI.player.engine.state') == 'playing'
    a = page.evaluate('VIPTVUI.player.engine.video.audioTracks.length')
    assert a == 2
    page.evaluate("var a=VIPTVUI.player.engine.video.audioTracks; for (var k=0;k<a.length;k++) a[k].enabled = k===1;")
    assert calls('track')[-1] == ['track', sid, 'audio', 1, 0], calls('track')
    page.evaluate("var t=VIPTVUI.player.engine.video.textTracks; t[0].mode='showing'")
    page.evaluate("var t=VIPTVUI.player.engine.video.textTracks; t[0].mode='disabled'")
    assert calls('track')[-2:] == [['track', sid, 'text', 2, 0], ['track', sid, 'text', -1, -1]], calls('track')
    ok('Codec line from the native player; audio and subtitle tracks selectable through the bridge')

    clear()
    native_key(10252, 300)   # play/pause
    assert calls('pause') == [['pause', sid]] and page.evaluate('VIPTVUI.player.engine.state') == 'paused'
    native_key(415, 300)
    assert calls('play') == [['play', sid]]
    ok('Media keys from the app: pause and play reach ExoPlayer')

    clear()
    native_key(404, 300)  # green: favourite
    assert page.evaluate("VIPTVStore.isFavorite('live', 101)") is True
    native_key(33, 1500)  # CH+: next channel
    loads = calls('load')
    assert calls('stop') and calls('stop')[0][1] == sid and loads and loads[-1][2]['url'].endswith('/102.m3u8') and loads[-1][2]['muted'] is False, calls()
    sid = loads[-1][1]
    ok('Green adds the channel to favourites; CH+ zaps: old stream stopped, next channel loaded unmuted')

    clear()
    native_key(461, 300)  # hide OSD
    native_key(461, 600)  # close the player
    assert not page.evaluate('VIPTVUI.player.isOpen()')
    assert 'native-full' not in page.evaluate('document.documentElement.className')
    assert ['stop', sid] in calls('stop'), calls()
    ok('BACK closes the player: native stream stopped, page opaque again')

    # ---------- Movie: resume position, seek, external subtitles ----------
    page.evaluate("VIPTVStore.saveResume(VIPTVApp.resumeKey({stream_id:1, name:'Film 01', container_extension:'mkv'}, 'movies'), 120, true)")
    clear()
    page.evaluate("void VIPTVApp.play({stream_id:1, name:'Film 01', container_extension:'mkv', category_id:'10'}, 'movies')")
    page.wait_for_timeout(500)
    key('Enter', 1200)  # «Resume from…»
    load = calls('load')
    assert load and load[-1][2]['url'].endswith('/movie/u/p/1.mkv'), load
    sid = load[-1][1]
    assert ['seek', sid, 120000] in calls('seek'), calls('seek')
    assert page.evaluate('VIPTVUI.player.engine.duration') == 600
    clear()
    page.evaluate("VIPTVUI.player.engine.seekBy(30)")
    assert calls('seek')[-1][1] == sid
    ok('Movie: duration from the native player, resume position restored with a seek, ±30 s seeking')

    page.evaluate("VIPTVUI.player.engine.video.addSubtitles('WEBVTT\\n\\n00:01.000 --> 00:02.000\\nCiao', 'Sottotitoli')")
    assert calls('subs')[-1] == ['subs', sid, 'WEBVTT', 'Sottotitoli']
    ok('External subtitles are handed to the native player as WebVTT')

    clear()
    native_key(461, 300)
    native_key(461, 600)
    page.evaluate("VIPTVUI.go('home', null, {root:true})")
    page.wait_for_timeout(400)
    native_key(461, 400)
    assert page.query_selector('.vp-dialog') is not None
    page.evaluate("document.querySelector('.vp-dialog .btn-primary').click()")
    page.wait_for_timeout(300)
    assert calls('exit') == [['exit']], calls()
    ok('BACK on Home asks to exit; confirming calls the app exit (Activity.finish)')

    # ---------- Requests through the app's NetProxy: final address and failures in headers ----------
    def proxy_route(route):
        u = route.request.url
        hdr = {'Access-Control-Allow-Origin': '*', 'Access-Control-Expose-Headers': 'Content-Length, X-VIPTV-URL, X-VIPTV-Error'}
        if u.endswith('/px-fail'):
            hdr['X-VIPTV-Error'] = 'timeout'
            return route.fulfill(status=502, headers=hdr, body='')
        hdr['X-VIPTV-URL'] = 'https://Other.example/Final.json?User=AbC'
        route.fulfill(status=200, headers=hdr, content_type='application/json', body='{"a":1}')
    page.route('**/px-*', proxy_route)
    r = page.evaluate('''Promise.all([
      VIPTVNet.request('%s/px-ok', {raw: true}).then(function (r) { return r.url; }, function (e) { return 'ERR ' + e.message; }),
      VIPTVNet.request('%s/px-fail').then(function () { return 'ok'; }, function (e) { return 'ERR ' + e.message; }),
      VIPTVNet.stream('%s/px-ok', function () {}).then(function (r) { return r.url; }, function (e) { return 'ERR ' + e.message; }),
      VIPTVNet.stream('%s/px-fail', function () {}).then(function () { return 'ok'; }, function (e) { return 'ERR ' + e.message; })
    ])''' % (BASE, BASE, BASE, BASE))
    assert r == ['https://Other.example/Final.json?User=AbC', 'ERR Timeout', 'https://Other.example/Final.json?User=AbC', 'ERR Timeout'], r
    ok('Network layer: final address after redirects and connection failures read from the NetProxy headers (XHR and streaming fetch)')

    # ---------- Forms: Done on the keyboard closes it and the focus stays; emoji picker ----------
    clear()
    page.evaluate("void VIPTVUI.prompt({ title: 'Nome', value: 'Casa', maxlength: 80, emoji: true })")
    page.wait_for_timeout(300)
    assert page.evaluate("document.activeElement.getAttribute('data-field')") == 'value'
    key('Enter', 200)
    assert calls('hideKeyboard') == [['hideKeyboard']] and page.evaluate("document.activeElement.getAttribute('data-field')") == 'value', calls()
    page.evaluate("document.querySelector('.vp-dialog .btn-primary').click()")
    page.wait_for_timeout(300)
    page.evaluate("void VIPTVUI.prompt({ title: 'Password', type: 'password', value: 'segreta', reveal: true })")
    page.wait_for_timeout(300)
    assert page.evaluate("document.querySelector('[data-field=value]').type") == 'password'
    key('ArrowRight', 150)  # caret at the end: Right reaches the eye button inside the field
    assert 'reveal-btn' in page.evaluate("document.activeElement.className")
    box = page.evaluate("(function(){var i=document.querySelector('[data-field=value]').getBoundingClientRect(), b=document.activeElement.getBoundingClientRect(); return [b.left>=i.left, b.right<=i.right, b.top>=i.top, b.bottom<=i.bottom];})()")
    assert box == [True, True, True, True], box
    key('Enter', 200)
    assert page.evaluate("document.querySelector('[data-field=value]').type") == 'text' and 'on' in page.evaluate("document.activeElement.className")
    key('Enter', 200)
    assert page.evaluate("document.querySelector('[data-field=value]').type") == 'password'
    page.evaluate("document.querySelector('.vp-dialog .btn-primary').click()")
    page.wait_for_timeout(300)
    ok('Forms: Done on the keyboard closes it, the field keeps the focus; eye button inside the password field shows and hides it')

    # ---------- Search at the top of the categories ----------
    page.evaluate("VIPTVUI.go('movies')")
    wait_for("document.querySelectorAll('#catList [data-ci]').length >= 1")
    assert page.evaluate("!!document.querySelector('.col-cats > #catSearch') && document.querySelector('.col-cats').firstElementChild.id === 'catSearch'")
    page.evaluate("document.querySelector('#catList [data-ci=\"0\"]').focus()")
    key('ArrowUp', 200)
    assert page.evaluate("document.activeElement.id") == 'catSearch'
    key('ArrowDown', 200)
    assert page.evaluate("document.activeElement.getAttribute('data-ci')") == '0'
    ok('Movies: search field at the top left above the categories; Up from the first category reaches it, Down goes back')

    # ---------- Series: season tabs and episode cards ----------
    page.evaluate("VIPTVUI.go('series-detail', { item: { series_id: 300, name: 'Show', category_id: '20' } })")
    wait_for("document.querySelectorAll('#episodeList .ep-card').length === 2")
    assert 'Pilot' in focused() and '45 min' in focused() and 'Primo' in focused(), focused()
    assert page.inner_text('#seriesPlot') == 'Series plot' and 'Drama' in page.inner_text('#seriesMeta')
    key('ArrowRight', 150)
    assert 'Second' in focused()
    key('ArrowUp', 150)
    assert 'season-tab' in page.evaluate("document.activeElement.className")
    key('ArrowRight', 300)
    assert page.evaluate("document.querySelectorAll('#episodeList .ep-card').length") == 1 and 'Ritorno' in page.inner_text('#episodeList')
    key('ArrowDown', 200)
    assert 'Ritorno' in focused()
    ok('Series: header with plot and genre, season tabs (Left/Right change season), episode cards with duration and plot')

    # ---------- Player: progress bar moved with Left/Right, jump when the keys stop ----------
    clear()
    page.evaluate("void VIPTVApp.play({stream_id:2, name:'Film 02', container_extension:'mkv', category_id:'10'}, 'movies')")
    wait_for("VIPTVUI.player.engine && VIPTVUI.player.engine.state === 'playing'", 8000)
    sid = calls('load')[-1][1]
    page.wait_for_timeout(600)
    native_key(461, 300)  # hide the OSD
    start = page.evaluate("VIPTVUI.player.engine.video.currentTime")
    for _ in range(3):
        key('ArrowRight', 120)
    assert page.evaluate("document.activeElement.id") == 'osdSeek' and page.inner_text('#osdBubble') != ''
    assert not [c for c in calls('seek') if c[1] == sid], 'no jump while the keys are moving'
    page.wait_for_timeout(1500)
    seeks = [c for c in calls('seek') if c[1] == sid]
    assert seeks and abs(seeks[-1][2] / 1000 - (start + 30)) < 2, (seeks, start)
    for _ in range(2):
        key('ArrowLeft', 120)
    native_key(461, 200)  # BACK cancels the move
    page.wait_for_timeout(1400)
    assert len([c for c in calls('seek') if c[1] == sid]) == len(seeks), 'cancelled move does not jump'
    native_key(461, 200); native_key(461, 400)
    ok('Player: Left/Right move the cursor on the progress bar (+30 s here), the jump happens when the keys stop; BACK cancels')

    # ---------- A film the device cannot decode ----------
    page.evaluate("void VIPTVApp.play({stream_id:77, name:'Film 4K', container_extension:'mkv', category_id:'10'}, 'movies')")
    wait_for("/decode/.test(document.getElementById('playerMsg').textContent)", 8000)
    msg = page.inner_text('#playerMsg')
    assert 'H.265/HEVC 3840×2160' in msg and 'up to 1920×1080' in msg, msg
    native_key(461, 200); native_key(461, 400)
    ok('A film the device cannot decode: message with the codec, the resolution and the size the decoder reaches; no endless retry')

    # ---------- A live channel the device cannot decode ----------
    clear()
    page.evaluate("void VIPTVApp.play({stream_id:78, name:'Canale UHD', category_id:'1'}, 'live')")
    wait_for("/decode/.test(document.getElementById('playerMsg').textContent)", 12000)
    page.wait_for_timeout(6000)
    n = len(calls('load'))
    assert page.evaluate("VIPTVUI.player.engine.finished") and n <= 3, n
    assert 'up to 1920×1080' in page.inner_text('#playerMsg')
    native_key(461, 200); native_key(461, 400)
    ok('A live channel the device cannot decode stops with the decoder message instead of reconnecting for ever')

    # ---------- Series with many seasons: the tabs scroll ----------
    page.evaluate("VIPTVUI.go('series-detail', { item: { series_id: 301, name: 'Lunga', category_id: '20' } })")
    wait_for("document.querySelectorAll('#seasonList .season-tab').length === 12")
    key('ArrowUp', 150)
    for _ in range(11):
        key('ArrowRight', 60)
    page.wait_for_timeout(200)
    vis = page.evaluate("(function(){var h=document.getElementById('seasonList').getBoundingClientRect(), a=document.querySelector('#seasonList .active').getBoundingClientRect(); return [a.left>=h.left-1, a.right<=h.right+1, document.querySelector('#seasonList .active').textContent, document.getElementById('seasonList').scrollLeft > 0];})()")
    assert vis[0] and vis[1] and vis[2].startswith('Season 12') and vis[3], vis
    assert 'S12 E1' in page.inner_text('#episodeList')
    ok('Series with 12 seasons: the season row scrolls so the selected season stays visible')

    # ---------- Up next: last minute of an episode ----------
    page.evaluate("VIPTVUI.go('series-detail', { item: { series_id: 300, name: 'Show', category_id: '20' } })")
    wait_for("document.querySelectorAll('#episodeList .ep-card').length === 2")
    page.evaluate("document.querySelector('#episodeList [data-ei=\"0\"]').focus()")
    clear()
    key('Enter', 600)
    if page.query_selector('.vp-dialog'):
        page.evaluate("document.querySelector('.vp-dialog .btn-primary').click()")
    wait_for("VIPTVUI.player.engine && VIPTVUI.player.engine.state === 'playing'", 8000)
    assert (not page.evaluate(UPNEXT_SHOWN))
    assert 'Show' in page.inner_text('#osdSub'), page.inner_text('#osdSub')
    page.evaluate("VIPTVUI.player.engine.video.currentTime = 505")  # 95 s left: not yet
    page.wait_for_timeout(700)
    assert (not page.evaluate(UPNEXT_SHOWN))
    page.evaluate("VIPTVUI.player.engine.video.currentTime = 515")  # 85 s left
    wait_for(UPNEXT_SHOWN, 4000)
    assert 'Second' in page.inner_text('#upNext') and 'S1 E2' in page.inner_text('#upNext')
    bg = page.evaluate("[getComputedStyle(document.getElementById('upNext')).backgroundColor, getComputedStyle(document.getElementById('upNext')).color]")
    assert bg[1] == 'rgb(255, 255, 255)' and bg[0].startswith('rgba(150, 153, 159'), bg
    if 'osd-hidden' in page.evaluate("document.getElementById('playerOsd').className"):
        native_key(457, 300)  # Info shows the OSD
    assert 'above-osd' in page.evaluate("document.getElementById('upNext').className")
    page.evaluate("document.getElementById('osdSeek').focus()")
    key('ArrowUp', 300)  # from the progress bar up to the card
    assert page.evaluate("document.activeElement.id") == 'upNext'
    accent = page.evaluate("(function(){var d=document.createElement('i'); d.style.color='var(--accent)'; document.body.appendChild(d); var c=getComputedStyle(d).color; d.remove(); return c;})()")
    focused_bg = page.evaluate("getComputedStyle(document.getElementById('upNext')).backgroundColor")
    assert focused_bg == accent, (focused_bg, accent)
    key('ArrowDown', 300)
    assert page.evaluate("document.activeElement.id") != 'upNext'
    native_key(461, 300)  # hide the OSD
    assert 'above-osd' not in page.evaluate("document.getElementById('upNext').className")
    assert page.evaluate("getComputedStyle(document.getElementById('upNext')).backgroundColor").startswith('rgba(150, 153, 159')
    native_key(457, 300)  # OSD again: Up from the bar, OK on the card
    page.evaluate("document.getElementById('osdSeek').focus()")
    key('ArrowUp', 300); key('Enter', 900)
    assert calls('load')[-1][2]['url'].endswith('/3002.mkv'), calls('load')[-1]
    native_key(461, 200); native_key(461, 400)
    ok('Up next: card 90 s before the end (light grey, white text); with the OSD open it sits above the progress bar, Up selects it (accent colour) and OK plays it')

    # ---------- Up next never on films ----------
    for kind_open in ["void VIPTVApp.play({stream_id:2, name:'Film 02', container_extension:'mkv', category_id:'10'}, 'movies', {fromStart:true})"]:
        page.evaluate(kind_open)
        wait_for("VIPTVUI.player.engine && VIPTVUI.player.engine.state === 'playing'", 8000)
        for at in (515, 560, 590):
            page.evaluate("VIPTVUI.player.engine.video.currentTime = %d" % at)
            page.wait_for_timeout(600)
            assert (not page.evaluate(UPNEXT_SHOWN)), ('film', at, page.evaluate("VIPTVUI.player.kind"))
        native_key(461, 200); native_key(461, 400)
    page.evaluate("VIPTVUI.go('series-detail', { item: { series_id: 302, name: 'Saga', category_id: '20' } })")
    wait_for("document.querySelectorAll('#episodeList .ep-card').length === 2")
    page.evaluate("document.querySelector('#episodeList [data-ei=\"0\"]').focus()")
    key('Enter', 600)
    if page.query_selector('.vp-dialog'): page.evaluate("document.querySelector('.vp-dialog .btn-primary').click()")
    wait_for("VIPTVUI.player.engine && VIPTVUI.player.engine.state === 'playing' && VIPTVUI.player.engine.duration === 7200", 8000)
    for at in (7130, 7180):
        page.evaluate("VIPTVUI.player.engine.video.currentTime = %d" % at); page.wait_for_timeout(600)
        assert (not page.evaluate(UPNEXT_SHOWN)), ('saga', at)
    native_key(461, 200); native_key(461, 400)
    ok('Up next never appears on films (also films of a saga listed under Series)')

    page.evaluate("void VIPTVApp.play({stream_id:101, name:'Canale', category_id:'1'}, 'live')")
    wait_for("VIPTVUI.player.engine && VIPTVUI.player.engine.state === 'playing'", 8000)
    page.wait_for_timeout(1500)
    assert not page.evaluate(UPNEXT_SHOWN)
    native_key(457, 300); assert not page.evaluate(UPNEXT_SHOWN)  # also with the OSD open
    native_key(461, 200); native_key(461, 200); native_key(461, 400)
    ok('Up next never appears on live TV')

    # ---------- Continue watching: preview, films then series, BLUE asks first ----------
    page.evaluate('''(function () {
      var S = VIPTVStore;
      S.clearHistory();
      S.addRecent({ stream_id: 3001, name: 'Pilot', series_name: 'Show', parent_series_id: 300, season: 1, episode_num: 1, category_id: '20' }, 'episode');
      S.saveResume('episode:3001', 300, true); S.setRecentDuration('episode', 3001, 2700);
      S.addRecent({ stream_id: 1, name: 'Film 01', category_id: '10', container_extension: 'mkv' }, 'movies');
      S.saveResume('movies:1', 600, true); S.setRecentDuration('movies', 1, 6000);
      S.addRecent({ stream_id: 2, name: 'Film 02', category_id: '10', container_extension: 'mkv' }, 'movies');
      S.saveResume('movies:2', 60, true);
    })()''')
    page.evaluate("VIPTVUI.go('history')")
    page.wait_for_timeout(400)
    order = page.evaluate("Array.prototype.map.call(document.querySelectorAll('#historyList .list-head, #historyList .list-row'), function (e) { return e.className.indexOf('list-head') >= 0 ? '#' + e.textContent : e.querySelector('.row-main').textContent; })")
    assert order == ['#Movies', 'Film 02', 'Film 01', '#Series', 'Show  ·  S1 E1'], order
    assert page.inner_text('#historyPreview .preview-title') == 'Film 02'
    key('ArrowDown', 200); key('ArrowDown', 200)
    assert page.inner_text('#historyPreview .preview-title') == 'Show' and 'S1 E1' in page.inner_text('#historyPreview')
    native_key(406, 300)  # BLUE
    assert page.query_selector('.vp-dialog') is not None and 'Show' in page.inner_text('.vp-dialog')
    native_key(461, 300)  # cancel
    assert page.query_selector('.vp-dialog') is None and 'Show' in page.inner_text('#historyList')
    native_key(406, 300)
    page.evaluate("document.querySelector('.vp-dialog .dialog-buttons button').click()")
    page.wait_for_timeout(300)
    assert 'Show' not in page.inner_text('#historyList'), page.inner_text('#historyList')
    ok('Continue watching: preview on the left, films first then series (one row per series), BLUE asks for confirmation before removing')

    # ---------- From Continue watching: episode, then a film (no Up next on the film) ----------
    page.evaluate("""(function () { var S = VIPTVStore;
      S.addRecent({ stream_id: 3001, name: 'Pilot', series_name: 'Show', parent_series_id: 300, season: 1, episode_num: 1, category_id: '20' }, 'episode');
      S.saveResume('episode:3001', 300, true); })()""")
    page.evaluate("VIPTVUI.go('history')"); page.wait_for_timeout(400)
    def play_row(label):
        page.evaluate("(function(l){var r=[].filter.call(document.querySelectorAll('#historyList .list-row'),function(e){return e.textContent.indexOf(l)>=0;})[0]; r.focus();})(%r)" % label)
        key('Enter', 600)
        if page.query_selector('.vp-dialog'): page.evaluate("document.querySelector('.vp-dialog .btn-primary').click()")
        wait_for("VIPTVUI.player.engine && VIPTVUI.player.engine.state === 'playing'", 8000)
    play_row('Show'); page.wait_for_timeout(800)
    native_key(461, 200); native_key(461, 400)
    page.evaluate("VIPTVUI.go('history')"); page.wait_for_timeout(400)
    play_row('Film 01')
    kind = page.evaluate("VIPTVUI.player.kind")
    for at in (515, 590):
        page.evaluate("VIPTVUI.player.engine.video.currentTime = %d" % at); page.wait_for_timeout(600)
        assert (not page.evaluate(UPNEXT_SHOWN)), (kind, at)
    native_key(461, 200); native_key(461, 400)
    ok('From Continue watching: an episode then a film; no Up next on the film')

    # ---------- Settings: Up next 150 s before the end ----------
    page.evaluate("VIPTVUI.go('settings')"); page.wait_for_timeout(400)
    page.evaluate("document.querySelector('[data-set=upNext]').focus()")
    assert '90 s' in page.inner_text('[data-set=upNext] .set-value'), page.inner_text('[data-set=upNext]')
    key('Enter', 400)
    page.evaluate("(function(){var b=[].filter.call(document.querySelectorAll('.vp-dialog button'),function(x){return /^\\s*150 s/.test(x.textContent);})[0]; b.click();})()")
    page.wait_for_timeout(400)
    assert '150 s' in page.inner_text('[data-set=upNext] .set-value'), page.inner_text('[data-set=upNext]')
    assert page.evaluate("VIPTVStore.getPreferences().upNext") == 150
    page.evaluate("VIPTVUI.go('series-detail', { item: { series_id: 300, name: 'Show', category_id: '20' } })")
    wait_for("document.querySelectorAll('#episodeList .ep-card').length === 2")
    page.evaluate("document.querySelector('#episodeList [data-ei=\"0\"]').focus()")
    key('Enter', 600)
    if page.query_selector('.vp-dialog'): page.evaluate("document.querySelector('.vp-dialog .btn-primary').click()")
    wait_for("VIPTVUI.player.engine && VIPTVUI.player.engine.state === 'playing'", 8000)
    page.evaluate("VIPTVUI.player.engine.video.currentTime = 440"); page.wait_for_timeout(700)  # 160 s left
    assert not page.evaluate(UPNEXT_SHOWN)
    page.evaluate("VIPTVUI.player.engine.video.currentTime = 455")  # 145 s left
    wait_for(UPNEXT_SHOWN, 4000)
    native_key(461, 200); native_key(461, 200); native_key(461, 400)
    page.evaluate("VIPTVStore.savePreferences({ upNext: 90 })")
    ok('Settings › Up next: 60/90/120/150 s; with 150 s the card appears 150 s before the end, not before')

    # ---------- WATCHED next to the duration (episodes and films) ----------
    page.evaluate("VIPTVUI.go('series-detail', { item: { series_id: 300, name: 'Show', category_id: '20' } })")
    wait_for("document.querySelectorAll('#episodeList .ep-card').length === 2")
    assert page.query_selector('#episodeList .watched') is None
    page.evaluate("document.querySelector('#episodeList [data-ei=\"1\"]').focus()")
    key('Enter', 600)
    if page.query_selector('.vp-dialog'): page.evaluate("document.querySelector('.vp-dialog .btn-primary').click()")
    wait_for("VIPTVUI.player.engine && VIPTVUI.player.engine.state === 'playing'", 8000)
    page.evaluate("VIPTVUI.player.engine.video.currentTime = 585"); page.wait_for_timeout(600)  # watched to the credits
    native_key(461, 200); native_key(461, 200); native_key(461, 400)
    page.evaluate("VIPTVUI.go('series-detail', { item: { series_id: 300, name: 'Show', category_id: '20' } })")
    wait_for("document.querySelectorAll('#episodeList .ep-card').length === 2")
    page.evaluate("document.querySelector('#episodeList [data-ei=\"0\"]').focus()"); page.wait_for_timeout(200)
    w = page.evaluate("(function(){var c=document.querySelectorAll('#episodeList .ep-card'); var m=c[1].querySelector('.watched'); return [!!c[0].querySelector('.watched'), m && m.innerText, m && getComputedStyle(m).color, m && m.previousElementSibling && m.previousElementSibling.textContent];})()")
    assert w[0] is False and w[1] == 'WATCHED' and w[2] == 'rgb(46, 194, 126)', w
    page.evaluate("void VIPTVApp.play({stream_id:3, name:'Film 03', container_extension:'mkv', category_id:'10'}, 'movies', {fromStart:true})")
    wait_for("VIPTVUI.player.engine && VIPTVUI.player.engine.state === 'playing'", 8000)
    page.evaluate("VIPTVUI.player.engine.video.currentTime = 585"); page.wait_for_timeout(600)
    native_key(461, 200); native_key(461, 200); native_key(461, 400)
    page.evaluate("VIPTVUI.go('movies')")
    wait_for("document.querySelectorAll('#catList [data-ci]').length >= 2")
    page.evaluate("(function(){var c=[].filter.call(document.querySelectorAll('#catList [data-ci]'),function(e){return e.textContent.trim().indexOf('Film')===0;})[0]; c.focus();})()")
    key('Enter', 600)
    wait_for("document.querySelectorAll('#grid [data-i], .poster[data-i]').length >= 3")
    page.evaluate("(function(){var p=[].filter.call(document.querySelectorAll('.poster[data-i]'),function(e){return e.textContent.indexOf('Film 03')>=0;})[0]; p.focus();})()")
    key('Enter', 400)
    wait_for("document.getElementById('detailDuration') && /01:52:00/.test(document.getElementById('detailDuration').textContent)", 6000)
    d = page.evaluate("(function(){var m=document.querySelector('.detail-meta .watched'); return [m && m.innerText, m && m.previousElementSibling && m.previousElementSibling.id];})()")
    assert d == ['WATCHED', 'detailDuration'], d
    native_key(461, 300)
    ok('WATCHED in green next to the duration: episodes watched to the end in the series page, films in their detail')

    assert not errors, errors
    ok('No JavaScript errors')
    browser.close()

print('TOTAL %d Android bridge checks passed' % passed)
