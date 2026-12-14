package com.mpinge.boutique.ui.home

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.mpinge.boutique.data.api.MpingeApi
import com.mpinge.boutique.data.api.dto.Product
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.launch

sealed interface HomeState {
    data object Loading : HomeState
    data class Success(
        val deliveryAdapter: String,
        val featured: List<Product>,
    ) : HomeState
    data class Failure(val message: String) : HomeState
}

class HomeViewModel(private val api: MpingeApi) : ViewModel() {

    private val _state = MutableStateFlow<HomeState>(HomeState.Loading)
    val state: StateFlow<HomeState> = _state.asStateFlow()

    init {
        refresh()
    }

    fun refresh() {
        _state.value = HomeState.Loading
        viewModelScope.launch {
            try {
                val config = api.storefrontConfig()
                val featured = runCatching { api.listProducts(featured = true) }
                    .getOrDefault(emptyList())
                    .take(8)
                _state.value = HomeState.Success(
                    deliveryAdapter = config.deliveryAdapter,
                    featured = featured,
                )
            } catch (e: Exception) {
                _state.value = HomeState.Failure(e.message ?: "Connection failed")
            }
        }
    }
}
