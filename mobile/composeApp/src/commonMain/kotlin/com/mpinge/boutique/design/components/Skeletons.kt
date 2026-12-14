package com.mpinge.boutique.design.components

import androidx.compose.animation.core.RepeatMode
import androidx.compose.animation.core.animateFloat
import androidx.compose.animation.core.infiniteRepeatable
import androidx.compose.animation.core.rememberInfiniteTransition
import androidx.compose.animation.core.tween
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import com.mpinge.boutique.design.MpingeColors
import com.mpinge.boutique.design.MpingeDimens

/** A quiet pulsing placeholder used while real content is loading. */
@Composable
fun Modifier.shimmer(): Modifier {
    val transition = rememberInfiniteTransition(label = "shimmer")
    val alpha by transition.animateFloat(
        initialValue = 0.4f,
        targetValue = 0.9f,
        animationSpec = infiniteRepeatable(
            animation = tween(durationMillis = 750),
            repeatMode = RepeatMode.Reverse,
        ),
        label = "shimmer-alpha",
    )
    return this.background(
        MpingeColors.StoneDeep.copy(alpha = alpha),
        RoundedCornerShape(MpingeDimens.CardRadius),
    )
}

@Composable
fun ProductCardSkeleton(modifier: Modifier = Modifier) {
    Column(modifier = modifier.width(160.dp).height(280.dp)) {
        Spacer(Modifier.fillMaxWidth().height(170.dp).shimmer())
        Column(
            modifier = Modifier.fillMaxWidth().height(110.dp),
            verticalArrangement = Arrangement.spacedBy(8.dp),
        ) {
            Spacer(Modifier.fillMaxWidth().height(14.dp).shimmer())
            Spacer(Modifier.fillMaxWidth(0.6f).height(10.dp).shimmer())
            Spacer(Modifier.fillMaxWidth(0.4f).height(12.dp).shimmer())
        }
    }
}
