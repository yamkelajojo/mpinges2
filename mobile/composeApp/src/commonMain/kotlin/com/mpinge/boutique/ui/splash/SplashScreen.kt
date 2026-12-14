package com.mpinge.boutique.ui.splash

import androidx.compose.animation.core.animateFloatAsState
import androidx.compose.animation.core.tween
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.width
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.alpha
import androidx.compose.ui.graphics.graphicsLayer
import androidx.compose.ui.unit.dp
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import com.mpinge.boutique.design.MpingeColors
import com.mpinge.boutique.design.MpingeMotion

/**
 * A brief branded curtain while the session and wishlist rehydrate from disk.
 */
@Composable
fun SplashScreen() {
    var visible by remember { mutableStateOf(false) }
    val alpha by animateFloatAsState(
        targetValue = if (visible) 1f else 0f,
        animationSpec = tween(durationMillis = MpingeMotion.DurSlow),
        label = "splash-alpha",
    )

    LaunchedEffect(Unit) { visible = true }

    Box(
        modifier = Modifier.fillMaxSize().background(MpingeColors.Velvet),
        contentAlignment = Alignment.Center,
    ) {
        Column(
            horizontalAlignment = Alignment.CenterHorizontally,
            verticalArrangement = Arrangement.spacedBy(14.dp),
            modifier = Modifier.alpha(alpha).graphicsLayer { },
        ) {
            Text(
                text = "M",
                style = MaterialTheme.typography.displayLarge,
                color = MpingeColors.Gold,
            )
            Box(Modifier.width(40.dp).height(1.dp).background(MpingeColors.Gold))
            Text(
                text = "MPINGE",
                style = MaterialTheme.typography.labelLarge,
                color = MpingeColors.BlushSoft,
            )
            Text(
                text = "Fashion Boutique · Rosebank",
                style = MaterialTheme.typography.labelSmall,
                color = MpingeColors.RoseDust,
            )
        }
    }
}
