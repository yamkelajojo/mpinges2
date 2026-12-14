package com.mpinge.boutique.ui.orders

import androidx.lifecycle.ViewModel
import com.mpinge.boutique.data.api.MpingeApi
import com.mpinge.boutique.data.api.dto.Order
import kotlinx.coroutines.CoroutineDispatcher
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.launch

sealed interface OrdersState {
    data object Loading : OrdersState
    data class Success(val orders: List<Order>) : OrdersState
    data class Failure(val message: String) : OrdersState
}

class OrdersViewModel(
    private val api: MpingeApi,
    private val dispatcher: CoroutineDispatcher = Dispatchers.Main,
) : ViewModel() {

    private val scope = CoroutineScope(SupervisorJob())
    private val _state = MutableStateFlow<OrdersState>(OrdersState.Loading)
    val state: StateFlow<OrdersState> = _state.asStateFlow()

    init {
        load()
    }

    fun load() {
        scope.launch(dispatcher) {
            _state.value = OrdersState.Loading
            _state.value = try {
                OrdersState.Success(api.listOrders())
            } catch (e: Exception) {
                OrdersState.Failure(e.message ?: "Failed to load your orders")
            }
        }
    }
}
