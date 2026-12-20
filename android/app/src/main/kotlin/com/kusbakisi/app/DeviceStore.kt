package com.kusbakisi.app

import android.content.Context
import com.kusbakisi.core.LocalStore

class DeviceStore(context: Context, name: String = "local_patterns") : LocalStore {
    private val prefs = context.getSharedPreferences(name, Context.MODE_PRIVATE)
    override fun get(key: String): String? = prefs.getString(key, null)
    override fun put(key: String, value: String?) { prefs.edit().putString(key, value).apply() }
}
