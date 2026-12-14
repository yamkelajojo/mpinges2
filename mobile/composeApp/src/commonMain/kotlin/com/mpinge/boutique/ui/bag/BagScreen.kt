package com.mpinge.boutique.ui.bag

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.LinearProgressIndicator
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.outlined.Add
import androidx.compose.material.icons.outlined.DeleteOutline
import androidx.compose.material.icons.outlined.Remove
import androidx.compose.runtime.Composable
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.remember
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import com.mpinge.boutique.data.api.MpingeApi
import com.mpinge.boutique.data.api.dto.CartItem
import com.mpinge.boutique.data.session.CartCountStore
import com.mpinge.boutique.design.MpingeColors
import com.mpinge.boutique.design.MpingeDimens
import com.mpinge.boutique.design.components.PlaceholderScreen
import com.mpinge.boutique.design.components.ProductImage
import com.mpinge.boutique.design.formatZAR
import kotlin.math.max

@Composable
fun BagScreen(
    api: MpingeApi,
    cartCount: CartCountStore? = null,
    onCheckout: () -> Unit = {},
    onProductClick: (String) -> Unit = {},
) {
    val viewModel: BagViewModel = remember { BagViewModel(api, cartCount) }
    val state = viewModel.state.collectAsState().value

    when (state) {
        is BagState.Loading -> PlaceholderScreen(
            title = "Bag",
            subtitle = "Gathering your selection…",
        )
        is BagState.Failure -> Column(
            modifier = Modifier
                .fillMaxSize()
                .padding(horizontal = MpingeDimens.Gutter)
                .padding(top = 96.dp),
            verticalArrangement = Arrangement.spacedBy(10.dp),
        ) {
            Text("Your bag is out of reach.", style = MaterialTheme.typography.headlineMedium, color = MpingeColors.Ink)
            Text(state.message, style = MaterialTheme.typography.bodyLarge, color = MpingeColors.InkMuted)
            Button(
                onClick = { viewModel.refresh() },
                colors = ButtonDefaults.buttonColors(containerColor = MpingeColors.Rose),
            ) { Text("Try again") }
        }
        is BagState.Ready -> {
            val cart = state.cart
            if (cart.items.isEmpty()) {
                PlaceholderScreen(
                    title = "Bag",
                    subtitle = "Your bag is empty. Pieces you add will be kept here.",
                )
            } else {
                Column(modifier = Modifier.fillMaxSize()) {
                    ShippingProgress(
                        remaining = max(0f, cart.free_shipping_threshold - cart.subtotal),
                        progress = (cart.subtotal / cart.free_shipping_threshold).coerceIn(0f, 1f),
                    )
                    LazyColumn(
                        modifier = Modifier.weight(1f).padding(horizontal = MpingeDimens.Gutter),
                        verticalArrangement = Arrangement.spacedBy(16.dp),
                    ) {
                        items(cart.items, key = { it.id }) { item ->
                            BagLine(
                                item = item,
                                onProductClick = { onProductClick(item.product_slug) },
                                onIncrement = { viewModel.setQuantity(item.id, item.quantity + 1) },
                                onDecrement = {
                                    if (item.quantity > 1) viewModel.setQuantity(item.id, item.quantity - 1)
                                    else viewModel.remove(item.id)
                                },
                                onRemove = { viewModel.remove(item.id) },
                            )
                        }
                        item { BagTotals(cart.subtotal, cart.shipping, cart.total) }
                    }
                    Button(
                        modifier = Modifier
                            .fillMaxWidth()
                            .padding(MpingeDimens.Gutter),
                        onClick = onCheckout,
                        colors = ButtonDefaults.buttonColors(containerColor = MpingeColors.Rose),
                    ) {
                        Text(
                            "Checkout · ${formatZAR(cart.total)}",
                            style = MaterialTheme.typography.labelLarge,
                        )
                    }
                }
            }
        }
    }
}

@Composable
private fun ShippingProgress(remaining: Float, progress: Float) {
    Column(
        modifier = Modifier.padding(horizontal = MpingeDimens.Gutter, vertical = 12.dp),
        verticalArrangement = Arrangement.spacedBy(8.dp),
    ) {
        Text(
            text = if (remaining <= 0f) {
                "Complimentary PEP PAXI delivery unlocked."
            } else {
                "Add ${formatZAR(remaining)} more for complimentary PEP PAXI delivery."
            },
            style = MaterialTheme.typography.labelSmall,
            color = MpingeColors.InkMuted,
        )
        LinearProgressIndicator(
            progress = { progress },
            modifier = Modifier.fillMaxWidth().height(2.dp),
            color = MpingeColors.Rose,
            trackColor = MpingeColors.StoneDeep,
        )
    }
}

@Composable
private fun BagLine(
    item: CartItem,
    onProductClick: () -> Unit,
    onIncrement: () -> Unit,
    onDecrement: () -> Unit,
    onRemove: () -> Unit,
) {
    Row(horizontalArrangement = Arrangement.spacedBy(12.dp)) {
        ProductImage(
            url = item.image,
            contentDescription = item.product_title,
            modifier = Modifier.width(84.dp).height(110.dp),
        )
        Column(modifier = Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(4.dp)) {
            TextButton(onClick = onProductClick, contentPadding = androidx.compose.foundation.layout.PaddingValues(0.dp)) {
                Text(
                    item.product_title,
                    style = MaterialTheme.typography.titleMedium,
                    color = MpingeColors.Ink,
                )
            }
            Text(
                "${item.size} · ${item.color_name}",
                style = MaterialTheme.typography.labelSmall,
                color = MpingeColors.InkMuted,
            )
            Text(formatZAR(item.line_total), style = MaterialTheme.typography.bodyLarge, color = MpingeColors.Rose)
            Row(verticalAlignment = Alignment.CenterVertically) {
                IconButton(onClick = onDecrement, modifier = Modifier.width(36.dp).height(36.dp)) {
                    Icon(Icons.Outlined.Remove, contentDescription = "Decrease quantity", tint = MpingeColors.Ink)
                }
                Text("${item.quantity}", style = MaterialTheme.typography.bodyLarge, color = MpingeColors.Ink)
                IconButton(onClick = onIncrement, modifier = Modifier.width(36.dp).height(36.dp)) {
                    Icon(Icons.Outlined.Add, contentDescription = "Increase quantity", tint = MpingeColors.Ink)
                }
                Box(modifier = Modifier.weight(1f))
                IconButton(onClick = onRemove, modifier = Modifier.width(36.dp).height(36.dp)) {
                    Icon(Icons.Outlined.DeleteOutline, contentDescription = "Remove", tint = MpingeColors.InkMuted)
                }
            }
        }
    }
}

@Composable
private fun BagTotals(subtotal: Float, shipping: Float, total: Float) {
    Column(verticalArrangement = Arrangement.spacedBy(6.dp), modifier = Modifier.padding(vertical = 8.dp)) {
        HorizontalDivider(color = MpingeColors.Border)
        TotalRow("Subtotal", formatZAR(subtotal))
        TotalRow("Delivery", if (shipping == 0f) "Complimentary" else formatZAR(shipping))
        TotalRow("Total (ZAR)", formatZAR(total), emphasis = true)
    }
}

@Composable
private fun TotalRow(label: String, value: String, emphasis: Boolean = false) {
    Row(modifier = Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween) {
        Text(
            label,
            style = if (emphasis) MaterialTheme.typography.titleMedium else MaterialTheme.typography.bodyMedium,
            color = if (emphasis) MpingeColors.Ink else MpingeColors.InkSoft,
        )
        Text(
            value,
            style = if (emphasis) MaterialTheme.typography.titleMedium else MaterialTheme.typography.bodyMedium,
            color = if (emphasis) MpingeColors.Ink else MpingeColors.InkSoft,
        )
    }
}
