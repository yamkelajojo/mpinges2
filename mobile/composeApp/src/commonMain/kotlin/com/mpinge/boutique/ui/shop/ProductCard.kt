package com.mpinge.boutique.ui.shop

import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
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
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import com.mpinge.boutique.data.api.dto.Product
import com.mpinge.boutique.design.MpingeColors
import com.mpinge.boutique.design.MpingeDimens
import com.mpinge.boutique.design.components.ProductImage
import com.mpinge.boutique.design.formatZAR

@Composable
fun ProductCard(
    product: Product,
    onClick: () -> Unit,
    modifier: Modifier = Modifier,
) {
    Column(
        modifier = modifier
            .width(160.dp)
            .height(280.dp)
            .border(
                MpingeDimens.Hairline,
                MpingeColors.Border,
                RoundedCornerShape(MpingeDimens.CardRadius),
            )
            .clickable(onClick = onClick),
    ) {
        ProductImage(
            url = product.images?.firstOrNull(),
            contentDescription = product.title,
            modifier = Modifier.fillMaxWidth().height(170.dp),
        )

        Column(
            modifier = Modifier
                .padding(12.dp)
                .fillMaxWidth(),
            verticalArrangement = Arrangement.spacedBy(6.dp),
        ) {
            Text(
                text = product.title,
                style = MaterialTheme.typography.titleMedium,
                color = MpingeColors.Ink,
                maxLines = 2,
                overflow = TextOverflow.Ellipsis,
            )
            Text(
                text = product.category.uppercase(),
                style = MaterialTheme.typography.labelSmall,
                color = MpingeColors.InkMuted,
            )
            Spacer(modifier = Modifier.height(8.dp))
            Text(
                text = formatZAR(product.base_price),
                style = MaterialTheme.typography.bodyLarge,
                color = MpingeColors.Rose,
            )
        }
    }
}
