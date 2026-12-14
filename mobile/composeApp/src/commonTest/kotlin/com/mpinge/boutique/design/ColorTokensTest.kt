package com.mpinge.boutique.design

import androidx.compose.ui.graphics.Color
import kotlin.test.Test
import kotlin.test.assertEquals

class ColorTokensTest {
    @Test fun brand_rose_matches_web_theme() = assertEquals(Color(0xFF8F2D56), MpingeColors.Rose)
    @Test fun canvas_matches_web_theme() = assertEquals(Color(0xFFFAF7F4), MpingeColors.Canvas)
    @Test fun ink_matches_web_theme() = assertEquals(Color(0xFF1E1419), MpingeColors.Ink)
    @Test fun violet_accent_matches_web_theme() = assertEquals(Color(0xFFDA1884), MpingeColors.RoseVivid)
}
