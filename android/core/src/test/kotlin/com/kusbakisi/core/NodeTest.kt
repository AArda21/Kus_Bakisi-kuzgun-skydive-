package com.kusbakisi.core

import kotlin.test.*

class NodeTest {
    @Test fun distinguishesMessageTextFromHeadersAndInput() {
        assertEquals("message", NodeKind.classify("com.whatsapp", "message_text", "Merhaba", false))
        assertEquals("", NodeKind.classify("com.whatsapp", "contact_name", "Meltem", true))
        assertEquals("", NodeKind.classify("com.instagram.android", "message_input", "Yaz", true))
        assertEquals("message", NodeKind.classify("org.telegram.messenger", "message_text", "Nasılsın?", false))
    }

    @Test fun videoRankingSkipsAdsAndOtherButtons() {
        assertEquals("video", NodeKind.classify(Apps.YOUTUBE, "video_title", "Kedi", true))
        assertEquals("video", NodeKind.classify(Apps.YOUTUBE, "", "Kedi, 2 dakika, 310 görüntüleme", true))
        assertEquals("", NodeKind.classify(Apps.YOUTUBE, "video_title", "Reklam • video", true))
        assertEquals("", NodeKind.classify(Apps.YOUTUBE, "menu", "Video seçenekleri", true))
        assertEquals("result", NodeKind.classify(Apps.CHROME, "search_result", "Kedi", true))
        assertEquals("", NodeKind.classify(Apps.CHROME, "menu", "Yenile", true))
    }

    @Test fun cannotNavigateViaPhoneOrOwnOverlay() {
        for (pkg in listOf("com.android.phone", "com.android.mms", "com.google.android.apps.messaging", "com.kusbakisi.app"))
            assertTrue(Apps.blocked(pkg))
        assertFalse(Apps.blocked("com.whatsapp"))
    }
}
