package com.kusbakisi.core

interface LaunchCheck {
    fun activePackage(): String?
    fun offerOpen(app: String): Boolean

    companion object {
        suspend fun verify(expected: String, active: () -> String?, wait: suspend (Long) -> Unit): Boolean {
            repeat(8) {
                if (active() == expected) return true
                if (it < 7) wait(180)
            }
            return false
        }
    }
}
