package com.mpinge.boutique.ui.notifications

import androidx.lifecycle.ViewModel
import com.mpinge.boutique.data.api.MpingeApi
import com.mpinge.boutique.data.api.dto.Notification
import kotlinx.coroutines.CoroutineDispatcher
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch

sealed interface NotificationsState {
    data object Loading : NotificationsState
    data class Success(val items: List<Notification>) : NotificationsState
    data class Failure(val message: String) : NotificationsState
}

class NotificationsViewModel(
    private val api: MpingeApi,
    private val dispatcher: CoroutineDispatcher = Dispatchers.Main,
) : ViewModel() {

    private val scope = CoroutineScope(SupervisorJob())
    private val _state = MutableStateFlow<NotificationsState>(NotificationsState.Loading)
    val state: StateFlow<NotificationsState> = _state.asStateFlow()

    init {
        load()
    }

    fun load() {
        scope.launch(dispatcher) {
            _state.value = NotificationsState.Loading
            _state.value = try {
                NotificationsState.Success(api.listNotifications())
            } catch (e: Exception) {
                NotificationsState.Failure(e.message ?: "Failed to load notifications")
            }
        }
    }

    fun markRead(item: Notification) {
        if (item.is_read) return
        scope.launch(dispatcher) {
            runCatching { api.markNotificationRead(item.id) }.onSuccess { updated ->
                _state.update { current ->
                    if (current is NotificationsState.Success) {
                        NotificationsState.Success(current.items.map { if (it.id == updated.id) updated else it })
                    } else current
                }
            }
        }
    }

    fun markAllRead() {
        scope.launch(dispatcher) {
            runCatching { api.markAllNotificationsRead() }.onSuccess {
                _state.update { current ->
                    if (current is NotificationsState.Success) {
                        NotificationsState.Success(current.items.map { it.copy(is_read = true) })
                    } else current
                }
            }
        }
    }
}
