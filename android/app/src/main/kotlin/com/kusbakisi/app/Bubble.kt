package com.kusbakisi.app

import android.annotation.SuppressLint
import android.graphics.Color
import android.graphics.PixelFormat
import android.graphics.drawable.GradientDrawable
import android.view.Gravity
import android.view.MotionEvent
import android.view.WindowManager
import android.widget.TextView

/**
 * Her uygulamanın üstünde duran küçük Kuş düğmesi (erişilebilirlik katmanı; ek izin gerekmez).
 * Dokun: dinle. Uzun bas: HER ŞEYİ DURDUR. Sürükle: yerini değiştir.
 */
class Bubble(private val svc: KusService) {
    private val wm = svc.getSystemService(WindowManager::class.java)
    private val d = svc.resources.displayMetrics.density
    private val bg = GradientDrawable().apply { shape = GradientDrawable.OVAL; setColor(Color.argb(220, 24, 27, 34)); setStroke((2 * d).toInt(), Color.rgb(96, 165, 250)) }
    private val view = TextView(svc).apply { text = "🐦"; textSize = 22f; gravity = Gravity.CENTER; background = bg; elevation = 8 * d }
    private val lp = WindowManager.LayoutParams(
        (52 * d).toInt(), (52 * d).toInt(), WindowManager.LayoutParams.TYPE_ACCESSIBILITY_OVERLAY,
        WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE or WindowManager.LayoutParams.FLAG_LAYOUT_NO_LIMITS, PixelFormat.TRANSLUCENT
    ).apply { gravity = Gravity.TOP or Gravity.START; x = svc.resources.displayMetrics.widthPixels - (60 * d).toInt(); y = (svc.resources.displayMetrics.heightPixels * 0.45).toInt() }
    private var shown = false

    @SuppressLint("ClickableViewAccessibility")
    fun show() {
        if (shown) return
        var downX = 0f; var downY = 0f; var startX = 0; var startY = 0; var moved = false; var downAt = 0L
        val longPress = Runnable { if (!moved) { Brain.stopAll(); view.performHapticFeedback(android.view.HapticFeedbackConstants.LONG_PRESS) } }
        view.setOnTouchListener { _, e ->
            when (e.action) {
                MotionEvent.ACTION_DOWN -> { downX = e.rawX; downY = e.rawY; startX = lp.x; startY = lp.y; moved = false; downAt = e.eventTime; view.postDelayed(longPress, 600) }
                MotionEvent.ACTION_MOVE -> {
                    val dx = e.rawX - downX; val dy = e.rawY - downY
                    if (moved || dx * dx + dy * dy > 100 * d) { moved = true; view.removeCallbacks(longPress); lp.x = startX + dx.toInt(); lp.y = startY + dy.toInt(); wm.updateViewLayout(view, lp) }
                }
                MotionEvent.ACTION_UP -> { view.removeCallbacks(longPress); if (!moved && e.eventTime - downAt < 600) Brain.pushToTalk(svc) }
            }
            true
        }
        try { wm.addView(view, lp); shown = true } catch (_: Exception) {}
    }

    /** idle | listen | work */
    fun state(s: String) = view.post {
        bg.setColor(when (s) { "listen" -> Color.rgb(239, 68, 68); "work" -> Color.rgb(37, 99, 235); else -> Color.argb(220, 24, 27, 34) })
    }

    fun hide() { if (shown) try { wm.removeView(view) } catch (_: Exception) {}; shown = false }
}
