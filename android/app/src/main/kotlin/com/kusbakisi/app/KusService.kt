package com.kusbakisi.app

import android.accessibilityservice.AccessibilityService
import android.accessibilityservice.GestureDescription
import android.graphics.Path
import android.graphics.PixelFormat
import android.view.Gravity
import android.view.WindowManager
import android.widget.TextView
import android.view.accessibility.AccessibilityEvent
import kotlinx.coroutines.CompletableDeferred
import kotlinx.coroutines.withTimeoutOrNull

/** Ekrandaki öğelere dokunma, kaydırma, yazma ve genel tuşlar. Parola alanlarına ASLA yazmaz/okumaz. */
class KusService : AccessibilityService() {
    companion object {
        @Volatile private var current = java.lang.ref.WeakReference<KusService>(null)
        val instance: KusService? get() = current.get()
    }

    override fun onServiceConnected() { current = java.lang.ref.WeakReference(this) }
    override fun onAccessibilityEvent(event: AccessibilityEvent?) {}
    override fun onInterrupt() { (application as KusApp).stop() }
    override fun onUnbind(intent: android.content.Intent?): Boolean { clearReading(); if (instance === this) current.clear(); return super.onUnbind(intent) }
    override fun onDestroy() { clearReading(); if (instance === this) current.clear(); super.onDestroy() }

    fun global(name: String): Boolean = when (name) {
        "back" -> performGlobalAction(GLOBAL_ACTION_BACK)
        "home" -> performGlobalAction(GLOBAL_ACTION_HOME)
        "recents" -> performGlobalAction(GLOBAL_ACTION_RECENTS)
        "notifications" -> performGlobalAction(GLOBAL_ACTION_NOTIFICATIONS)
        "screenshot" -> android.os.Build.VERSION.SDK_INT >= 28 && performGlobalAction(GLOBAL_ACTION_TAKE_SCREENSHOT)
        else -> false
    }

    /** direction "up": parmak aşağıdan yukarı kayar (sayfa/video aşağı ilerler). */
    suspend fun swipe(direction: String): Boolean {
        val m = resources.displayMetrics
        val w = m.widthPixels.toFloat()
        val h = m.heightPixels.toFloat()
        val path = Path().apply {
            when (direction) {
                "left" -> { moveTo(.78f*w, .5f*h); lineTo(.22f*w, .5f*h) }
                "right" -> { moveTo(.22f*w, .5f*h); lineTo(.78f*w, .5f*h) }
                "up" -> { moveTo(.5f*w, .75f*h); lineTo(.5f*w, .25f*h) }
                "down" -> { moveTo(.5f*w, .25f*h); lineTo(.5f*w, .75f*h) }
                else -> return false
            }
        }
        val done = CompletableDeferred<Boolean>()
        val ok = dispatchGesture(
            GestureDescription.Builder().addStroke(GestureDescription.StrokeDescription(path, 0, 250)).build(),
            object : GestureResultCallback() {
                override fun onCompleted(g: GestureDescription?) { done.complete(true) }
                override fun onCancelled(g: GestureDescription?) { done.complete(false) }
            }, null)
        return ok && (withTimeoutOrNull(2000) { done.await() } ?: false)
    }

    // Erişilebilirlikte yalnızca görünür medya ilerleme çubuğunun oranı kullanılır.
    fun progress(): Float? {
        val root = rootInActiveWindow ?: return null
        val pkg = root.packageName?.toString() ?: return null
        for (id in listOf("progress", "seek_bar", "player_progress", "reel_progress_bar")) {
            val n = root.findAccessibilityNodeInfosByViewId("$pkg:id/$id").singleOrNull() ?: continue
            if (n.isPassword || !n.isVisibleToUser) continue
            val range = n.rangeInfo ?: continue
            if (range.max > range.min) return (range.current - range.min) / (range.max - range.min)
        }
        return null
    }

    internal val tree by lazy { LocalTree(this) }
    private var reading: TextView? = null

    fun clearReading() {
        reading?.let { view -> runCatching { getSystemService(WindowManager::class.java).removeView(view) } }
        reading = null
    }

    fun showLocal(text: String) {
        clearReading()
        val panel = TextView(this).apply {
            this.text = text
            textSize = 18f
            setTextColor(android.graphics.Color.WHITE)
            setBackgroundColor(0xF0202425.toInt())
            setPadding(32, 24, 32, 24)
            importantForAccessibility = android.view.View.IMPORTANT_FOR_ACCESSIBILITY_NO_HIDE_DESCENDANTS
        }
        val params = WindowManager.LayoutParams(-1, -2, WindowManager.LayoutParams.TYPE_ACCESSIBILITY_OVERLAY,
            WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE or WindowManager.LayoutParams.FLAG_NOT_TOUCHABLE or
                WindowManager.LayoutParams.FLAG_SECURE, PixelFormat.TRANSLUCENT).apply { gravity = Gravity.TOP }
        getSystemService(WindowManager::class.java).addView(panel, params)
        reading = panel
        (application as KusApp).speakLocal(text)
        panel.postDelayed({ if (reading === panel) clearReading() }, 15_000)
    }
}
