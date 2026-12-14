package com.viptv.app

import android.net.Uri
import android.os.Handler
import android.os.Looper
import android.util.Log
import android.view.Gravity
import android.view.View
import android.widget.FrameLayout
import androidx.annotation.OptIn
import androidx.media3.common.AudioAttributes
import androidx.media3.common.C
import androidx.media3.common.Format
import androidx.media3.common.MediaItem
import androidx.media3.common.MimeTypes
import androidx.media3.common.PlaybackException
import androidx.media3.common.Player
import androidx.media3.common.TrackSelectionOverride
import androidx.media3.common.Tracks
import androidx.media3.common.VideoSize
import androidx.media3.common.util.UnstableApi
import androidx.media3.datasource.DefaultDataSource
import androidx.media3.datasource.DefaultHttpDataSource
import androidx.media3.exoplayer.DefaultLoadControl
import androidx.media3.exoplayer.DefaultRenderersFactory
import androidx.media3.exoplayer.ExoPlayer
import androidx.media3.exoplayer.mediacodec.MediaCodecSelector
import androidx.media3.exoplayer.mediacodec.MediaCodecUtil
import androidx.media3.exoplayer.source.DefaultMediaSourceFactory
import androidx.media3.exoplayer.upstream.DefaultBandwidthMeter
import androidx.media3.extractor.DefaultExtractorsFactory
import androidx.media3.extractor.ts.DefaultTsPayloadReaderFactory
import androidx.media3.ui.AspectRatioFrameLayout
import androidx.media3.ui.PlayerView
import org.json.JSONArray
import org.json.JSONObject
import java.io.File

/**
 * The single native video player, driven by the page's NativeVideo elements (js/platform.js).
 *
 * Each NativeVideo has a session id; commands for a session other than the current one are
 * ignored, and events carry the session id, so a late event never reaches a newer element.
 * The picture goes to one of two views: [fullView] under the WebView (full screen, the page is
 * transparent) or [previewView] over it (the Live TV preview box). Moving from one to the other
 * keeps the stream running (the full player takes over the preview without reconnecting).
 */
@OptIn(markerClass = [UnstableApi::class])
class VideoController(
    private val activity: MainActivity,
    private val fullView: PlayerView,
    private val previewView: PlayerView,
    userAgent: String,
    private val emitJs: (String) -> Unit
) : Player.Listener {

    private enum class Target { NONE, FULL, PREVIEW }

    private val handler = Handler(Looper.getMainLooper())
    private val player: ExoPlayer
    private var session = 0
    private var target = Target.NONE
    private var ready = false
    private var url = ""
    private var mime: String? = null
    private val subtitles = ArrayList<MediaItem.SubtitleConfiguration>()
    private var subtitleSeq = 0
    private var codecs = ""
    private var unsupportedAudio = ""
    private var trackVideo: Format? = null
    private var decoderLimit = ""
    private var previewBox = IntArray(4)

    private val ticker = object : Runnable {
        override fun run() {
            if (session == 0) return
            emitTime("time")
            handler.postDelayed(this, TICK_MS)
        }
    }

    init {
        // Same User-Agent as the page's requests: some panels tie the session to it.
        val http = DefaultHttpDataSource.Factory()
            .setUserAgent(userAgent)
            .setAllowCrossProtocolRedirects(true)
            .setConnectTimeoutMs(15_000)
            .setReadTimeoutMs(20_000)
        val dataSources = DefaultDataSource.Factory(activity, http) // also file:// for added subtitles
        // Live MPEG-TS from IPTV panels: start on the first keyframe even if not IDR, and find H.264
        // frames in streams without access unit delimiters.
        val extractors = DefaultExtractorsFactory()
            .setTsExtractorFlags(DefaultTsPayloadReaderFactory.FLAG_ALLOW_NON_IDR_KEYFRAMES or DefaultTsPayloadReaderFactory.FLAG_DETECT_ACCESS_UNITS)
            .setConstantBitrateSeekingEnabled(true)
        // Time thresholds win over the byte limit, so 4K films at high bitrate still buffer enough
        // seconds before starting and after a stall.
        val loadControl = DefaultLoadControl.Builder()
            .setBufferDurationsMs(20_000, 60_000, 2_500, 5_000)
            .setPrioritizeTimeOverSizeThresholds(true)
            .build()
        val renderers = DefaultRenderersFactory(activity).setEnableDecoderFallback(true).setMediaCodecSelector(DOLBY_VISION_FALLBACK)
        // HLS with several qualities: Media3 starts from a cautious estimate of the connection (about
        // 1-3 Mbit/s), so the first minutes came in the lowest quality. Starting from 15 Mbit/s picks
        // the HD/4K version at once; on a slower line the player still steps down after a few seconds.
        val bandwidth = DefaultBandwidthMeter.Builder(activity).setInitialBitrateEstimate(15_000_000L).build()
        player = ExoPlayer.Builder(activity, renderers)
            .setMediaSourceFactory(DefaultMediaSourceFactory(dataSources, extractors))
            .setLoadControl(loadControl)
            .setBandwidthMeter(bandwidth)
            .setAudioAttributes(
                AudioAttributes.Builder().setUsage(C.USAGE_MEDIA).setContentType(C.AUDIO_CONTENT_TYPE_MOVIE).build(),
                true
            )
            .setHandleAudioBecomingNoisy(true)
            .build()
        player.addListener(this)
        for (v in arrayOf(fullView, previewView)) {
            v.useController = false
            v.isFocusable = false
            v.setKeepContentOnPlayerReset(false)
        }
        previewView.subtitleView?.visibility = View.GONE
    }

    // ---------- Commands from the page ----------

    fun load(id: Int, json: String) {
        val o = JSONObject(json)
        val src = o.optString("url")
        if (src.isEmpty()) return
        session = id
        ready = false
        codecs = ""
        unsupportedAudio = ""
        trackVideo = null
        decoderLimit = ""
        url = src
        mime = mimeFor(src, o.optString("format"))
        clearSubtitles()
        player.volume = if (o.optBoolean("muted")) 0f else 1f
        player.trackSelectionParameters = player.trackSelectionParameters.buildUpon()
            .clearOverrides()
            .setTrackTypeDisabled(C.TRACK_TYPE_TEXT, false)
            .build()
        player.setMediaItem(mediaItem())
        player.playWhenReady = o.optBoolean("play", true)
        player.prepare()
        handler.removeCallbacks(ticker)
        handler.postDelayed(ticker, TICK_MS)
    }

    fun play(id: Int) {
        if (id == session) player.play()
    }

    fun pause(id: Int) {
        if (id == session) player.pause()
    }

    fun seek(id: Int, positionMs: Long) {
        if (id == session) player.seekTo(positionMs.coerceAtLeast(0))
    }

    fun mute(id: Int, muted: Boolean) {
        if (id == session) player.volume = if (muted) 0f else 1f
    }

    fun stop(id: Int) {
        if (id != session) return
        session = 0
        handler.removeCallbacks(ticker)
        player.stop()
        player.clearMediaItems()
        clearSubtitles()
        detach()
        activity.keepScreenOn(false)
    }

    /** Where the page's element is: {visible, full, x, y, w, h, vw, vh, fit} in CSS pixels. */
    fun layout(id: Int, json: String) {
        if (id != session) return
        val o = JSONObject(json)
        val visible = o.optBoolean("visible")
        val full = o.optBoolean("full")
        val mode = when (o.optString("fit")) {
            "cover" -> AspectRatioFrameLayout.RESIZE_MODE_ZOOM
            "fill" -> AspectRatioFrameLayout.RESIZE_MODE_FILL
            else -> AspectRatioFrameLayout.RESIZE_MODE_FIT
        }
        if (full) {
            attach(Target.FULL)
            fullView.resizeMode = mode
            return
        }
        // CSS pixels → device pixels of the WebView (it fills the screen from 0,0).
        val root = fullView.parent as View
        val scale = root.width / o.optDouble("vw", 1.0).coerceAtLeast(1.0)
        val box = intArrayOf(
            Math.round(o.optDouble("x") * scale).toInt(),
            Math.round(o.optDouble("y") * scale).toInt(),
            Math.round(o.optDouble("w") * scale).toInt().coerceAtLeast(1),
            Math.round(o.optDouble("h") * scale).toInt().coerceAtLeast(1)
        )
        if (!box.contentEquals(previewBox)) {
            previewBox = box
            val lp = FrameLayout.LayoutParams(box[2], box[3])
            lp.gravity = Gravity.TOP or Gravity.START
            lp.leftMargin = box[0]
            lp.topMargin = box[1]
            previewView.layoutParams = lp
        }
        previewView.resizeMode = mode
        attach(Target.PREVIEW)
        previewView.visibility = if (visible) View.VISIBLE else View.INVISIBLE
    }

    fun selectTrack(id: Int, type: String, group: Int, index: Int) {
        if (id != session) return
        val trackType = if (type == "audio") C.TRACK_TYPE_AUDIO else C.TRACK_TYPE_TEXT
        val b = player.trackSelectionParameters.buildUpon()
        val g = player.currentTracks.groups.getOrNull(group)
        if (g == null || index < 0 || index >= g.length) {
            if (trackType == C.TRACK_TYPE_TEXT) b.clearOverridesOfType(C.TRACK_TYPE_TEXT).setTrackTypeDisabled(C.TRACK_TYPE_TEXT, true)
        } else {
            b.setTrackTypeDisabled(trackType, false).setOverrideForType(TrackSelectionOverride(g.mediaTrackGroup, index))
        }
        player.trackSelectionParameters = b.build()
    }

    /** External subtitles (WebVTT): added to the media item, which restarts at the same position. */
    fun addSubtitle(id: Int, vtt: String, label: String) {
        if (id != session) return
        val file = File(activity.cacheDir, "subtitles-${++subtitleSeq}.vtt")
        file.writeText(vtt)
        subtitles.add(
            MediaItem.SubtitleConfiguration.Builder(Uri.fromFile(file))
                .setMimeType(MimeTypes.TEXT_VTT)
                .setLabel(label)
                .setSelectionFlags(C.SELECTION_FLAG_DEFAULT)
                .build()
        )
        val position = player.currentPosition
        player.trackSelectionParameters = player.trackSelectionParameters.buildUpon()
            .clearOverridesOfType(C.TRACK_TYPE_TEXT)
            .setTrackTypeDisabled(C.TRACK_TYPE_TEXT, false)
            .build()
        player.setMediaItem(mediaItem(), position)
        player.prepare()
    }

    // ---------- Activity lifecycle ----------

    fun pauseForBackground() {
        if (session != 0) player.pause()
    }

    fun release() {
        handler.removeCallbacksAndMessages(null)
        session = 0
        detach()
        player.removeListener(this)
        player.release()
        clearSubtitles()
    }

    // ---------- Views ----------

    private fun viewOf(t: Target): PlayerView? = when (t) {
        Target.FULL -> fullView
        Target.PREVIEW -> previewView
        Target.NONE -> null
    }

    private fun attach(t: Target) {
        if (t == target) return
        val old = viewOf(target)
        val next = viewOf(t)
        next?.visibility = View.VISIBLE
        // Moves the video output to the other surface without stopping the stream.
        PlayerView.switchTargetView(player, old, next)
        old?.visibility = View.GONE
        target = t
    }

    private fun detach() {
        val old = viewOf(target)
        if (old != null) {
            old.player = null
            old.visibility = View.GONE
        }
        target = Target.NONE
    }

    // ---------- Player events → page ----------

    override fun onPlaybackStateChanged(state: Int) {
        if (session == 0) return
        when (state) {
            Player.STATE_READY -> if (!ready) {
                ready = true
                updateCodecs()
                emitTime("meta")
            }
            Player.STATE_BUFFERING -> if (ready && player.playWhenReady) emit("waiting", null)
            Player.STATE_ENDED -> emit("ended", null)
            else -> Unit
        }
    }

    override fun onIsPlayingChanged(isPlaying: Boolean) {
        if (session == 0) return
        activity.keepScreenOn(isPlaying)
        if (isPlaying) emit("playing", null)
    }

    override fun onPlayWhenReadyChanged(playWhenReady: Boolean, reason: Int) {
        // Paused by the system (audio focus lost, headphones unplugged), not by the page.
        if (session != 0 && !playWhenReady && reason != Player.PLAY_WHEN_READY_CHANGE_REASON_USER_REQUEST) emit("paused", null)
    }

    override fun onPlayerError(error: PlaybackException) {
        if (session == 0) return
        // A live HLS stream that fell behind its window: back to the live edge.
        if (error.errorCode == PlaybackException.ERROR_CODE_BEHIND_LIVE_WINDOW) {
            player.seekToDefaultPosition()
            player.prepare()
            return
        }
        Log.w(TAG, "Playback error ${error.errorCodeName}", error)
        if (error.errorCode / 1000 == 4) {
            decoderLimit = limitFor(player.videoFormat ?: trackVideo)
            codecs = "" // sends the codec line again, with the limit
            updateCodecs()
        }
        // HTMLMediaElement codes: 2 network, 3 decode, 4 source not supported.
        val code = when (error.errorCode / 1000) {
            2 -> 2
            4 -> 3
            else -> 4
        }
        emit("error", JSONObject().put("code", code).put("msg", error.errorCodeName + (error.message?.let { ": $it" } ?: "")))
    }

    override fun onTracksChanged(tracks: Tracks) {
        if (session == 0) return
        val audio = JSONArray()
        val text = JSONArray()
        var unsupported = ""
        trackVideo = null
        tracks.groups.forEachIndexed { gi, group ->
            val type = group.type
            if (type == C.TRACK_TYPE_VIDEO && group.length > 0 && trackVideo == null) {
                trackVideo = group.getTrackFormat((0 until group.length).firstOrNull { group.isTrackSelected(it) } ?: 0)
            }
            if (type != C.TRACK_TYPE_AUDIO && type != C.TRACK_TYPE_TEXT) return@forEachIndexed
            for (i in 0 until group.length) {
                val f = group.getTrackFormat(i)
                if (!group.isTrackSupported(i)) {
                    if (type == C.TRACK_TYPE_AUDIO && unsupported.isEmpty()) unsupported = codecName(f.sampleMimeType)
                    continue
                }
                val o = JSONObject()
                    .put("g", gi)
                    .put("i", i)
                    .put("label", f.label ?: "")
                    .put("lang", f.language ?: "")
                    .put("on", group.isTrackSelected(i))
                if (type == C.TRACK_TYPE_AUDIO) audio.put(o) else text.put(o)
            }
        }
        unsupportedAudio = unsupported
        emit("tracks", JSONObject().put("audio", audio).put("text", text))
        updateCodecs()
        // Dolby Vision profile 5 has no H.265-compatible base layer: without a Dolby Vision decoder
        // the picture would come out green and purple, so it is reported as not decodable.
        val v = trackVideo
        if (v != null && v.sampleMimeType == MimeTypes.VIDEO_DOLBY_VISION && Regex("^dv(he|h1)\\.05").containsMatchIn(v.codecs ?: "") && decoders(MimeTypes.VIDEO_DOLBY_VISION).isEmpty()) {
            player.pause()
            decoderLimit = "dv5"
            codecs = ""
            updateCodecs()
            emit("error", JSONObject().put("code", 3).put("msg", "Dolby Vision profile 5 without a Dolby Vision decoder"))
        }
    }

    override fun onVideoSizeChanged(videoSize: VideoSize) {
        if (session != 0) updateCodecs()
    }

    // ---------- Helpers ----------

    private fun mediaItem(): MediaItem {
        val b = MediaItem.Builder().setUri(url).setSubtitleConfigurations(subtitles)
        mime?.let { b.setMimeType(it) }
        return b.build()
    }

    private fun clearSubtitles() {
        subtitles.clear()
        activity.cacheDir.listFiles()?.filter { it.name.startsWith("subtitles-") }?.forEach { it.delete() }
    }

    private fun emitTime(type: String) {
        val live = player.isCurrentMediaItemLive || player.duration == C.TIME_UNSET
        val size = player.videoSize
        val o = JSONObject()
            .put("t", player.currentPosition.coerceAtLeast(0) / 1000.0)
            .put("d", if (live) -1.0 else player.duration / 1000.0)
            .put("b", player.bufferedPosition.coerceAtLeast(0) / 1000.0)
            .put("w", size.width)
            .put("h", size.height)
        emit(type, o)
    }

    private fun updateCodecs() {
        val parts = ArrayList<String>()
        // The video format of the stream, also when its decoder failed to start (for the message).
        (player.videoFormat ?: trackVideo)?.let { f -> parts.add(codecName(f.sampleMimeType) + if (f.width > 0 && f.height > 0) " ${f.width}×${f.height}" else "") }
        val a: Format? = player.audioFormat
        when {
            a != null -> parts.add(codecName(a.sampleMimeType))
            unsupportedAudio.isNotEmpty() -> parts.add("$unsupportedAudio ✕") // audio this device cannot decode
        }
        val s = parts.joinToString(" · ")
        if (s != codecs) {
            codecs = s
            emit("codecs", JSONObject().put("s", s).put("limit", decoderLimit))
        }
    }

    /**
     * Why a video could not be decoded, for the message: "none" (no decoder for the format), the
     * largest standard size the device's hardware decoders reach when the video is bigger, or "".
     */
    private fun limitFor(f: Format?): String {
        val mime = f?.sampleMimeType ?: return ""
        if (!mime.startsWith("video/")) return ""
        val all = decoders(mime) + if (mime == MimeTypes.VIDEO_DOLBY_VISION) decoders(MimeTypes.VIDEO_H265) else emptyList()
        Log.w(TAG, "Decoders for $mime ${f.codecs ?: ""} ${f.width}x${f.height}: " + all.joinToString { it.name + if (it.hardwareAccelerated) " (hw)" else "" })
        if (all.isEmpty()) return "none"
        val hw = all.filter { it.hardwareAccelerated }.ifEmpty { all }
        val max = SIZES.firstOrNull { s -> hw.any { it.capabilities?.videoCapabilities?.isSizeSupported(s[0], s[1]) == true } } ?: return ""
        return if (f.width > max[0] || f.height > max[1]) "${max[0]}×${max[1]}" else ""
    }

    private fun emit(type: String, data: JSONObject?) {
        if (session == 0) return
        emitJs("window.VIPTVPlatform&&VIPTVPlatform._ev($session,'$type',${data ?: "null"})")
    }

    companion object {
        private const val TAG = "VIPTV"
        private const val TICK_MS = 250L
        private val SIZES = arrayOf(intArrayOf(3840, 2160), intArrayOf(2560, 1440), intArrayOf(1920, 1080), intArrayOf(1280, 720))

        private fun decoders(mime: String) =
            try { MediaCodecUtil.getDecoderInfos(mime, false, false) } catch (e: MediaCodecUtil.DecoderQueryException) { emptyList() }

        /**
         * Dolby Vision profiles 4, 7 and 8 carry an H.265 base layer (HDR10 or SDR) that any H.265
         * decoder plays. Media3 falls back to it only for profiles 4 and 8; profile 7 (UHD Blu-ray
         * remuxes) failed on TVs without a Dolby Vision decoder. The H.265 decoders are offered
         * after the Dolby Vision ones, so a TV with Dolby Vision still uses it.
         */
        private val DOLBY_VISION_FALLBACK = MediaCodecSelector { mime, secure, tunneling ->
            val list = MediaCodecUtil.getDecoderInfos(mime, secure, tunneling)
            if (mime == MimeTypes.VIDEO_DOLBY_VISION) list + MediaCodecUtil.getDecoderInfos(MimeTypes.VIDEO_H265, secure, tunneling) else list
        }

        private fun mimeFor(url: String, format: String): String? =
            if (format.equals("m3u8", true) || Regex("\\.m3u8?(?:[?#]|$)", RegexOption.IGNORE_CASE).containsMatchIn(url)) MimeTypes.APPLICATION_M3U8
            else null

        private fun codecName(mime: String?): String = when (mime) {
            MimeTypes.VIDEO_H264 -> "H.264"
            MimeTypes.VIDEO_H265 -> "H.265/HEVC"
            MimeTypes.VIDEO_AV1 -> "AV1"
            MimeTypes.VIDEO_VP9 -> "VP9"
            MimeTypes.VIDEO_MPEG2 -> "MPEG-2"
            MimeTypes.AUDIO_AAC -> "AAC"
            MimeTypes.AUDIO_AC3 -> "Dolby AC-3"
            MimeTypes.AUDIO_E_AC3, MimeTypes.AUDIO_E_AC3_JOC -> "Dolby E-AC-3"
            MimeTypes.AUDIO_AC4 -> "Dolby AC-4"
            MimeTypes.AUDIO_MPEG, MimeTypes.AUDIO_MPEG_L2 -> "MPEG audio"
            MimeTypes.AUDIO_OPUS -> "Opus"
            MimeTypes.AUDIO_DTS, MimeTypes.AUDIO_DTS_HD -> "DTS"
            else -> mime ?: "?"
        }
    }
}
