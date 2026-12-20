package com.kusbakisi.core

interface WorkflowStore {
    fun names(): List<String>
    fun get(name: String): String?
    fun put(name: String, text: String)
    fun remove(name: String): Boolean
}

class MemoryWorkflows : WorkflowStore {
    private val m = linkedMapOf<String, String>()
    override fun names() = m.keys.toList()
    override fun get(name: String) = m[name]
    override fun put(name: String, text: String) { m[name] = text }
    override fun remove(name: String) = m.remove(name) != null
}

object Workflows {
    const val MAX = 20
    private val NAME = Regex("[a-zçğıöşü0-9 ]{1,30}")
    fun cleanName(n: String): String? = Text.normalize(n).trim().takeIf { NAME.matches(it) && it.isNotEmpty() }
}
