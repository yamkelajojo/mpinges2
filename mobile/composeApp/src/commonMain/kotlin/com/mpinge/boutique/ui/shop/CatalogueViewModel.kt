package com.mpinge.boutique.ui.shop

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

sealed interface CatalogueState {
    data object Loading : CatalogueState
    data class Success(val products: List<Product>) : CatalogueState
    data class Failure(val message: String) : CatalogueState
}

class CatalogueViewModel(
    private val api: MpingeApi,
    private val dispatcher: CoroutineDispatcher = Dispatchers.Main,
) : ViewModel() {

    private val scope = CoroutineScope(SupervisorJob())
    private val _state = MutableStateFlow<CatalogueState>(CatalogueState.Loading)
    val state: StateFlow<CatalogueState> = _state.asStateFlow()

    private val _refreshing = MutableStateFlow(false)
    val refreshing: StateFlow<Boolean> = _refreshing.asStateFlow()

    init {
        scope.launch(dispatcher) { load() }
    }

    fun load() {
        _state.value = CatalogueState.Loading
        scope.launch(dispatcher) {
            try {
                val products = api.listProducts()
                _state.value = CatalogueState.Success(products)
            } catch (e: Exception) {
                _state.value = CatalogueState.Failure(e.message ?: "Failed to load catalogue")
            }
        }
    }

    /** Pull-to-refresh: keeps the current grid visible while refetching. */
    fun refresh() {
        if (_refreshing.value) return
        scope.launch(dispatcher) {
            _refreshing.value = true
            try {
                _state.value = CatalogueState.Success(api.listProducts())
            } catch (e: Exception) {
                _state.value = CatalogueState.Failure(e.message ?: "Failed to load catalogue")
            } finally {
                _refreshing.value = false
            }
        }
    }
}
