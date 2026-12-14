package com.mpinge.boutique.ui.checkout

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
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
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import com.mpinge.boutique.data.api.MpingeApi
import com.mpinge.boutique.data.session.AuthSession
import com.mpinge.boutique.design.MpingeColors
import com.mpinge.boutique.design.MpingeDimens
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

    var recipient by remember { mutableStateOf(session.user.value?.name ?: "") }
    var phone by remember { mutableStateOf(session.user.value?.phone ?: "") }
    var line1 by remember { mutableStateOf("") }
    var city by remember { mutableStateOf("") }
    var province by remember { mutableStateOf("") }
    var postal by remember { mutableStateOf("") }
    var notes by remember { mutableStateOf("") }
    var payment by remember { mutableStateOf(PaymentOptions.first().id) }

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
                Text("Delivery details", style = MaterialTheme.typography.titleLarge, color = MpingeColors.Ink)
                OutlinedTextField(recipient, { recipient = it }, label = { Text("Recipient") }, singleLine = true, modifier = Modifier.fillMaxWidth())
                OutlinedTextField(phone, { phone = it }, label = { Text("Phone") }, singleLine = true, modifier = Modifier.fillMaxWidth())
                OutlinedTextField(line1, { line1 = it }, label = { Text("Street address") }, singleLine = true, modifier = Modifier.fillMaxWidth())
                OutlinedTextField(city, { city = it }, label = { Text("City") }, singleLine = true, modifier = Modifier.fillMaxWidth())
                OutlinedTextField(province, { province = it }, label = { Text("Province") }, singleLine = true, modifier = Modifier.fillMaxWidth())
                OutlinedTextField(postal, { postal = it }, label = { Text("Postal code") }, singleLine = true, modifier = Modifier.fillMaxWidth())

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

                Button(
                    modifier = Modifier.fillMaxWidth().padding(vertical = 16.dp),
                    enabled = state !is CheckoutState.Placing && line1.isNotBlank() && city.isNotBlank() && postal.isNotBlank(),
                    onClick = {
                        viewModel.placeOrder(recipient, phone, line1, city, province, postal, payment, notes)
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
private fun Confirmation(result: com.mpinge.boutique.data.api.dto.CheckoutResult, onDone: () -> Unit) {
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
        result.checkout_url?.let { url ->
            Button(
                onClick = { openUrl(url) },
                colors = ButtonDefaults.buttonColors(containerColor = MpingeColors.Rose),
            ) { Text("Continue to payment") }
        }
        Button(onClick = onDone) { Text("Back to the boutique") }
    }
}
