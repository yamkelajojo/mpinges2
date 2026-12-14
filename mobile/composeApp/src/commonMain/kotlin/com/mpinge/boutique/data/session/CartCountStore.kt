package com.mpinge.boutique.data.session

import com.mpinge.boutique.data.api.dto.Cart
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow

/** Shared bag item count for the bottom-bar badge. */
class CartCountStore {
    private val _count = MutableStateFlow(0)
    val count: StateFlow<Int> = _count.asStateFlow()

    fun update(cart: Cart) {
        _count.value = cart.item_count
    }

    fun clear() {
        _count.value = 0
    }
}
