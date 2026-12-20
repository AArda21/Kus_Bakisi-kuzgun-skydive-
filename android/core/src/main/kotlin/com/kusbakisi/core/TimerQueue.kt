package com.kusbakisi.core

import java.util.UUID

/** Tüm çağrılar ana iş parçacığında. Yayın yalnızca kimliği taşır, komut kayıttan tek kez alınır. */
class TimerQueue(
    private val store: LocalStore,
    private val register: (String, Long) -> Boolean,
    private val unregister: (String) -> Unit
) {
    private fun ids() = store.get("pending").orEmpty().split(" ").filter(String::isNotBlank)
    val size get() = ids().size

    private fun allowed(seconds: Long, cmd: Command) =
        Safety.check(Command("later", "$seconds " + cmd.verb + " " + cmd.arg)).action == Action.ALLOW

    fun schedule(seconds: Long, cmd: Command): Boolean {
        val pending = ids()
        if (pending.size >= Controller.MAX_TIMERS || !allowed(seconds, cmd)) return false
        val id = UUID.randomUUID().toString()
        store.put(id, cmd.verb + " " + cmd.arg)
        store.put("pending", (pending + id).joinToString(" "))
        if (runCatching { register(id, seconds) }.getOrDefault(false)) return true
        take(id)
        return false
    }

    fun take(id: String): Command? {
        val pending = ids()
        if (id !in pending) return null
        store.put("pending", (pending - id).joinToString(" "))
        val raw = store.get(id) ?: return null
        store.put(id, null)
        val cmd = Command(raw.substringBefore(" "), raw.substringAfter(" ", ""))
        return cmd.takeIf { allowed(1, it) }
    }

    fun cancelAll() {
        val pending = ids()
        store.put("pending", null)
        for (id in pending) {
            store.put(id, null)
            runCatching { unregister(id) }
        }
    }
}
