package studio.samuelcircuit.betty_control

import android.app.Activity
import android.content.Intent
import io.flutter.embedding.android.FlutterActivity
import io.flutter.embedding.engine.FlutterEngine
import io.flutter.plugin.common.MethodChannel

class MainActivity : FlutterActivity() {
    private var pending: Pair<ByteArray, MethodChannel.Result>? = null
    private val exportCode = 4102

    override fun configureFlutterEngine(flutterEngine: FlutterEngine) {
        super.configureFlutterEngine(flutterEngine)
        MethodChannel(flutterEngine.dartExecutor.binaryMessenger, "studio.samuelcircuit.betty/session")
            .setMethodCallHandler { call, result ->
                if (call.method != "save") {
                    result.notImplemented()
                    return@setMethodCallHandler
                }
                val name = call.argument<String>("name")
                val bytes = call.argument<String>("text")?.toByteArray(Charsets.UTF_8)
                if (pending != null || name == null || bytes == null || bytes.size > 524288 ||
                    !Regex("[a-zA-Z0-9 _-]{1,48}[.]betty[.]json").matches(name)) {
                    result.error("invalid", "Invalid or busy export", null)
                    return@setMethodCallHandler
                }
                pending = Pair(bytes, result)
                val intent = Intent(Intent.ACTION_CREATE_DOCUMENT).apply {
                    addCategory(Intent.CATEGORY_OPENABLE)
                    type = "application/json"
                    putExtra(Intent.EXTRA_TITLE, name)
                }
                try {
                    startActivityForResult(intent, exportCode)
                } catch (error: Exception) {
                    pending = null
                    result.error("picker", "File picker unavailable", null)
                }
            }
    }

    override fun onActivityResult(requestCode: Int, resultCode: Int, data: Intent?) {
        super.onActivityResult(requestCode, resultCode, data)
        if (requestCode != exportCode) return
        val (bytes, reply) = pending ?: return
        pending = null
        val uri = data?.data
        if (resultCode != Activity.RESULT_OK || uri == null) {
            reply.success(false)
            return
        }
        Thread {
            try {
                require(uri.scheme == "content")
                requireNotNull(contentResolver.openOutputStream(uri, "wt")).use { it.write(bytes) }
                runOnUiThread { reply.success(true) }
            } catch (error: Exception) {
                runOnUiThread { reply.error("write", "Could not save session", null) }
            }
        }.start()
    }
}
