package com.mpinge.boutique.ui.checkout

import androidx.lifecycle.ViewModel
import com.mpinge.boutique.data.api.MpingeApi
import com.mpinge.boutique.data.api.dto.Address
import com.mpinge.boutique.data.api.dto.CheckoutRequest
import com.mpinge.boutique.data.api.dto.CheckoutResult
import kotlinx.coroutines.CoroutineDispatcher
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.launch

sealed interface CheckoutState {
    data object Idle : CheckoutState
    data object Placing : CheckoutState
    data class Placed(val result: CheckoutResult) : CheckoutState
    data class Failure(val message: String) : CheckoutState
}

class CheckoutViewModel(
    private val api: MpingeApi,
    private val dispatcher: CoroutineDispatcher = Dispatchers.Main,
) : ViewModel() {

    private val scope = CoroutineScope(SupervisorJob())
    private val _state = MutableStateFlow<CheckoutState>(CheckoutState.Idle)
    val state: StateFlow<CheckoutState> = _state.asStateFlow()

    fun placeOrder(
        recipient: String,
        phone: String,
        line1: String,
        city: String,
        province: String,
        postal: String,
        paymentMethod: String,
        notes: String,
    ) {
        if (_state.value is CheckoutState.Placing) return
        scope.launch(dispatcher) {
            _state.value = CheckoutState.Placing
            _state.value = try {
                val result = api.checkout(
                    CheckoutRequest(
                        address = Address(
                            recipient_name = recipient.ifBlank { null },
                            phone = phone.ifBlank { null },
                            line1 = line1,
                            city = city,
                            state = province.ifBlank { null },
                            postal = postal,
                        ),
                        payment_method = paymentMethod,
                        phone = phone.ifBlank { null },
                        notes = notes.ifBlank { null },
                    ),
                )
                CheckoutState.Placed(result)
            } catch (e: Exception) {
                CheckoutState.Failure(e.message ?: "We couldn't place your order")
            }
        }
    }
}
