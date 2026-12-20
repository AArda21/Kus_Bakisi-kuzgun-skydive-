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
        "quick_settings" -> performGlobalAction(GLOBAL_ACTION_QUICK_SETTINGS)
        "lock" -> performGlobalAction(GLOBAL_ACTION_LOCK_SCREEN)
        "enter" -> pressEnter()
        else -> false
    }

    fun currentApp(): String = rootInActiveWindow?.packageName?.toString().orEmpty()

    private fun pressEnter(): Boolean {
        val n = rootInActiveWindow?.findFocus(AccessibilityNodeInfo.FOCUS_INPUT) ?: return false
        if (n.isPassword) return false
        return n.performAction(AccessibilityNodeInfo.AccessibilityAction.ACTION_IME_ENTER.id)
    }

    /** Parmak hareketi: up/down/left/right parmağın gittiği yön. Ekranda ne olursa olsun hareketi yapar. */
    suspend fun swipe(direction: String): Boolean {
        val m = resources.displayMetrics
        val w = m.widthPixels.toFloat(); val h = m.heightPixels.toFloat()
        val path = Path()
        when (direction) {
            "up" -> { path.moveTo(w / 2, h * 0.75f); path.lineTo(w / 2, h * 0.25f) }
            "down" -> { path.moveTo(w / 2, h * 0.25f); path.lineTo(w / 2, h * 0.75f) }
            "left" -> { path.moveTo(w * 0.85f, h / 2); path.lineTo(w * 0.15f, h / 2) }
            else -> { path.moveTo(w * 0.15f, h / 2); path.lineTo(w * 0.85f, h / 2) }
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
        if (want.isEmpty()) return false
        val wantWords = want.split(" ")
        val candidates = all.filter { !isPassword(it) && labelOf(it).isNotBlank() }
        // Puanla: birebir > başlıyor > içeriyor > tüm kelimeler var > 1-2 harf hatası
        fun score(n: AccessibilityNodeInfo): Int {
            val l = Text.fold(labelOf(n))
            return when {
                l == want -> 100
                l.startsWith(want) -> 80
                l.split(" ").any { it == want } -> 75
                l.contains(want) -> 60
                wantWords.all { w -> l.contains(w) } -> 50
                want.length >= 4 && l.split(" ").any { near(it, want) } -> 40
                else -> 0
            } + (if (n.isClickable) 5 else 0) - minOf(l.length / 40, 5)
        }
        val node = candidates.map { it to score(it) }.filter { it.second > 0 }.maxByOrNull { it.second }?.first ?: return false
        var cur: AccessibilityNodeInfo? = node
        while (cur != null && !cur.isClickable) cur = cur.parent
        return (cur ?: node).performAction(AccessibilityNodeInfo.ACTION_CLICK)
    }

    /** Ekrandaki görünür öğeler (sırayla, tekrarsız, parola alanları hariç). Yazı alanlarının İÇERİĞİ alınmaz. Yerelde kalır. */
    private fun screenNodes(): List<Pair<String, AccessibilityNodeInfo>> {
        val root = rootInActiveWindow ?: return emptyList()
        val all = mutableListOf<AccessibilityNodeInfo>()
        visit(root, all)
        val seen = LinkedHashMap<String, AccessibilityNodeInfo>()
        for (n in all) {
            if (isPassword(n)) continue
            val l = if (n.isEditable) "Yazı alanı: " + (n.hintText?.toString() ?: n.contentDescription?.toString() ?: "").take(40)
                    else labelOf(n).trim()
            if (l.isNotBlank() && l.length <= 80 && l !in seen) seen[l] = n
            if (seen.size >= 40) break
        }
        return seen.entries.map { it.key to it.value }
    }

    fun screenTexts(): List<String> = screenNodes().map { it.first }

    fun clickIndex(i: Int): Boolean {
        val node = screenNodes().getOrNull(i - 1)?.second ?: return false
        var cur: AccessibilityNodeInfo? = node
        while (cur != null && !cur.isClickable) cur = cur.parent
        val target = cur ?: node
        if (node.isEditable) node.performAction(AccessibilityNodeInfo.ACTION_FOCUS)
        return target.performAction(AccessibilityNodeInfo.ACTION_CLICK) || node.isEditable
    }

    /** En çok 2 harf farkı (konuşma tanıma hataları için). */
    private fun near(a: String, b: String): Boolean {
        if (kotlin.math.abs(a.length - b.length) > 2) return false
        val d = Array(a.length + 1) { IntArray(b.length + 1) }
        for (i in 0..a.length) d[i][0] = i
        for (j in 0..b.length) d[0][j] = j
        for (i in 1..a.length) for (j in 1..b.length)
            d[i][j] = minOf(d[i - 1][j] + 1, d[i][j - 1] + 1, d[i - 1][j - 1] + if (a[i - 1] == b[j - 1]) 0 else 1)
        return d[a.length][b.length] <= 2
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
