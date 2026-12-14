package com.viptv.app

import android.webkit.WebResourceRequest
import android.webkit.WebResourceResponse

/**
 * The page's data requests (XMLHttpRequest and fetch: Xtream API, M3U playlists, XMLTV guides,
 * weather, subtitles) are made by the app and handed back to the WebView with CORS headers.
 * Many IPTV panels send no CORS headers, and a page in an Android WebView is subject to CORS:
 * without this the playlist would not load.
 * Images, the page's own files and every non-GET request are left to the WebView.
 */
class NetProxy(userAgent: String) {

    private val http = HttpFetch(userAgent)

    /** Called by WebViewClient.shouldInterceptRequest, on a WebView background thread. */
    fun intercept(request: WebResourceRequest): WebResourceResponse? {
        val url = request.url?.toString() ?: return null
        if (!url.startsWith("http://", true) && !url.startsWith("https://", true)) return null
        if (request.isForMainFrame || !request.method.equals("GET", true)) return null
        val headers = request.requestHeaders ?: emptyMap()
        val accept = headers.entries.firstOrNull { it.key.equals("Accept", true) }?.value.orEmpty().lowercase()
        // Images, style sheets and media do not need CORS: the WebView loads them itself.
        if (accept.startsWith("image/") || accept.startsWith("text/css") || accept.startsWith("video/") || accept.startsWith("audio/")) return null
        val r = try {
            http.get(url, headers)
        } catch (e: Exception) {
            http.failure("network")
        }
        return WebResourceResponse(r.mimeType, r.charset, r.status, r.reason, r.headers, r.body)
    }
}
