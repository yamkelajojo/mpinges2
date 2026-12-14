package com.mpinge.boutique.ui.productdetail

import androidx.lifecycle.ViewModel
import com.mpinge.boutique.data.api.MpingeApi
import com.mpinge.boutique.data.api.dto.Product
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.launch
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.CoroutineDispatcher

sealed interface ProductDetailState {
    data object Loading : ProductDetailState
    data class Success(val product: Product) : ProductDetailState
    data class Failure(val message: String) : ProductDetailState
}

class ProductDetailViewModel(
    private val api: MpingeApi,
    private val slug: String,
    private val dispatcher: CoroutineDispatcher = Dispatchers.Main,
) : ViewModel() {

    private val scope = CoroutineScope(SupervisorJob())
    private val _state = MutableStateFlow<ProductDetailState>(ProductDetailState.Loading)
    val state: StateFlow<ProductDetailState> = _state.asStateFlow()

    init {
        scope.launch(dispatcher) { load() }
    }

    private fun load() {
        _state.value = ProductDetailState.Loading
        scope.launch(dispatcher) {
            try {
                val product = api.getProduct(slug)
                _state.value = ProductDetailState.Success(product)
            } catch (e: Exception) {
                _state.value = ProductDetailState.Failure(e.message ?: "Failed to load product")
            }
        }
    }
}
