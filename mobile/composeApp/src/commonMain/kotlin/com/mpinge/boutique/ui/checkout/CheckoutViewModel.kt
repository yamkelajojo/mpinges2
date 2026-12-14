package com.mpinge.boutique.ui.checkout

import androidx.lifecycle.ViewModel
import com.mpinge.boutique.data.api.MpingeApi
import com.mpinge.boutique.data.api.dto.Address
import com.mpinge.boutique.data.api.dto.CheckoutRequest
import com.mpinge.boutique.data.api.dto.CheckoutResult
import com.mpinge.boutique.data.api.dto.PepStore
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

    private val _orderStatus = MutableStateFlow<String?>(null)
    val orderStatus: StateFlow<String?> = _orderStatus.asStateFlow()

    /** Polls the order after returning from the hosted payment page. */
    fun refreshOrderStatus(orderId: Int) {
        scope.launch(dispatcher) {
            _orderStatus.value = runCatching { api.getOrder(orderId).status }.getOrNull()
        }
    }

    fun placeOrder(
        recipient: String,
        phone: String,
        line1: String,
        city: String,
        province: String,
        postal: String,
        paymentMethod: String,
        notes: String,
        pepStore: PepStore? = null,
        addressId: Int? = null,
        pinLat: Double? = null,
        pinLng: Double? = null,
    ) {
        if (_state.value is CheckoutState.Placing) return
        scope.launch(dispatcher) {
            _state.value = CheckoutState.Placing
            _state.value = try {
                val result = api.checkout(
                    CheckoutRequest(
                        address = if (pepStore == null && addressId == null) {
                            Address(
                                recipient_name = recipient.ifBlank { null },
                                phone = phone.ifBlank { null },
                                line1 = line1,
                                city = city,
                                state = province.ifBlank { null },
                                postal = postal,
                                lat = pinLat?.toFloat(),
                                lng = pinLng?.toFloat(),
                            )
                        } else {
                            null
                        },
                        address_id = addressId,
                        payment_method = paymentMethod,
                        phone = phone.ifBlank { null },
                        notes = notes.ifBlank { null },
                        pep_store_id = pepStore?.id,
                        pep_store_name = pepStore?.name,
                        pep_store_address = pepStore?.oneLineAddress,
                        pep_store_lat = pepStore?.lat,
                        pep_store_lng = pepStore?.lng,
                    ),
                )
                CheckoutState.Placed(result)
            } catch (e: Exception) {
                CheckoutState.Failure(e.message ?: "We couldn't place your order")
            }
        }
    }
}
