package com.mpinge.boutique.ui.wishlist

import androidx.lifecycle.ViewModel
import com.mpinge.boutique.data.api.MpingeApi
import com.mpinge.boutique.data.api.dto.Product
import com.mpinge.boutique.data.local.WishlistStore
import kotlinx.coroutines.CoroutineDispatcher
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.launch

sealed interface WishlistState {
    data object Loading : WishlistState
    data class Success(val products: List<Product>) : WishlistState
    data class Failure(val message: String) : WishlistState
}

class WishlistViewModel(
    private val api: MpingeApi,
    private val store: WishlistStore,
    private val dispatcher: CoroutineDispatcher = Dispatchers.Main,
) : ViewModel() {

    private val scope = CoroutineScope(SupervisorJob())
    private val _state = MutableStateFlow<WishlistState>(WishlistState.Loading)
    val state: StateFlow<WishlistState> = _state.asStateFlow()

    init {
        scope.launch(dispatcher) {
            store.slugs.collect { slugs -> load(slugs) }
        }
    }

    private suspend fun load(slugs: Set<String>) {
        if (slugs.isEmpty()) {
            _state.value = WishlistState.Success(emptyList())
            return
        }
        _state.value = try {
            val products = slugs.mapNotNull { slug ->
                runCatching { api.getProduct(slug) }.getOrNull()
            }
            WishlistState.Success(products)
        } catch (e: Exception) {
            WishlistState.Failure(e.message ?: "Failed to load wishlist")
        }
    }
}
