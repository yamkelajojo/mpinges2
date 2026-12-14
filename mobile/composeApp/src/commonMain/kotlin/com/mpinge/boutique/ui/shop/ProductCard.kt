package com.mpinge.boutique.ui.shop

import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import com.mpinge.boutique.data.api.dto.Product
import com.mpinge.boutique.design.MpingeColors
import com.mpinge.boutique.design.MpingeDimens

@Composable
fun ProductCard(
    product: Product,
    onClick: () -> Unit,
    modifier: Modifier = Modifier,
) {
    Column(
        modifier = modifier
            .width(160.dp)
            .height(260.dp)
            .background(MpingeColors.Surface)
            .border(
                MpingeDimens.Hairline,
                MpingeColors.Border,
                RoundedCornerShape(MpingeDimens.CardRadius),
            )
            .clickable(onClick = onClick),
    ) {
        // Image placeholder — art arrives in M2 (Coil KMP not resolving in commonMain)
        Box(
            modifier = Modifier
                .fillMaxWidth()
                .height(160.dp)
                .background(MpingeColors.Stone, RoundedCornerShape(MpingeDimens.CardRadius)),
        )

        Column(
            modifier = Modifier
                .padding(12.dp)
                .fillMaxWidth(),
            verticalArrangement = Arrangement.spacedBy(8.dp),
        ) {
            Text(
                text = product.title,
                style = MaterialTheme.typography.titleMedium,
                color = MpingeColors.Ink,
            )
            Text(
                text = product.category,
                style = MaterialTheme.typography.labelSmall,
                color = MpingeColors.InkMuted,
            )
            Spacer(modifier = Modifier.height(20.dp))
            Text(
                text = "£${product.base_price}",
                style = MaterialTheme.typography.bodyLarge,
                color = MpingeColors.Rose,
                fontWeight = androidx.compose.ui.text.font.FontWeight.Medium,
            )
        }
    }
}
