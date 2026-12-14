package com.mpinge.boutique.ui.productdetail

import androidx.lifecycle.ViewModel
import com.mpinge.boutique.data.api.MpingeApi
import com.mpinge.boutique.data.api.dto.Cart
import com.mpinge.boutique.data.api.dto.Product
import com.mpinge.boutique.data.session.CartCountStore
import kotlinx.coroutines.CoroutineDispatcher
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.launch

sealed interface ProductDetailState {
    data object Loading : ProductDetailState
    data class Success(val product: Product) : ProductDetailState
    data class Failure(val message: String) : ProductDetailState
}

sealed interface AddToBagState {
    data object Idle : AddToBagState
    data object Adding : AddToBagState
    data object Added : AddToBagState
    data class Failed(val message: String) : AddToBagState
}

class ProductDetailViewModel(
    private val api: MpingeApi,
    private val slug: String,
    private val cartCount: CartCountStore? = null,
    private val dispatcher: CoroutineDispatcher = Dispatchers.Main,
) : ViewModel() {

    private val scope = CoroutineScope(SupervisorJob())
    private val _state = MutableStateFlow<ProductDetailState>(ProductDetailState.Loading)
    val state: StateFlow<ProductDetailState> = _state.asStateFlow()

    private val _selectedVariantId = MutableStateFlow<Int?>(null)
    val selectedVariantId: StateFlow<Int?> = _selectedVariantId.asStateFlow()

    private val _addState = MutableStateFlow<AddToBagState>(AddToBagState.Idle)
    val addState: StateFlow<AddToBagState> = _addState.asStateFlow()

    init {
        scope.launch(dispatcher) { load() }
    }

    private fun load() {
        _state.value = ProductDetailState.Loading
        scope.launch(dispatcher) {
            try {
                val product = api.getProduct(slug)
                _selectedVariantId.value = product.variants.firstOrNull { it.stock > 0 }?.id
                    ?: product.variants.firstOrNull()?.id
                _state.value = ProductDetailState.Success(product)
            } catch (e: Exception) {
                _state.value = ProductDetailState.Failure(e.message ?: "Failed to load product")
            }
        }
    }

    fun selectVariant(variantId: Int) {
        _selectedVariantId.value = variantId
    }

    fun addToBag() {
        val variantId = _selectedVariantId.value ?: return
        if (_addState.value is AddToBagState.Adding) return
        _addState.value = AddToBagState.Adding
        scope.launch(dispatcher) {
            try {
                val cart: Cart = api.addToCart(variantId, 1)
                cartCount?.update(cart)
                _addState.value = AddToBagState.Added
            } catch (e: Exception) {
                _addState.value = AddToBagState.Failed(e.message ?: "Could not add to bag")
            }
        }
    }

    fun resetAddState() {
        _addState.value = AddToBagState.Idle
    }
}
