package com.kusbakisi.app

import android.content.Context
import android.content.Intent
import android.os.Build
import android.os.Bundle
import android.speech.RecognitionListener
import android.speech.RecognizerIntent
import android.speech.SpeechRecognizer

/** Tek tanıma oturumu. İptalden sonraki geç yanıtlar yok sayılır. */
class SpeechInput(private val context: Context) {
    private var recognizer: SpeechRecognizer? = null
    private var ticket = 0

    fun close() {
        ticket++
        recognizer?.cancel()
        recognizer?.destroy()
        recognizer = null
    }

    fun start(localOnly: Boolean, partial: (String) -> Unit, done: (String?, Int) -> Unit) {
        close()
        val current = ticket
        fun finish(text: String?, code: Int) {
            if (ticket != current) return
            close()
            done(text, code)
        }
        try {
            val engine = when {
                onDevice(context) && Build.VERSION.SDK_INT >= 31 -> SpeechRecognizer.createOnDeviceSpeechRecognizer(context)
                !localOnly && SpeechRecognizer.isRecognitionAvailable(context) -> SpeechRecognizer.createSpeechRecognizer(context)
                else -> return finish(null, SpeechRecognizer.ERROR_CLIENT)
            }
            recognizer = engine
            engine.setRecognitionListener(object : RecognitionListener {
                private fun first(bundle: Bundle?) = bundle?.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION)?.firstOrNull()
                override fun onResults(results: Bundle?) = finish(first(results), 0)
                override fun onError(error: Int) = finish(null, error)
                override fun onPartialResults(results: Bundle?) {
                    if (ticket == current) first(results)?.let(partial)
                }
                override fun onReadyForSpeech(p: Bundle?) {}
                override fun onBeginningOfSpeech() {}
                override fun onRmsChanged(v: Float) {}
                override fun onBufferReceived(b: ByteArray?) {}
                override fun onEndOfSpeech() {}
                override fun onEvent(t: Int, p: Bundle?) {}
            })
            engine.startListening(Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH).apply {
                putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL, RecognizerIntent.LANGUAGE_MODEL_FREE_FORM)
                putExtra(RecognizerIntent.EXTRA_LANGUAGE, "tr-TR")
                putExtra(RecognizerIntent.EXTRA_PREFER_OFFLINE, true)
                putExtra(RecognizerIntent.EXTRA_PARTIAL_RESULTS, true)
                putExtra(RecognizerIntent.EXTRA_MAX_RESULTS, 1)
            })
        } catch (_: RuntimeException) { finish(null, SpeechRecognizer.ERROR_CLIENT) }
    }

    companion object {
        fun onDevice(context: Context) = Build.VERSION.SDK_INT >= 31 &&
            SpeechRecognizer.isOnDeviceRecognitionAvailable(context)
    }
}
