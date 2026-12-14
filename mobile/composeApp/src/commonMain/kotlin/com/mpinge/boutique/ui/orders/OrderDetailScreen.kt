package com.mpinge.boutique.ui.orders

import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.outlined.ArrowBack
import androidx.compose.material.icons.automirrored.outlined.Send
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.material3.TopAppBar
import androidx.compose.material3.TopAppBarDefaults
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.input.ImeAction
import androidx.compose.ui.unit.dp
import com.mpinge.boutique.data.api.MpingeApi
import com.mpinge.boutique.data.api.dto.ChatMessage
import com.mpinge.boutique.data.api.dto.Order
import com.mpinge.boutique.data.session.ChatSocket
import com.mpinge.boutique.design.MpingeColors
import com.mpinge.boutique.design.MpingeDimens
import com.mpinge.boutique.design.components.PlaceholderScreen
import com.mpinge.boutique.design.components.ProductImage
import com.mpinge.boutique.design.formatDate
import com.mpinge.boutique.design.formatDateTime
import com.mpinge.boutique.design.formatZAR
import com.mpinge.boutique.util.openUrl
import kotlinx.coroutines.delay
import kotlinx.serialization.json.jsonPrimitive

private val Timeline = listOf(
    "pending" to "Order placed",
    "paid" to "Payment received",
    "processing" to "Preparing at the atelier",
    "shipped" to "In transit with PEP PAXI",
    "out_for_delivery" to "Out for delivery",
    "delivered" to "Delivered",
)

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun OrderDetailScreen(
    api: MpingeApi,
    orderId: Int,
    onBack: () -> Unit,
    chatSocket: ChatSocket? = null,
) {
    val viewModel: OrderDetailViewModel = remember(orderId) { OrderDetailViewModel(api, orderId, chatSocket) }
    val state = viewModel.state.collectAsState().value

    LaunchedEffect(orderId) {
        while (true) {
            delay(4_000)
            viewModel.refreshChat()
        }
    }

    Scaffold(
        containerColor = MpingeColors.Canvas,
        topBar = {
            TopAppBar(
                title = { Text("Order", style = MaterialTheme.typography.headlineMedium) },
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
            is OrderDetailState.Loading -> PlaceholderScreen("Order", "Retrieving your order…")
            is OrderDetailState.Failure -> PlaceholderScreen("Order", current.message)
            is OrderDetailState.Ready -> OrderDetailContent(
                state = current,
                modifier = Modifier.padding(padding),
                onSend = { viewModel.sendMessage(it) },
                onCancel = { viewModel.cancelOrder() },
                onDispute = { reason, note -> viewModel.openDispute(reason, note) },
            )
        }
    }
}

@Composable
private fun OrderDetailContent(
    state: OrderDetailState.Ready,
    modifier: Modifier,
    onSend: (String) -> Unit,
    onCancel: () -> Unit,
    onDispute: (String, String) -> Unit,
) {
    val order = state.order
    var draft by remember { mutableStateOf("") }
    var disputeOpen by remember { mutableStateOf(false) }

    LazyColumn(
        modifier = modifier.fillMaxSize().padding(horizontal = MpingeDimens.Gutter),
        verticalArrangement = Arrangement.spacedBy(16.dp),
    ) {
        item {
            Column(verticalArrangement = Arrangement.spacedBy(6.dp)) {
                Text(order.order_number, style = MaterialTheme.typography.displayMedium, color = MpingeColors.Ink)
                Text(
                    "Placed ${formatDate(order.created_at)}",
                    style = MaterialTheme.typography.labelSmall,
                    color = MpingeColors.InkMuted,
                )
                OrderStatusChip(status = order.status)
            }
        }

        item { TimelineSection(order = order) }

        item {
            Column(verticalArrangement = Arrangement.spacedBy(12.dp)) {
                Text("Pieces", style = MaterialTheme.typography.titleLarge, color = MpingeColors.Ink)
                order.items.forEach { item ->
                    Row(horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                        ProductImage(
                            url = item.image_snapshot,
                            contentDescription = item.title_snapshot,
                            modifier = Modifier.width(64.dp).height(84.dp),
                        )
                        Column(modifier = Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(2.dp)) {
                            Text(item.title_snapshot, style = MaterialTheme.typography.titleMedium, color = MpingeColors.Ink)
                            Text(
                                "${item.size_snapshot} · ${item.color_snapshot} · ×${item.quantity}",
                                style = MaterialTheme.typography.labelSmall,
                                color = MpingeColors.InkMuted,
                            )
                            Text(formatZAR(item.line_total), style = MaterialTheme.typography.bodyLarge, color = MpingeColors.Rose)
                        }
                    }
                }
                HorizontalDivider(color = MpingeColors.Border)
                TotalRow("Subtotal", formatZAR(order.subtotal))
                TotalRow("Delivery", if (order.shipping == 0f) "Complimentary" else formatZAR(order.shipping))
                TotalRow("Total", formatZAR(order.total), emphasis = true)
            }
        }

        item { ShippingSection(order = order) }

        if (order.status == "pending" || order.status == "paid") {
            item {
                OutlinedButton(
                    onClick = onCancel,
                    enabled = !state.busy,
                    modifier = Modifier.fillMaxWidth(),
                ) { Text("Cancel order", color = MpingeColors.Rose) }
            }
        }

        item { DisputeSection(order = order, onOpen = { disputeOpen = true }) }

        item {
            Text("Concierge", style = MaterialTheme.typography.titleLarge, color = MpingeColors.Ink)
            Text(
                "Messages are end-to-end encrypted at rest.",
                style = MaterialTheme.typography.labelSmall,
                color = MpingeColors.InkMuted,
            )
        }

        if (state.chat.isEmpty()) {
            item {
                Text(
                    "No messages yet. Ask about sizing, delivery or alterations.",
                    style = MaterialTheme.typography.bodyMedium,
                    color = MpingeColors.InkMuted,
                )
            }
        } else {
            items(state.chat, key = { it.id }) { message -> ChatBubble(message = message) }
        }

        state.message?.let { note ->
            item {
                Text(note, style = MaterialTheme.typography.bodyMedium, color = MpingeColors.RoseHover)
            }
        }

        item {
            Row(
                verticalAlignment = Alignment.CenterVertically,
                horizontalArrangement = Arrangement.spacedBy(8.dp),
                modifier = Modifier.fillMaxWidth().padding(bottom = 24.dp),
            ) {
                OutlinedTextField(
                    value = draft,
                    onValueChange = { draft = it },
                    placeholder = { Text("Write to the atelier…") },
                    modifier = Modifier.weight(1f),
                    keyboardOptions = KeyboardOptions(imeAction = ImeAction.Send),
                    maxLines = 3,
                )
                IconButton(
                    enabled = draft.isNotBlank() && !state.busy,
                    onClick = {
                        onSend(draft)
                        draft = ""
                    },
                ) {
                    Icon(Icons.AutoMirrored.Outlined.Send, contentDescription = "Send", tint = MpingeColors.Rose)
                }
            }
        }
    }

    if (disputeOpen) {
        DisputeDialog(
            busy = state.busy,
            onDismiss = { disputeOpen = false },
            onSubmit = { reason, note ->
                disputeOpen = false
                onDispute(reason, note)
            },
        )
    }
}

@Composable
private fun TimelineSection(order: Order) {
    val reached = listOfNotNull(order.status, order.delivery?.status)
    val furthest = Timeline.indexOfLast { (status, _) -> status in reached }.coerceAtLeast(0)
    val cancelled = order.status == "cancelled"

    Column(verticalArrangement = Arrangement.spacedBy(10.dp)) {
        if (cancelled) {
            Text("This order was cancelled.", style = MaterialTheme.typography.titleMedium, color = MpingeColors.InkMuted)
        } else {
            Timeline.forEachIndexed { index, (_, label) ->
                val done = index <= furthest
                Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                    Box(
                        modifier = Modifier
                            .size(8.dp)
                            .background(if (done) MpingeColors.Rose else MpingeColors.BorderStrong, CircleShape),
                    )
                    Text(
                        label,
                        style = MaterialTheme.typography.bodyMedium,
                        color = if (done) MpingeColors.Ink else MpingeColors.InkMuted,
                    )
                }
            }
        }

        val updates = order.delivery?.status_updates.orEmpty()
        if (updates.isNotEmpty()) {
            HorizontalDivider(color = MpingeColors.Border)
            updates.takeLast(3).reversed().forEach { update ->
                val status = runCatching { update["status"]?.jsonPrimitive?.content }.getOrNull()
                val note = runCatching { update["note"]?.jsonPrimitive?.content }.getOrNull()
                val at = runCatching { update["at"]?.jsonPrimitive?.content }.getOrNull()
                Column(verticalArrangement = Arrangement.spacedBy(2.dp)) {
                    Text(
                        (status ?: "update").replace('_', ' ').replaceFirstChar { it.uppercase() },
                        style = MaterialTheme.typography.labelSmall,
                        color = MpingeColors.Rose,
                    )
                    note?.let { Text(it, style = MaterialTheme.typography.bodyMedium, color = MpingeColors.InkSoft) }
                    at?.let { Text(formatDateTime(it), style = MaterialTheme.typography.labelSmall, color = MpingeColors.InkMuted) }
                }
            }
        }
    }
}

@Composable
private fun ShippingSection(order: Order) {
    val snapshot = order.shipping_snapshot
    fun field(key: String): String? =
        runCatching { snapshot?.get(key)?.jsonPrimitive?.content }.getOrNull()?.takeIf { it.isNotBlank() && it != "null" }

    val line1 = field("line1")
    val city = field("city")
    val postal = field("postal")
    val formatted = field("formatted")

    if (line1 == null && formatted == null && order.google_maps_url == null && order.osm_url == null) return

    Column(verticalArrangement = Arrangement.spacedBy(4.dp)) {
        Text("Delivery", style = MaterialTheme.typography.titleLarge, color = MpingeColors.Ink)
        field("recipient_name")?.let { Text(it, style = MaterialTheme.typography.bodyLarge, color = MpingeColors.InkSoft) }
        (formatted ?: listOfNotNull(line1, city, postal).joinToString(", ").takeIf { it.isNotEmpty() })?.let {
            Text(it, style = MaterialTheme.typography.bodyLarge, color = MpingeColors.InkSoft)
        }
        order.delivery?.reference?.let {
            Text("Tracking · $it", style = MaterialTheme.typography.labelSmall, color = MpingeColors.InkMuted)
        }
        Row(horizontalArrangement = Arrangement.spacedBy(12.dp)) {
            order.google_maps_url?.let {
                TextButton(onClick = { openUrl(it) }) { Text("Open in Maps", color = MpingeColors.Rose) }
            }
            order.osm_url?.let {
                TextButton(onClick = { openUrl(it) }) { Text("OpenStreetMap", color = MpingeColors.Rose) }
            }
        }
    }
}

@Composable
private fun DisputeSection(order: Order, onOpen: () -> Unit) {
    Column(verticalArrangement = Arrangement.spacedBy(6.dp)) {
        Text("Disputes", style = MaterialTheme.typography.titleLarge, color = MpingeColors.Ink)
        if (order.disputes.isEmpty()) {
            Text(
                "Something not right? Open a dispute and our concierge will respond.",
                style = MaterialTheme.typography.bodyMedium,
                color = MpingeColors.InkMuted,
            )
            TextButton(onClick = onOpen) { Text("Open a dispute", color = MpingeColors.Rose) }
        } else {
            order.disputes.forEach { dispute ->
                Column {
                    Text(
                        "${dispute.reason} · ${dispute.status.uppercase()}",
                        style = MaterialTheme.typography.labelSmall,
                        color = MpingeColors.Rose,
                    )
                    dispute.note?.let { Text(it, style = MaterialTheme.typography.bodyMedium, color = MpingeColors.InkSoft) }
                    dispute.resolution?.let {
                        Text(
                            "Resolution: $it${dispute.refund_amount?.let { amount -> " · ${formatZAR(amount)}" } ?: ""}",
                            style = MaterialTheme.typography.labelSmall,
                            color = MpingeColors.InkMuted,
                        )
                    }
                }
            }
        }
    }
}

@Composable
private fun ChatBubble(message: ChatMessage) {
    val fromStaff = message.sender_role != "customer"
    Column(
        modifier = Modifier.fillMaxWidth(),
        horizontalAlignment = if (fromStaff) Alignment.Start else Alignment.End,
    ) {
        Text(
            "${message.sender_name} · ${formatDateTime(message.created_at)}",
            style = MaterialTheme.typography.labelSmall,
            color = MpingeColors.InkMuted,
        )
        Text(
            text = message.body,
            style = MaterialTheme.typography.bodyMedium,
            color = MpingeColors.Ink,
            modifier = Modifier
                .padding(top = 2.dp)
                .background(
                    if (fromStaff) MpingeColors.Stone else MpingeColors.BlushSoft,
                    androidx.compose.foundation.shape.RoundedCornerShape(MpingeDimens.CardRadius),
                )
                .padding(10.dp),
        )
    }
}

@Composable
private fun DisputeDialog(busy: Boolean, onDismiss: () -> Unit, onSubmit: (String, String) -> Unit) {
    var reason by remember { mutableStateOf("") }
    var note by remember { mutableStateOf("") }
    AlertDialog(
        onDismissRequest = onDismiss,
        title = { Text("Open a dispute", style = MaterialTheme.typography.headlineMedium) },
        text = {
            Column(verticalArrangement = Arrangement.spacedBy(10.dp)) {
                OutlinedTextField(
                    value = reason,
                    onValueChange = { reason = it },
                    label = { Text("Reason") },
                    modifier = Modifier.fillMaxWidth(),
                    singleLine = true,
                )
                OutlinedTextField(
                    value = note,
                    onValueChange = { note = it },
                    label = { Text("Details (optional)") },
                    modifier = Modifier.fillMaxWidth(),
                )
            }
        },
        confirmButton = {
            Button(
                enabled = reason.isNotBlank() && !busy,
                onClick = { onSubmit(reason, note) },
                colors = ButtonDefaults.buttonColors(containerColor = MpingeColors.Rose),
            ) { Text("Submit") }
        },
        dismissButton = { TextButton(onClick = onDismiss) { Text("Cancel") } },
    )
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
