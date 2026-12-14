package com.mpinge.boutique.design

import androidx.compose.material3.Typography
import androidx.compose.runtime.Composable
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontStyle
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.sp
import org.jetbrains.compose.resources.Font
import com.mpinge.boutique.resources.Res
import com.mpinge.boutique.resources.cormorant_garamond_300
import com.mpinge.boutique.resources.cormorant_garamond_300_italic
import com.mpinge.boutique.resources.cormorant_garamond_400
import com.mpinge.boutique.resources.cormorant_garamond_400_italic
import com.mpinge.boutique.resources.josefin_sans_300
import com.mpinge.boutique.resources.josefin_sans_400

@Composable
fun mpingeTypography(): Typography {
    val sans = FontFamily(
        Font(Res.font.josefin_sans_300, FontWeight.Light),
        Font(Res.font.josefin_sans_400, FontWeight.Normal),
    )
    val serif = FontFamily(
        Font(Res.font.cormorant_garamond_300, FontWeight.Light),
        Font(Res.font.cormorant_garamond_400, FontWeight.Normal),
        Font(Res.font.cormorant_garamond_300_italic, FontWeight.Light, style = FontStyle.Italic),
        Font(Res.font.cormorant_garamond_400_italic, FontWeight.Normal, style = FontStyle.Italic),
    )
    return Typography(
        displayLarge = TextStyle(fontFamily = serif, fontWeight = FontWeight.Light, fontSize = 44.sp, lineHeight = 48.sp),
        displayMedium = TextStyle(fontFamily = serif, fontWeight = FontWeight.Light, fontSize = 36.sp, lineHeight = 40.sp),
        headlineLarge = TextStyle(fontFamily = serif, fontWeight = FontWeight.Normal, fontSize = 30.sp, lineHeight = 34.sp),
        headlineMedium = TextStyle(fontFamily = serif, fontWeight = FontWeight.Normal, fontSize = 24.sp, lineHeight = 28.sp),
        titleLarge = TextStyle(fontFamily = sans, fontWeight = FontWeight.Normal, fontSize = 18.sp, letterSpacing = 0.5.sp),
        titleMedium = TextStyle(fontFamily = sans, fontWeight = FontWeight.Normal, fontSize = 15.sp, letterSpacing = 0.4.sp),
        bodyLarge = TextStyle(fontFamily = sans, fontWeight = FontWeight.Light, fontSize = 15.sp, lineHeight = 24.sp),
        bodyMedium = TextStyle(fontFamily = sans, fontWeight = FontWeight.Light, fontSize = 14.sp, lineHeight = 22.sp),
        labelLarge = TextStyle(fontFamily = sans, fontWeight = FontWeight.Normal, fontSize = 13.sp, letterSpacing = 1.sp),
        labelSmall = TextStyle(fontFamily = sans, fontWeight = FontWeight.Normal, fontSize = 11.sp, letterSpacing = 1.2.sp),
    )
}
