package com.mpinge.boutique.ui.checkout

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.selection.selectable
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.outlined.ArrowBack
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.RadioButton
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Text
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
import androidx.compose.ui.unit.dp
import com.mpinge.boutique.data.api.MpingeApi
import com.mpinge.boutique.data.api.resolveBackendUrl
import com.mpinge.boutique.data.api.dto.CheckoutResult
import com.mpinge.boutique.data.api.dto.PepStore
import com.mpinge.boutique.data.session.AuthSession
import com.mpinge.boutique.design.MpingeColors
import com.mpinge.boutique.design.MpingeDimens
import com.mpinge.boutique.design.components.MapStore
import com.mpinge.boutique.design.components.StoreMap
import com.mpinge.boutique.design.formatZAR
import com.mpinge.boutique.util.openUrl

private data class PaymentOption(val id: String, val label: String, val note: String)

// Exactly two rails, matching the backend: card via Stripe, instant EFT via
// Ozow. M-Pesa and the sandbox "pay in store" option are not rails and the
// server rejects them.
private val PaymentOptions = listOf(
    PaymentOption("stripe", "Card · Stripe", "Secure card payment in ZAR."),
    PaymentOption("ozow", "Instant EFT · Ozow", "Pay from your bank via Ozow."),
)

private const val ATELIER_LAT = -30.4167
private const val ATELIER_LNG = 30.6667

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun CheckoutScreen(
    api: MpingeApi,
    session: AuthSession,
    onBack: () -> Unit,
    onOrderPlaced: () -> Unit,
) {
    val viewModel: CheckoutViewModel = remember { CheckoutViewModel(api) }
    val state = viewModel.state.collectAsState().value
    val orderStatus = viewModel.orderStatus.collectAsState().value

    var originLat by remember { mutableStateOf(ATELIER_LAT) }
    var originLng by remember { mutableStateOf(ATELIER_LNG) }
    var stores by remember { mutableStateOf<List<PepStore>>(emptyList()) }
    var selectedStore by remember { mutableStateOf<PepStore?>(null) }
    var payment by remember { mutableStateOf(PaymentOptions.first().id) }
    var phone by remember { mutableStateOf(session.user.value?.phone ?: "") }
    var notes by remember { mutableStateOf("") }

    LaunchedEffect(originLat, originLng) {
        val nearest = runCatching {
            api.pepStores(lat = originLat.toFloat(), lng = originLng.toFloat(), radiusKm = 500f)
        }.getOrDefault(emptyList())
        stores = nearest
        if (selectedStore == null) selectedStore = nearest.firstOrNull()
    }

    Scaffold(
        containerColor = MpingeColors.Canvas,
        topBar = {
            TopAppBar(
                title = { Text("Checkout", style = MaterialTheme.typography.headlineMedium) },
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
            is CheckoutState.Placed -> Confirmation(
                result = current.result,
                orderStatus = orderStatus,
                onCheckStatus = { viewModel.refreshOrderStatus(current.result.order_id) },
                onDone = onOrderPlaced,
            )
            else -> Column(
                modifier = Modifier
                    .fillMaxSize()
                    .padding(padding)
                    .verticalScroll(rememberScrollState())
                    .padding(horizontal = MpingeDimens.Gutter),
                verticalArrangement = Arrangement.spacedBy(12.dp),
            ) {
                Text("Delivery", style = MaterialTheme.typography.titleLarge, color = MpingeColors.Ink)
                Text(
                    "Collect from your nearest PEP PAXI point.",
                    style = MaterialTheme.typography.bodyMedium,
                    color = MpingeColors.InkMuted,
                )

                StoreMap(
                    stores = stores.map { MapStore(it.id, it.name, it.lat.toDouble(), it.lng.toDouble()) },
                    selectedStoreId = selectedStore?.id,
                    latitude = originLat,
                    longitude = originLng,
                    onCenterChanged = { lat, lng ->
                        originLat = lat
                        originLng = lng
                    },
                    onStoreSelected = { id -> selectedStore = stores.firstOrNull { it.id == id } },
                    modifier = Modifier.fillMaxWidth().height(220.dp),
                )
                Text(
                    "Drag the map to your area · tap a point to select it. The nearest PEP PAXI points update below.",
                    style = MaterialTheme.typography.labelSmall,
                    color = MpingeColors.InkMuted,
                )

                selectedStore?.let { store ->
                    Text("SELECTED", style = MaterialTheme.typography.labelSmall, color = MpingeColors.Rose)
                    Text(store.name, style = MaterialTheme.typography.titleMedium, color = MpingeColors.Ink)
                    Text(store.oneLineAddress, style = MaterialTheme.typography.bodyMedium, color = MpingeColors.InkSoft)
                    store.hours?.let { Text(it, style = MaterialTheme.typography.labelSmall, color = MpingeColors.InkMuted) }
                }

                if (stores.isNotEmpty()) {
                    Text("NEAREST PEP PAXI POINTS", style = MaterialTheme.typography.labelSmall, color = MpingeColors.InkMuted)
                    stores.take(6).forEach { store ->
                        Row(
                            modifier = Modifier
                                .fillMaxWidth()
                                .selectable(
                                    selected = selectedStore?.id == store.id,
                                    onClick = { selectedStore = store },
                                )
                                .padding(vertical = 4.dp),
                            verticalAlignment = Alignment.CenterVertically,
                        ) {
                            RadioButton(
                                selected = selectedStore?.id == store.id,
                                onClick = { selectedStore = store },
                            )
                            Column(modifier = Modifier.padding(start = 8.dp)) {
                                Text(store.name, style = MaterialTheme.typography.titleMedium, color = MpingeColors.Ink)
                                Text(
                                    buildString {
                                        append("${store.city}, ${store.province}")
                                        store.distance_km?.let { append(" · ${it} km") }
                                    },
                                    style = MaterialTheme.typography.labelSmall,
                                    color = MpingeColors.InkMuted,
                                )
                            }
                        }
                    }
                }

                HorizontalDivider(color = MpingeColors.Border, modifier = Modifier.padding(vertical = 6.dp))
                Text("Payment", style = MaterialTheme.typography.titleLarge, color = MpingeColors.Ink)
                PaymentOptions.forEach { option ->
                    Row(
                        modifier = Modifier
                            .fillMaxWidth()
                            .selectable(selected = payment == option.id, onClick = { payment = option.id })
                            .padding(vertical = 6.dp),
                        verticalAlignment = Alignment.CenterVertically,
                    ) {
                        RadioButton(selected = payment == option.id, onClick = { payment = option.id })
                        Column(modifier = Modifier.padding(start = 8.dp)) {
                            Text(option.label, style = MaterialTheme.typography.titleMedium, color = MpingeColors.Ink)
                            Text(option.note, style = MaterialTheme.typography.bodyMedium, color = MpingeColors.InkMuted)
                        }
                    }
                }

                OutlinedTextField(phone, { phone = it }, label = { Text("Phone (for delivery updates)") }, singleLine = true, modifier = Modifier.fillMaxWidth())
                OutlinedTextField(notes, { notes = it }, label = { Text("Order notes (optional)") }, modifier = Modifier.fillMaxWidth())

                if (state is CheckoutState.Failure) {
                    Text(state.message, style = MaterialTheme.typography.bodyMedium, color = MpingeColors.RoseHover)
                }

                Button(
                    modifier = Modifier.fillMaxWidth().padding(vertical = 16.dp),
                    enabled = state !is CheckoutState.Placing && selectedStore != null,
                    onClick = {
                        selectedStore?.let { viewModel.placeOrder(it, payment, phone, notes) }
                    },
                    colors = ButtonDefaults.buttonColors(containerColor = MpingeColors.Rose),
                ) {
                    Text(
                        if (state is CheckoutState.Placing) "Placing order…" else "Place order",
                        style = MaterialTheme.typography.labelLarge,
                    )
                }
            }
        }
    }
}

@Composable
private fun Confirmation(
    result: CheckoutResult,
    orderStatus: String?,
    onCheckStatus: () -> Unit,
    onDone: () -> Unit,
) {
    LaunchedEffect(result.order_id) { onCheckStatus() }

    Column(
        modifier = Modifier
            .fillMaxSize()
            .padding(MpingeDimens.Gutter),
        verticalArrangement = Arrangement.spacedBy(12.dp),
    ) {
        Text("Thank you", style = MaterialTheme.typography.displayMedium, color = MpingeColors.Ink)
        Text(
            "Order ${result.order_number} · ${formatZAR(result.total)}",
            style = MaterialTheme.typography.titleMedium,
            color = MpingeColors.Ink,
        )
        Text(
            result.message ?: result.warning ?: "Your order has been placed.",
            style = MaterialTheme.typography.bodyLarge,
            color = MpingeColors.InkSoft,
        )
        orderStatus?.let {
            Text(
                "Payment status · ${it.replace('_', ' ').uppercase()}",
                style = MaterialTheme.typography.labelSmall,
                color = if (it == "paid") MpingeColors.Rose else MpingeColors.InkMuted,
            )
        }
        result.checkout_url?.let { url ->
            Button(
                // The sandbox provider returns a backend-relative path
                // ("/checkout/ozow/{reference}") that no external browser can
                // open, so resolve it against the API origin first. Real Ozow
                // returns an absolute URL, which resolveBackendUrl leaves alone.
                onClick = { openUrl(resolveBackendUrl(url) ?: url) },
                colors = ButtonDefaults.buttonColors(containerColor = MpingeColors.Rose),
            ) { Text("Continue to payment") }
        }
        androidx.compose.material3.TextButton(onClick = onCheckStatus) {
            Text("Check payment status", color = MpingeColors.Rose)
        }
        Button(onClick = onDone) { Text("Back to the boutique") }
    }
}
