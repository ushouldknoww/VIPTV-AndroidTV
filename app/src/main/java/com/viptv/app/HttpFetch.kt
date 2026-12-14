package com.viptv.app

import java.io.ByteArrayInputStream
import java.io.FilterInputStream
import java.io.IOException
import java.io.InputStream
import java.net.HttpURLConnection
import java.net.SocketTimeoutException
import java.net.URL
import java.util.zip.GZIPInputStream
import java.util.zip.InflaterInputStream

/**
 * One GET request made by the app instead of the WebView (see NetProxy), with the redirects
 * followed here. Plain JVM code (no Android classes), so it can be tested on its own.
 */
class HttpFetch(private val userAgent: String) {

    class Result(
        val status: Int,
        val reason: String,
        val mimeType: String,
        val charset: String?,
        val headers: Map<String, String>,
        val body: InputStream
    )

    fun get(url: String, requestHeaders: Map<String, String>): Result {
        var current = URL(url)
        var redirects = 0
        while (true) {
            val c = current.openConnection() as HttpURLConnection
            c.instanceFollowRedirects = false
            c.connectTimeout = CONNECT_TIMEOUT_MS
            c.readTimeout = READ_TIMEOUT_MS
            c.useCaches = false
            for ((k, v) in requestHeaders) if (forward(k)) c.setRequestProperty(k, v)
            c.setRequestProperty("User-Agent", userAgent)
            // Asked explicitly and always unpacked here: with it set, the connection never unzips
            // by itself, so the body is never decoded twice or passed on still compressed.
            c.setRequestProperty("Accept-Encoding", "gzip")
            val code = try {
                c.responseCode
            } catch (e: SocketTimeoutException) {
                c.disconnect()
                return failure("timeout")
            } catch (e: IOException) {
                c.disconnect()
                return failure("network")
            }
            if (code in 300..399) {
                val location = c.getHeaderField("Location")
                c.disconnect()
                if (location.isNullOrEmpty() || ++redirects > MAX_REDIRECTS) return failure("network")
                current = URL(current, location)
                if (current.protocol != "http" && current.protocol != "https") return failure("network")
                continue
            }
            // WebResourceResponse accepts only 100–299 and 400–599.
            if (code !in 200..299 && code !in 400..599) {
                c.disconnect()
                return failure("network")
            }
            val raw: InputStream = (if (code >= 400) c.errorStream else c.inputStream) ?: ByteArrayInputStream(ByteArray(0))
            val encoding = c.getHeaderField("Content-Encoding")?.trim()?.lowercase()
            val body: InputStream = try {
                when (encoding) {
                    "gzip", "x-gzip" -> GZIPInputStream(raw)
                    "deflate" -> InflaterInputStream(raw)
                    else -> raw
                }
            } catch (e: IOException) {
                ByteArrayInputStream(ByteArray(0)) // compressed header announced but no body
            }
            val type = c.contentType ?: "application/octet-stream"
            val mime = type.substringBefore(';').trim().ifEmpty { "application/octet-stream" }
            val charset = CHARSET.find(type)?.groupValues?.get(1)?.trim()
            val decoded = encoding != null && encoding != "identity"
            val headers = LinkedHashMap<String, String>()
            for ((k, v) in c.headerFields) {
                if (k == null || v.isNullOrEmpty()) continue
                if (k.equals("Content-Encoding", true) || k.equals("Set-Cookie", true) || k.startsWith("Access-Control-", true)) continue
                // The connection may have unzipped the body: the original length no longer applies.
                if (decoded && k.equals("Content-Length", true)) continue
                headers[k] = v.joinToString(", ")
            }
            headers.putAll(corsHeaders())
            headers[FINAL_URL_HEADER] = current.toString()
            val reason = c.responseMessage?.takeIf { it.isNotBlank() } ?: if (code < 400) "OK" else "Error"
            return Result(code, reason, mime, charset, headers, Body(body, c))
        }
    }

    /** A request that could not be made: the page reads X-VIPTV-Error and reports a network error. */
    fun failure(kind: String): Result {
        val headers = LinkedHashMap(corsHeaders())
        headers[ERROR_HEADER] = kind
        return Result(502, "Bad Gateway", "text/plain", "utf-8", headers, ByteArrayInputStream(ByteArray(0)))
    }

    private fun forward(name: String): Boolean {
        val n = name.lowercase()
        return n !in DROPPED && !n.startsWith("sec-") && !n.startsWith("access-control-")
    }

    /** Closing the body (request finished or cancelled by the page) also closes the connection. */
    private class Body(input: InputStream, private val connection: HttpURLConnection) : FilterInputStream(input) {
        override fun close() {
            try {
                super.close()
            } finally {
                connection.disconnect()
            }
        }
    }

    companion object {
        const val FINAL_URL_HEADER = "X-VIPTV-URL"
        const val ERROR_HEADER = "X-VIPTV-Error"
        private const val CONNECT_TIMEOUT_MS = 15_000
        private const val READ_TIMEOUT_MS = 30_000
        private const val MAX_REDIRECTS = 8
        private val CHARSET = Regex("charset=\"?([^;\"]+)", RegexOption.IGNORE_CASE)
        private val DROPPED = setOf(
            "user-agent", "origin", "referer", "host", "connection", "accept-encoding", "content-length",
            "cookie", "if-none-match", "if-modified-since", "range"
        )

        fun corsHeaders(): Map<String, String> = mapOf(
            "Access-Control-Allow-Origin" to "*",
            "Access-Control-Expose-Headers" to "Content-Length, $FINAL_URL_HEADER, $ERROR_HEADER"
        )
    }
}
