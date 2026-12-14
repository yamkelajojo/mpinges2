package com.mpinge.boutique.ui.bag

import androidx.lifecycle.ViewModel
import com.mpinge.boutique.data.api.MpingeApi
import com.mpinge.boutique.data.api.dto.Cart
import com.mpinge.boutique.data.session.CartCountStore
import kotlinx.coroutines.CoroutineDispatcher
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.launch

sealed interface BagState {
    data object Loading : BagState
    data class Ready(val cart: Cart) : BagState
    data class Failure(val message: String) : BagState
}

class BagViewModel(
    private val api: MpingeApi,
    private val cartCount: CartCountStore? = null,
    private val dispatcher: CoroutineDispatcher = Dispatchers.Main,
) : ViewModel() {

    private val scope = CoroutineScope(SupervisorJob())
    private val _state = MutableStateFlow<BagState>(BagState.Loading)
    val state: StateFlow<BagState> = _state.asStateFlow()

    init {
        refresh()
    }

    fun refresh() {
        scope.launch(dispatcher) {
            _state.value = BagState.Loading
            _state.value = try {
                val cart = api.getCart()
                cartCount?.update(cart)
                BagState.Ready(cart)
            } catch (e: Exception) {
                BagState.Failure(e.message ?: "Failed to load your bag")
            }
        }
    }

    fun setQuantity(itemId: Int, quantity: Int) = mutate { api.updateCartItem(itemId, quantity) }

    fun remove(itemId: Int) = mutate { api.removeCartItem(itemId) }

    fun clear() = mutate { api.clearCart() }

    private fun mutate(block: suspend () -> Cart) {
        scope.launch(dispatcher) {
            _state.value = try {
                val cart = block()
                cartCount?.update(cart)
                BagState.Ready(cart)
            } catch (e: Exception) {
                BagState.Failure(e.message ?: "Something went wrong")
            }
        }
    }
}
