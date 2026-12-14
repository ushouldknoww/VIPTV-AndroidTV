package com.viptv.app

import android.util.Log
import android.webkit.JavascriptInterface

/**
 * window.VIPTVAndroid in the page (see src/main/assets/js/platform.js).
 * Methods run on the WebView's JavaBridge thread: anything that touches views or the player is
 * posted to the main thread, in call order.
 */
class Bridge(private val activity: MainActivity, private val video: VideoController) {

    private fun ui(block: () -> Unit) {
        activity.runOnUiThread {
            try {
                block()
            } catch (e: Exception) {
                Log.w(TAG, "Bridge call failed", e)
            }
        }
    }

    @JavascriptInterface
    fun exit() {
        ui { activity.finish() }
    }

    /** A text field gained (true) or lost (false) the focus: OK on the remote then opens the keyboard. */
    @JavascriptInterface
    fun fieldFocus(focused: Boolean) {
        activity.fieldFocused = focused
    }

    /** Done on the on-screen keyboard: it closes, the field keeps the focus. */
    @JavascriptInterface
    fun hideKeyboard() {
        ui { activity.hideKeyboard() }
    }

    @JavascriptInterface
    fun playerLoad(id: Int, json: String) {
        ui { video.load(id, json) }
    }

    @JavascriptInterface
    fun playerPlay(id: Int) {
        ui { video.play(id) }
    }

    @JavascriptInterface
    fun playerPause(id: Int) {
        ui { video.pause(id) }
    }

    @JavascriptInterface
    fun playerSeek(id: Int, positionMs: Double) {
        ui { video.seek(id, positionMs.toLong()) }
    }

    @JavascriptInterface
    fun playerMute(id: Int, muted: Boolean) {
        ui { video.mute(id, muted) }
    }

    @JavascriptInterface
    fun playerLayout(id: Int, json: String) {
        ui { video.layout(id, json) }
    }

    /** type "audio" or "text"; group/index from the track list, -1 to turn subtitles off. */
    @JavascriptInterface
    fun playerSelectTrack(id: Int, type: String, group: Int, index: Int) {
        ui { video.selectTrack(id, type, group, index) }
    }

    @JavascriptInterface
    fun playerAddSubtitle(id: Int, vtt: String, label: String) {
        ui { video.addSubtitle(id, vtt, label) }
    }

    @JavascriptInterface
    fun playerStop(id: Int) {
        ui { video.stop(id) }
    }

    companion object {
        private const val TAG = "VIPTV"
    }
}
