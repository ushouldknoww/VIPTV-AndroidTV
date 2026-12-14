# Methods called from JavaScript through addJavascriptInterface must keep their names.
-keepclassmembers class com.viptv.app.Bridge {
    @android.webkit.JavascriptInterface <methods>;
}
-keepattributes JavascriptInterface
