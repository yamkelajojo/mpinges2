package com.mpinge.boutique.design

import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.lightColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.ui.graphics.Color

@Composable
fun MpingeTheme(content: @Composable () -> Unit) {
    MaterialTheme(
        colorScheme = lightColorScheme(
            primary = MpingeColors.Rose,
            onPrimary = Color.White,
            secondary = MpingeColors.RoseVivid,
            background = MpingeColors.Canvas,
            onBackground = MpingeColors.Ink,
            surface = MpingeColors.Surface,
            onSurface = MpingeColors.Ink,
            surfaceVariant = MpingeColors.Stone,
            onSurfaceVariant = MpingeColors.InkSoft,
            outline = MpingeColors.Border,
            error = MpingeColors.RoseHover,
        ),
        typography = mpingeTypography(),
        content = content,
    )
}
