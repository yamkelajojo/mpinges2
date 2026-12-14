package com.mpinge.boutique.design.components

import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Shape
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.unit.dp
import coil3.compose.AsyncImage
import com.mpinge.boutique.data.api.resolveImageUrl
import com.mpinge.boutique.design.MpingeColors
import com.mpinge.boutique.design.MpingeDimens

/**
 * Remote product imagery with a quiet stone placeholder while loading (or when
 * the piece has no photography yet).
 */
@Composable
fun ProductImage(
    url: String?,
    modifier: Modifier = Modifier,
    shape: Shape = RoundedCornerShape(MpingeDimens.CardRadius),
    contentDescription: String? = null,
) {
    val resolved = resolveImageUrl(url)
    Box(
        modifier = modifier.clip(shape).background(MpingeColors.Stone),
        contentAlignment = Alignment.Center,
    ) {
        if (resolved != null) {
            AsyncImage(
                model = resolved,
                contentDescription = contentDescription,
                contentScale = ContentScale.Crop,
                modifier = Modifier.fillMaxSize(),
            )
        } else {
            Text(
                text = "MPINGE",
                style = MaterialTheme.typography.labelSmall,
                color = MpingeColors.BorderStrong,
            )
        }
    }
}
