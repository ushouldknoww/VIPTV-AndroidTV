package com.viptv.app

import android.annotation.SuppressLint
import android.app.Activity
import android.content.Context
import android.graphics.Color
import android.net.Uri
import android.os.Bundle
import android.util.Log
import android.view.KeyEvent
import android.view.SurfaceView
import android.view.WindowManager
import android.view.inputmethod.InputMethodManager
import android.webkit.ConsoleMessage
import android.webkit.WebChromeClient
import android.webkit.WebResourceRequest
import android.webkit.WebSettings
import android.webkit.WebView
import android.webkit.WebViewClient
import android.webkit.WebResourceResponse
import androidx.annotation.OptIn
import androidx.media3.common.util.UnstableApi
import androidx.media3.ui.PlayerView

/**
 * VIPTV for Android TV: a full-screen WebView with the interface (src/main/assets, loaded from
 * file:///android_asset/index.html) plus a native ExoPlayer for the video (VideoController).
 */
@OptIn(markerClass = [UnstableApi::class])
class MainActivity : Activity() {

    private lateinit var webView: WebView
    private lateinit var video: VideoController

    /** Set from the JavaBridge thread (Bridge.fieldFocus), read on the main thread. */
    @Volatile
    var fieldFocused = false

    private var okLongPress = false

    @SuppressLint("SetJavaScriptEnabled", "JavascriptInterface")
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContentView(R.layout.activity_main)

        val fullView: PlayerView = findViewById(R.id.video_full)
        val previewView: PlayerView = findViewById(R.id.video_preview)
        // The preview is drawn over the WebView: this must be set before the window is attached.
        (previewView.videoSurfaceView as? SurfaceView)?.setZOrderMediaOverlay(true)

        webView = findViewById(R.id.web)
        // Transparent, so the full-screen video under it shows where the page is transparent.
        webView.setBackgroundColor(Color.TRANSPARENT)
        val s = webView.settings
        s.javaScriptEnabled = true
        s.domStorageEnabled = true // localStorage (state, settings)
        s.mediaPlaybackRequiresUserGesture = false
        s.mixedContentMode = WebSettings.MIXED_CONTENT_ALWAYS_ALLOW
        s.allowFileAccess = true
        // Local page with file access. The data requests to the providers go through NetProxy
        // (see shouldInterceptRequest below), which removes the CORS limits.
        @Suppress("DEPRECATION")
        s.allowFileAccessFromFileURLs = true
        @Suppress("DEPRECATION")
        s.allowUniversalAccessFromFileURLs = true
        // The layout is 1920×1080 scaled by js/boot.js to the window: no viewport zoom, no font scaling.
        s.useWideViewPort = false
        s.loadWithOverviewMode = false
        s.setSupportZoom(false)
        s.builtInZoomControls = false
        s.displayZoomControls = false
        s.textZoom = 100
        s.setSupportMultipleWindows(false)
        s.javaScriptCanOpenWindowsAutomatically = false

        video = VideoController(this, fullView, previewView, s.userAgentString) { js -> runJs(js) }
        val net = NetProxy(s.userAgentString)
        webView.addJavascriptInterface(Bridge(this, video), "VIPTVAndroid")

        webView.webViewClient = object : WebViewClient() {
            // The app never navigates: links to other pages are not opened.
            override fun shouldOverrideUrlLoading(view: WebView, request: WebResourceRequest): Boolean =
                !isAppPage(request.url)

            // Data requests to the providers go through the app (no CORS limits, see NetProxy).
            override fun shouldInterceptRequest(view: WebView, request: WebResourceRequest): WebResourceResponse? =
                net.intercept(request)
        }
        webView.webChromeClient = object : WebChromeClient() {
            override fun onConsoleMessage(message: ConsoleMessage): Boolean {
                if (BuildConfig.DEBUG) Log.d(TAG, "${message.message()} (${message.sourceId()}:${message.lineNumber()})")
                return true
            }
        }
        if (BuildConfig.DEBUG) WebView.setWebContentsDebuggingEnabled(true)

        webView.requestFocus()
        webView.loadUrl(APP_URL)
    }

    private fun isAppPage(uri: Uri): Boolean = uri.toString().startsWith("file:///android_asset/")

    fun runJs(js: String) {
        webView.evaluateJavascript(js, null)
    }

    fun keepScreenOn(on: Boolean) {
        if (on) window.addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
        else window.clearFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
    }

    private fun showKeyboard() {
        webView.requestFocus()
        val imm = getSystemService(Context.INPUT_METHOD_SERVICE) as InputMethodManager
        imm.showSoftInput(webView, 0)
    }

    fun hideKeyboard() {
        val imm = getSystemService(Context.INPUT_METHOD_SERVICE) as InputMethodManager
        imm.hideSoftInputFromWindow(webView.windowToken, 0)
    }

    override fun dispatchKeyEvent(event: KeyEvent): Boolean {
        val code = event.keyCode
        // OK on a text field opens the on-screen keyboard. Many remotes declare themselves as full
        // keyboards, so OK is recognised by its key code alone. The on-screen keyboard's own
        // Done key reaches the page directly, not through here.
        val ok = code == KeyEvent.KEYCODE_DPAD_CENTER || code == KeyEvent.KEYCODE_ENTER || code == KeyEvent.KEYCODE_NUMPAD_ENTER
        if (ok) {
            if (fieldFocused) {
                if (event.action == KeyEvent.ACTION_UP) showKeyboard()
                return true
            }
            // OK held down opens the colour keys as a menu (most Android TV remotes have none).
            // A short press is passed to the page on release, as a real key, so buttons still click.
            when (event.action) {
                KeyEvent.ACTION_DOWN -> if (event.repeatCount == 0) {
                    okLongPress = false
                } else if (!okLongPress && event.eventTime - event.downTime >= LONG_PRESS_MS) {
                    okLongPress = true
                    runJs("window.VIPTVPlatform&&VIPTVPlatform.colorMenu&&VIPTVPlatform.colorMenu()")
                }
                KeyEvent.ACTION_UP -> if (!okLongPress && !event.isCanceled) {
                    webView.dispatchKeyEvent(KeyEvent(event.downTime, event.eventTime, KeyEvent.ACTION_DOWN, code, 0, event.metaState))
                    webView.dispatchKeyEvent(KeyEvent(event.downTime, event.eventTime, KeyEvent.ACTION_UP, code, 0, event.metaState))
                }
            }
            return true
        }
        val web = RemoteKeys.toWeb(code)
        if (web != 0) {
            if (event.action == KeyEvent.ACTION_DOWN) sendKey(web)
            return true
        }
        return super.dispatchKeyEvent(event)
    }

    private fun sendKey(webCode: Int) {
        webView.evaluateJavascript("window.VIPTVPlatform?VIPTVPlatform.key($webCode):'none'") { result ->
            // The page did not start (no platform layer): BACK still closes the app.
            if (webCode == RemoteKeys.BACK && result != "\"ok\"") finish()
        }
    }

    override fun onStart() {
        super.onStart()
        webView.onResume()
    }

    override fun onStop() {
        // In the background the video stops; the page (visibilitychange) closes the stream.
        video.pauseForBackground()
        webView.onPause()
        super.onStop()
    }

    override fun onDestroy() {
        video.release()
        webView.removeJavascriptInterface("VIPTVAndroid")
        webView.destroy()
        super.onDestroy()
    }

    companion object {
        private const val TAG = "VIPTV"
        private const val APP_URL = "file:///android_asset/index.html"
        private const val LONG_PRESS_MS = 600L
    }
}
