package com.kusbakisi.app

import android.accessibilityservice.AccessibilityService
import android.accessibilityservice.GestureDescription
import android.graphics.Path
import android.os.Bundle
import android.view.accessibility.AccessibilityEvent
import android.view.accessibility.AccessibilityNodeInfo
import com.kusbakisi.core.Text
import kotlinx.coroutines.CompletableDeferred
import kotlinx.coroutines.withTimeoutOrNull

/** Ekrandaki öğelere dokunma, kaydırma, yazma ve genel tuşlar. Parola alanlarına ASLA yazmaz/okumaz. */
class KusService : AccessibilityService() {
    companion object {
        @Volatile var instance: KusService? = null
    }

    override fun onServiceConnected() { instance = this }
    override fun onAccessibilityEvent(event: AccessibilityEvent?) {}
    override fun onInterrupt() {}
    override fun onUnbind(intent: android.content.Intent?): Boolean { instance = null; return super.onUnbind(intent) }
    override fun onDestroy() { instance = null; super.onDestroy() }

    fun global(name: String): Boolean = when (name) {
        "back" -> performGlobalAction(GLOBAL_ACTION_BACK)
        "home" -> performGlobalAction(GLOBAL_ACTION_HOME)
        "recents" -> performGlobalAction(GLOBAL_ACTION_RECENTS)
        "notifications" -> performGlobalAction(GLOBAL_ACTION_NOTIFICATIONS)
        "screenshot" -> performGlobalAction(GLOBAL_ACTION_TAKE_SCREENSHOT)
        else -> false
    }

    /** direction "up": parmak aşağıdan yukarı kayar (sayfa/video aşağı ilerler). */
    suspend fun swipe(direction: String): Boolean {
        val m = resources.displayMetrics
        val x = m.widthPixels / 2f
        val (from, to) = if (direction == "up") m.heightPixels * 0.75f to m.heightPixels * 0.25f
        else m.heightPixels * 0.25f to m.heightPixels * 0.75f
        val path = Path().apply { moveTo(x, from); lineTo(x, to) }
        val done = CompletableDeferred<Boolean>()
        val ok = dispatchGesture(
            GestureDescription.Builder().addStroke(GestureDescription.StrokeDescription(path, 0, 250)).build(),
            object : GestureResultCallback() {
                override fun onCompleted(g: GestureDescription?) { done.complete(true) }
                override fun onCancelled(g: GestureDescription?) { done.complete(false) }
            }, null)
        return ok && (withTimeoutOrNull(2000) { done.await() } ?: false)
    }

    private fun isPassword(n: AccessibilityNodeInfo) = n.isPassword

    private fun labelOf(n: AccessibilityNodeInfo): String =
        listOfNotNull(n.text?.toString(), n.contentDescription?.toString()).joinToString(" ")

    private fun visit(n: AccessibilityNodeInfo?, out: MutableList<AccessibilityNodeInfo>) {
        if (n == null || !n.isVisibleToUser) return
        out += n
        for (i in 0 until n.childCount) visit(n.getChild(i), out)
    }

    /** Yazısı (büyük/küçük harf ve Türkçe karakter farkı gözetmeden) eşleşen öğeye tıklar. */
    fun clickText(label: String): Boolean {
        val root = rootInActiveWindow ?: return false
        val all = mutableListOf<AccessibilityNodeInfo>()
        visit(root, all)
        val want = Text.fold(label)
        val candidates = all.filter { !isPassword(it) && labelOf(it).isNotBlank() }
        val node = candidates.firstOrNull { Text.fold(labelOf(it)) == want }
            ?: candidates.firstOrNull { Text.fold(labelOf(it)).contains(want) } ?: return false
        var cur: AccessibilityNodeInfo? = node
        while (cur != null && !cur.isClickable) cur = cur.parent
        return (cur ?: node).performAction(AccessibilityNodeInfo.ACTION_CLICK)
    }

    /** Ekrandaki görünür öğelerin yazıları (sırayla, tekrarsız, parola alanları hariç). Yerelde kalır. */
    fun screenTexts(): List<String> {
        val root = rootInActiveWindow ?: return emptyList()
        val all = mutableListOf<AccessibilityNodeInfo>()
        visit(root, all)
        val seen = LinkedHashSet<String>()
        for (n in all) {
            if (isPassword(n) || n.isEditable) continue
            val l = labelOf(n).trim()
            if (l.isNotEmpty() && l.length <= 80) seen += l
            if (seen.size >= 30) break
        }
        return seen.toList()
    }

    /** Odaktaki yazı alanının sonuna ekler. Parola alanı ise reddeder. */
    fun typeText(text: String): String? {
        val node = rootInActiveWindow?.findFocus(AccessibilityNodeInfo.FOCUS_INPUT) ?: return "Odakta yazı alanı yok"
        if (isPassword(node)) return "Parola alanına yazılmaz"
        val existing = if (node.isShowingHintText) "" else node.text?.toString().orEmpty()
        val args = Bundle().apply { putCharSequence(AccessibilityNodeInfo.ACTION_ARGUMENT_SET_TEXT_CHARSEQUENCE, existing + text) }
        return if (node.performAction(AccessibilityNodeInfo.ACTION_SET_TEXT, args)) null else "Yazılamadı"
    }
}
