package com.mpinge.boutique.ui.shop

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.mpinge.boutique.data.api.MpingeApi
import com.mpinge.boutique.data.api.dto.Product
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.launch

sealed interface CatalogueState {
    data object Loading : CatalogueState
    data class Success(val products: List<Product>) : CatalogueState
    data class Failure(val message: String) : CatalogueState
}

class CatalogueViewModel(private val api: MpingeApi) : ViewModel() {

    private val _state = MutableStateFlow<CatalogueState>(CatalogueState.Loading)
    val state: StateFlow<CatalogueState> = _state.asStateFlow()

    init {
        viewModelScope.launch {
            load()
        }
    }

    fun load() {
        _state.value = CatalogueState.Loading
        viewModelScope.launch {
            try {
                val products = api.listProducts()
                _state.value = CatalogueState.Success(products)
            } catch (e: Exception) {
                _state.value = CatalogueState.Failure(e.message ?: "Failed to load catalogue")
            }
        }
    }
}
