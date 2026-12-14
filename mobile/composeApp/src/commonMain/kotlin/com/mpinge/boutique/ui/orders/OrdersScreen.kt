package com.mpinge.boutique.ui.orders

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.outlined.ArrowBack
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.material3.TopAppBar
import androidx.compose.material3.TopAppBarDefaults
import androidx.compose.runtime.Composable
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.remember
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import com.mpinge.boutique.data.api.MpingeApi
import com.mpinge.boutique.data.api.dto.Order
import com.mpinge.boutique.design.MpingeColors
import com.mpinge.boutique.design.MpingeDimens
import com.mpinge.boutique.design.components.PlaceholderScreen
import com.mpinge.boutique.design.formatDate
import com.mpinge.boutique.design.formatZAR

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun OrdersScreen(
    api: MpingeApi,
    onOrderClick: (Int) -> Unit,
    onBack: () -> Unit,
) {
    val viewModel: OrdersViewModel = remember { OrdersViewModel(api) }
    val state = viewModel.state.collectAsState().value

    Scaffold(
        containerColor = MpingeColors.Canvas,
        topBar = {
            TopAppBar(
                title = { Text("Orders", style = MaterialTheme.typography.headlineMedium) },
                navigationIcon = {
                    IconButton(onClick = onBack) {
                        Icon(Icons.AutoMirrored.Outlined.ArrowBack, contentDescription = "Back", tint = MpingeColors.Ink)
                    }
                },
                colors = TopAppBarDefaults.topAppBarColors(containerColor = MpingeColors.Canvas),
            )
        },
    ) { padding ->
        when (val current = state) {
            is OrdersState.Loading -> PlaceholderScreen("Orders", "Opening your order book…")
            is OrdersState.Failure -> Column(
                modifier = Modifier.fillMaxSize().padding(padding).padding(horizontal = MpingeDimens.Gutter),
                verticalArrangement = Arrangement.spacedBy(10.dp),
            ) {
                Text("We couldn't load your orders.", style = MaterialTheme.typography.titleMedium, color = MpingeColors.Ink)
                Text(current.message, style = MaterialTheme.typography.bodyLarge, color = MpingeColors.InkMuted)
                TextButton(onClick = { viewModel.load() }) { Text("Try again", color = MpingeColors.Rose) }
            }
            is OrdersState.Success -> {
                if (current.orders.isEmpty()) {
                    PlaceholderScreen("Orders", "No orders yet. Your purchases will be listed here.")
                } else {
                    LazyColumn(modifier = Modifier.fillMaxSize().padding(padding).padding(horizontal = MpingeDimens.Gutter)) {
                        items(current.orders, key = { it.id }) { order ->
                            OrderRow(order = order, onClick = { onOrderClick(order.id) })
                            HorizontalDivider(color = MpingeColors.Border)
                        }
                    }
                }
            }
        }
    }
}

@Composable
private fun OrderRow(order: Order, onClick: () -> Unit) {
    Row(
        modifier = Modifier
            .fillMaxWidth()
            .padding(vertical = 14.dp),
        horizontalArrangement = Arrangement.spacedBy(12.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        Column(modifier = Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(4.dp)) {
            Text(order.order_number, style = MaterialTheme.typography.titleMedium, color = MpingeColors.Ink)
            Text(
                "${formatDate(order.created_at)} · ${order.items.size} item(s)",
                style = MaterialTheme.typography.labelSmall,
                color = MpingeColors.InkMuted,
            )
            OrderStatusChip(status = order.status)
        }
        Column(horizontalAlignment = Alignment.End, verticalArrangement = Arrangement.spacedBy(4.dp)) {
            Text(formatZAR(order.total), style = MaterialTheme.typography.titleMedium, color = MpingeColors.Rose)
            TextButton(onClick = onClick) { Text("View", color = MpingeColors.Ink) }
        }
    }
}

@Composable
fun OrderStatusChip(status: String) {
    val tone = when (status) {
        "delivered" -> MpingeColors.Rose
        "cancelled", "refunded" -> MpingeColors.InkMuted
        "shipped", "out_for_delivery" -> MpingeColors.Gold
        else -> MpingeColors.RoseDust
    }
    Text(
        text = status.replace('_', ' ').uppercase(),
        style = MaterialTheme.typography.labelSmall,
        color = tone,
    )
}
