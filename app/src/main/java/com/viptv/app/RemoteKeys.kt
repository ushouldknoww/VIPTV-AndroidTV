package com.viptv.app

import android.view.KeyEvent

/**
 * Remote keys that the WebView does not deliver to the page by itself, translated to the key codes
 * the interface uses (assets/js/core.js, Core.KEY). Arrows, OK and digits are not listed: the
 * WebView passes them to the page as normal keys (37–40, 13, 48–57), which also keeps the caret
 * working in text fields.
 */
object RemoteKeys {
    const val BACK = 461

    fun toWeb(keyCode: Int): Int = when (keyCode) {
        KeyEvent.KEYCODE_BACK -> BACK
        KeyEvent.KEYCODE_PROG_RED -> 403
        KeyEvent.KEYCODE_PROG_GREEN -> 404
        KeyEvent.KEYCODE_PROG_YELLOW -> 405
        KeyEvent.KEYCODE_PROG_BLUE -> 406
        KeyEvent.KEYCODE_MEDIA_PLAY -> 415
        KeyEvent.KEYCODE_MEDIA_PAUSE -> 19
        KeyEvent.KEYCODE_MEDIA_PLAY_PAUSE -> 10252
        KeyEvent.KEYCODE_MEDIA_STOP -> 413
        KeyEvent.KEYCODE_MEDIA_REWIND -> 412
        KeyEvent.KEYCODE_MEDIA_FAST_FORWARD -> 417
        // Many Android TV remotes have no CH± keys: Next/Previous do the same job
        // (next/previous page in lists, next/previous channel in the player).
        KeyEvent.KEYCODE_CHANNEL_UP, KeyEvent.KEYCODE_PAGE_UP, KeyEvent.KEYCODE_MEDIA_NEXT -> 33
        KeyEvent.KEYCODE_CHANNEL_DOWN, KeyEvent.KEYCODE_PAGE_DOWN, KeyEvent.KEYCODE_MEDIA_PREVIOUS -> 34
        KeyEvent.KEYCODE_INFO -> 457
        else -> 0
    }
}
