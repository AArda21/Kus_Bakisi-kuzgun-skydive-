package com.kusbakisi.app

import android.graphics.Rect
import android.os.Bundle
import android.text.InputType
import android.view.accessibility.AccessibilityNodeInfo as Node
import com.kusbakisi.core.*

/** Düğüm referansları bu tarama dışında tutulmaz. Korunan alanın text özelliğine bakılmaz. */
internal class LocalTree(private val service: KusService) {
    private class Entry(val node: Node, val key: String, val editable: Boolean) {
        val labels = linkedSetOf<String>()
        val ids = linkedSetOf<String>()
        var blocked = false
        var focused = false
        var draft = ""
    }

    private fun protected(n: Node): Boolean {
        val variation = n.inputType and InputType.TYPE_MASK_VARIATION
        return n.isPassword || when (n.inputType and InputType.TYPE_MASK_CLASS) {
            InputType.TYPE_CLASS_NUMBER -> variation == InputType.TYPE_NUMBER_VARIATION_PASSWORD
            InputType.TYPE_CLASS_TEXT -> variation in setOf(InputType.TYPE_TEXT_VARIATION_PASSWORD,
                InputType.TYPE_TEXT_VARIATION_VISIBLE_PASSWORD, InputType.TYPE_TEXT_VARIATION_WEB_PASSWORD)
            else -> false
        }
    }

    fun snapshot() = runCatching { scan()?.first }.getOrNull()

    fun perform(expected: Frame, item: Item, text: String?): Boolean = runCatching {
        val (frame, nodes) = scan() ?: return false
        if (expected != frame || item !in frame.items) return false
        val node = nodes[item.key] ?: return false
        if (!node.refresh() || !node.isVisibleToUser || !node.isEnabled || protected(node) ||
            node.windowId != frame.window || node.packageName?.toString() != frame.app) return false
        if (text == null) {
            if (!item.clickable || !node.isClickable || node.isEditable) return false
            node.performAction(Node.ACTION_CLICK)
        } else {
            if (!node.isEditable || !node.isFocused || service.rootInActiveWindow?.findFocus(Node.FOCUS_INPUT) != node) return false
            val old = if (node.isShowingHintText) "" else node.text?.toString().orEmpty()
            if (old != item.draft || Safety.secretReason(old + text).isNotEmpty()) return false
            node.performAction(Node.ACTION_SET_TEXT, Bundle().apply {
                putCharSequence(Node.ACTION_ARGUMENT_SET_TEXT_CHARSEQUENCE, old + text)
            })
        }
    }.getOrDefault(false)

    fun forward(expected: Frame): Boolean = runCatching {
        val lists = mutableListOf<Node>()
        if (scan(lists)?.first != expected) return false
        val list = lists.singleOrNull() ?: return false
        if (!list.refresh() || !list.isEnabled || !list.isVisibleToUser || protected(list) ||
            list.windowId != expected.window || list.packageName?.toString() != expected.app) return false
        list.performAction(Node.ACTION_SCROLL_FORWARD)
    }.getOrDefault(false)

    private fun scan(lists: MutableList<Node>? = null): Pair<Frame, Map<String, Node>>? {
        val root = service.rootInActiveWindow ?: return null
        val pkg = root.packageName?.toString() ?: return null
        if (Apps.blocked(pkg) || service.getSystemService(android.app.KeyguardManager::class.java).isDeviceLocked) return null
        val entries = mutableListOf<Entry>()
        var visited = 0
        fun visit(n: Node, path: String, owner: Entry?, depth: Int) {
            if (!n.isVisibleToUser) return
            require(++visited <= 450 && depth <= 32 && n.childCount <= 450)
            val id = n.viewIdResourceName.orEmpty().substringAfterLast("/")
            val hint = n.hintText?.toString().orEmpty()
            if (!n.isEnabled || protected(n) || n.packageName?.toString() != pkg ||
                Safety.secretReason("$id $hint").isNotEmpty()) {
                owner?.blocked = true
                return
            }
            if (lists != null && n.isScrollable && !n.isEditable &&
                n.actionList.any { it.id == Node.ACTION_SCROLL_FORWARD }) lists.add(n)
            val description = n.contentDescription?.toString().orEmpty()
            if (Safety.secretReason(description).isNotEmpty()) { owner?.blocked = true; return }
            val raw = if (n.isShowingHintText) "" else n.text?.toString().orEmpty()
            if (raw.length > 2000 || description.length > 2000 || Safety.secretReason(raw).isNotEmpty()) {
                owner?.blocked = true
                return
            }
            val bounds = Rect().also(n::getBoundsInScreen)
            val key = "$path@$id@" + bounds.flattenToString()
            val entry = when {
                n.isEditable || n.isClickable -> Entry(n, key, n.isEditable).also(entries::add)
                owner != null -> owner
                raw.isNotBlank() || description.isNotBlank() -> Entry(n, key, false).also(entries::add)
                else -> null
            }
            if (entry != null) {
                entry.ids += id
                entry.focused = entry.focused || n.isFocused || n.isAccessibilityFocused
                if (n.isEditable) {
                    entry.draft = raw
                    entry.labels += hint.ifBlank { description.ifBlank { "Yazı alanı" } }
                    owner?.blocked = true
                    return
                }
                if (raw.isNotBlank()) entry.labels += raw
                if (description.isNotBlank()) entry.labels += description
            }
            val next = if (n.isClickable) entry else owner
            for (i in 0 until n.childCount) n.getChild(i)?.let { visit(it, "$path.$i", next, depth + 1) }
        }
        visit(root, "0", null, 0)
        val nodes = mutableMapOf<String, Node>()
        val display = service.resources.displayMetrics
        val items = entries.mapNotNull { entry ->
            val label = entry.labels.joinToString(" ")
            val ids = entry.ids.joinToString(" ")
            if (entry.blocked || label.isBlank() || Safety.secretReason(label).isNotEmpty()) return@mapNotNull null
            val clickable = entry.node.isClickable && !entry.editable
            val kind = NodeKind.classify(pkg, ids, label, clickable)
            nodes[entry.key] = entry.node
            val bounds = Rect().also(entry.node::getBoundsInScreen)
            val x = bounds.exactCenterX() / display.widthPixels
            val y = bounds.exactCenterY() / display.heightPixels
            val zone = when {
                x < 0.4f && y < 0.4f -> "sol ust"
                x > 0.6f && y < 0.4f -> "sag ust"
                x < 0.4f && y > 0.6f -> "sol alt"
                x > 0.6f && y > 0.6f -> "sag alt"
                x in 0.4f..0.6f && y in 0.4f..0.6f -> "orta"
                else -> ""
            }
            Item(entry.key, label, clickable, entry.focused, entry.editable, kind, ids, entry.draft, zone)
        }
        return Frame(pkg, root.windowId, items) to nodes
    }
}
