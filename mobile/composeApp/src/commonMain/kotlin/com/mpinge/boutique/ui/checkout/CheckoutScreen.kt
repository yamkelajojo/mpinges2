package com.mpinge.boutique.ui.checkout

import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.selection.selectable
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.outlined.ArrowBack
import androidx.compose.material3.AlertDialog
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
import androidx.compose.ui.unit.dp
import com.mpinge.boutique.data.api.MpingeApi
import com.mpinge.boutique.data.api.dto.Address
import com.mpinge.boutique.data.api.dto.CheckoutResult
import com.mpinge.boutique.data.api.dto.PepStore
import com.mpinge.boutique.data.session.AuthSession
import com.mpinge.boutique.design.MpingeColors
import com.mpinge.boutique.design.MpingeDimens
import com.mpinge.boutique.design.components.MapPinPicker
import com.mpinge.boutique.design.formatZAR
import com.mpinge.boutique.util.openUrl

private data class PaymentOption(val id: String, val label: String, val note: String)

private val PaymentOptions = listOf(
    PaymentOption("stripe", "Card · Stripe", "Secure card payment in ZAR."),
    PaymentOption("ozow", "Instant EFT · Ozow", "Pay from your bank via Ozow."),
    PaymentOption("m-pesa", "M-Pesa", "A payment instruction is shown after placing your order."),
    PaymentOption("mock", "Pay in store (sandbox)", "Order is saved as pending for reconciliation."),
)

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

    var recipient by remember { mutableStateOf(session.user.value?.name ?: "") }
    var phone by remember { mutableStateOf(session.user.value?.phone ?: "") }
    var line1 by remember { mutableStateOf("") }
    var city by remember { mutableStateOf("") }
    var province by remember { mutableStateOf("") }
    var postal by remember { mutableStateOf("") }
    var notes by remember { mutableStateOf("") }
    var payment by remember { mutableStateOf(PaymentOptions.first().id) }
    var pepStore by remember { mutableStateOf<PepStore?>(null) }
    var storePickerOpen by remember { mutableStateOf(false) }
    var savedAddresses by remember { mutableStateOf<List<Address>>(emptyList()) }
    var selectedAddressId by remember { mutableStateOf<Int?>(null) }
    var pinLat by remember { mutableStateOf<Double?>(null) }
    var pinLng by remember { mutableStateOf<Double?>(null) }

    LaunchedEffect(Unit) {
        savedAddresses = runCatching { api.listAddresses() }.getOrDefault(emptyList())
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

                if (pepStore != null) {
                    StoreSummary(store = pepStore!!, onChange = { storePickerOpen = true }, onClear = { pepStore = null })
                } else {
                    TextButton(onClick = { storePickerOpen = true }, contentPadding = androidx.compose.foundation.layout.PaddingValues(0.dp)) {
                        Text("Collect at a PEP PAXI point instead", color = MpingeColors.Rose)
                    }
                    if (savedAddresses.isNotEmpty()) {
                        Text("SAVED ADDRESSES", style = MaterialTheme.typography.labelSmall, color = MpingeColors.InkMuted)
                        savedAddresses.forEach { saved ->
                            Row(
                                modifier = Modifier
                                    .fillMaxWidth()
                                    .selectable(
                                        selected = selectedAddressId == saved.id,
                                        onClick = { selectedAddressId = saved.id },
                                    )
                                    .padding(vertical = 4.dp),
                                verticalAlignment = Alignment.CenterVertically,
                            ) {
                                RadioButton(
                                    selected = selectedAddressId == saved.id,
                                    onClick = { selectedAddressId = saved.id },
                                )
                                Column(modifier = Modifier.padding(start = 8.dp)) {
                                    Text(
                                        saved.label ?: "Address",
                                        style = MaterialTheme.typography.titleMedium,
                                        color = MpingeColors.Ink,
                                    )
                                    Text(saved.oneLine, style = MaterialTheme.typography.bodyMedium, color = MpingeColors.InkMuted)
                                }
                            }
                        }
                        TextButton(
                            onClick = { selectedAddressId = null },
                            contentPadding = androidx.compose.foundation.layout.PaddingValues(0.dp),
                        ) {
                            Text(
                                if (selectedAddressId == null) "Using a new address" else "Use a new address instead",
                                color = MpingeColors.Rose,
                            )
                        }
                    }
                    if (selectedAddressId == null) {
                        MapPinPicker(
                            latitude = -26.1512,
                            longitude = 28.0413,
                            onCenterChanged = { lat, lng ->
                                pinLat = lat
                                pinLng = lng
                            },
                            modifier = Modifier.fillMaxWidth().height(180.dp),
                        )
                        Text(
                            "Drag the map to place your delivery pin.",
                            style = MaterialTheme.typography.labelSmall,
                            color = MpingeColors.InkMuted,
                        )
                        OutlinedTextField(recipient, { recipient = it }, label = { Text("Recipient") }, singleLine = true, modifier = Modifier.fillMaxWidth())
                        OutlinedTextField(phone, { phone = it }, label = { Text("Phone") }, singleLine = true, modifier = Modifier.fillMaxWidth())
                        OutlinedTextField(line1, { line1 = it }, label = { Text("Street address") }, singleLine = true, modifier = Modifier.fillMaxWidth())
                        OutlinedTextField(city, { city = it }, label = { Text("City") }, singleLine = true, modifier = Modifier.fillMaxWidth())
                        OutlinedTextField(province, { province = it }, label = { Text("Province") }, singleLine = true, modifier = Modifier.fillMaxWidth())
                        OutlinedTextField(postal, { postal = it }, label = { Text("Postal code") }, singleLine = true, modifier = Modifier.fillMaxWidth())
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

                OutlinedTextField(notes, { notes = it }, label = { Text("Order notes (optional)") }, modifier = Modifier.fillMaxWidth())

                if (state is CheckoutState.Failure) {
                    Text(state.message, style = MaterialTheme.typography.bodyMedium, color = MpingeColors.RoseHover)
                }

                val addressReady = line1.isNotBlank() && city.isNotBlank() && postal.isNotBlank()
                Button(
                    modifier = Modifier.fillMaxWidth().padding(vertical = 16.dp),
                    enabled = state !is CheckoutState.Placing &&
                        (pepStore != null || selectedAddressId != null || addressReady),
                    onClick = {
                        viewModel.placeOrder(
                            recipient, phone, line1, city, province, postal, payment, notes,
                            pepStore = pepStore,
                            addressId = selectedAddressId,
                            pinLat = pinLat,
                            pinLng = pinLng,
                        )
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

    if (storePickerOpen) {
        StorePickerDialog(
            api = api,
            originLat = pinLat,
            originLng = pinLng,
            onDismiss = { storePickerOpen = false },
            onSelect = {
                pepStore = it
                storePickerOpen = false
            },
        )
    }
}

@Composable
private fun StoreSummary(store: PepStore, onChange: () -> Unit, onClear: () -> Unit) {
    Column(
        modifier = Modifier
            .fillMaxWidth()
            .padding(vertical = 4.dp),
        verticalArrangement = Arrangement.spacedBy(2.dp),
    ) {
        Text(store.name, style = MaterialTheme.typography.titleMedium, color = MpingeColors.Ink)
        Text(store.oneLineAddress, style = MaterialTheme.typography.bodyMedium, color = MpingeColors.InkSoft)
        store.hours?.let { Text(it, style = MaterialTheme.typography.labelSmall, color = MpingeColors.InkMuted) }
        Row(horizontalArrangement = Arrangement.spacedBy(12.dp)) {
            TextButton(onClick = onChange) { Text("Change", color = MpingeColors.Rose) }
            TextButton(onClick = onClear) { Text("Use my address", color = MpingeColors.InkMuted) }
        }
    }
}

@Composable
private fun StorePickerDialog(
    api: MpingeApi,
    originLat: Double?,
    originLng: Double?,
    onDismiss: () -> Unit,
    onSelect: (PepStore) -> Unit,
) {
    var stores by remember { mutableStateOf<List<PepStore>>(emptyList()) }
    var loading by remember { mutableStateOf(true) }
    var query by remember { mutableStateOf("") }

    LaunchedEffect(originLat, originLng) {
        loading = true
        stores = runCatching {
            api.pepStores(lat = originLat?.toFloat(), lng = originLng?.toFloat())
        }.getOrDefault(emptyList())
        loading = false
    }

    val filtered = remember(stores, query) {
        if (query.isBlank()) stores
        else stores.filter {
            it.name.contains(query, ignoreCase = true) || it.city.contains(query, ignoreCase = true) ||
                it.province.contains(query, ignoreCase = true)
        }
    }

    AlertDialog(
        onDismissRequest = onDismiss,
        title = { Text("Choose a PEP PAXI point", style = MaterialTheme.typography.headlineMedium) },
        text = {
            Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                OutlinedTextField(
                    value = query,
                    onValueChange = { query = it },
                    label = { Text("Search by city or store") },
                    singleLine = true,
                    modifier = Modifier.fillMaxWidth(),
                )
                when {
                    loading -> Text("Finding points…", style = MaterialTheme.typography.bodyMedium, color = MpingeColors.InkMuted)
                    filtered.isEmpty() -> Text("No PEP PAXI points match.", style = MaterialTheme.typography.bodyMedium, color = MpingeColors.InkMuted)
                    else -> LazyColumn(modifier = Modifier.heightIn(max = 360.dp)) {
                        items(filtered, key = { it.id }) { store ->
                            Column(
                                modifier = Modifier
                                    .fillMaxWidth()
                                    .clickable { onSelect(store) }
                                    .padding(vertical = 8.dp),
                            ) {
                                Text(store.name, style = MaterialTheme.typography.titleMedium, color = MpingeColors.Ink)
                                Text(
                                    buildString {
                                        append("${store.city}, ${store.province}")
                                        store.distance_km?.let { append(" · ${it} km away") }
                                    },
                                    style = MaterialTheme.typography.labelSmall,
                                    color = MpingeColors.InkMuted,
                                )
                            }
                            HorizontalDivider(color = MpingeColors.Border)
                        }
                    }
                }
            }
        },
        confirmButton = { TextButton(onClick = onDismiss) { Text("Close") } },
    )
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
                onClick = { openUrl(url) },
                colors = ButtonDefaults.buttonColors(containerColor = MpingeColors.Rose),
            ) { Text("Continue to payment") }
        }
        TextButton(onClick = onCheckStatus) { Text("Check payment status", color = MpingeColors.Rose) }
        Button(onClick = onDone) { Text("Back to the boutique") }
    }
}
