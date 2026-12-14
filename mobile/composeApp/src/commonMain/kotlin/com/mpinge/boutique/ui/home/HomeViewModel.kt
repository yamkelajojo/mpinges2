package com.mpinge.boutique.ui.home

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.mpinge.boutique.data.api.MpingeApi
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.launch

sealed interface HomeConnection {
    data object Loading : HomeConnection
    data class Connected(val deliveryAdapter: String) : HomeConnection
    data class Failed(val message: String) : HomeConnection
}

class HomeViewModel(private val api: MpingeApi) : ViewModel() {

    private val _connection = MutableStateFlow<HomeConnection>(HomeConnection.Loading)
    val connection: StateFlow<HomeConnection> = _connection.asStateFlow()

    init {
        viewModelScope.launch {
            refresh()
        }
    }

    fun refresh() {
        _connection.value = HomeConnection.Loading
        viewModelScope.launch {
            try {
                val config = api.storefrontConfig()
                _connection.value = HomeConnection.Connected(config.deliveryAdapter)
            } catch (e: Exception) {
                _connection.value = HomeConnection.Failed(e.message ?: "Connection failed")
            }
        }
    }
}
