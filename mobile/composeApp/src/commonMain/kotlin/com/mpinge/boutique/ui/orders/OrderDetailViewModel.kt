package com.mpinge.boutique.ui.orders

import androidx.lifecycle.ViewModel
import com.mpinge.boutique.data.api.MpingeApi
import com.mpinge.boutique.data.api.dto.ChatMessage
import com.mpinge.boutique.data.api.dto.Order
import com.mpinge.boutique.data.session.ChatSocket
import kotlinx.coroutines.CoroutineDispatcher
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch

sealed interface OrderDetailState {
    data object Loading : OrderDetailState
    data class Ready(
        val order: Order,
        val chat: List<ChatMessage> = emptyList(),
        val busy: Boolean = false,
        val message: String? = null,
    ) : OrderDetailState
    data class Failure(val message: String) : OrderDetailState
}

class OrderDetailViewModel(
    private val api: MpingeApi,
    private val orderId: Int,
    private val chatSocket: ChatSocket? = null,
    private val dispatcher: CoroutineDispatcher = Dispatchers.Main,
) : ViewModel() {

    private val scope = CoroutineScope(SupervisorJob())
    private val _state = MutableStateFlow<OrderDetailState>(OrderDetailState.Loading)
    val state: StateFlow<OrderDetailState> = _state.asStateFlow()

    init {
        load()
        listenToChatSocket()
    }

    private fun listenToChatSocket() {
        val socket = chatSocket ?: return
        scope.launch(dispatcher) {
            runCatching {
                socket.messages(orderId).collect { message ->
                    _state.update { current ->
                        if (current is OrderDetailState.Ready && current.chat.none { it.id == message.id }) {
                            current.copy(chat = current.chat + message)
                        } else {
                            current
                        }
                    }
                }
            }
        }
    }

    fun load() {
        scope.launch(dispatcher) {
            _state.value = OrderDetailState.Loading
            _state.value = try {
                val order = api.getOrder(orderId)
                val chat = runCatching { api.listChat(orderId) }.getOrDefault(emptyList())
                OrderDetailState.Ready(order = order, chat = chat)
            } catch (e: Exception) {
                OrderDetailState.Failure(e.message ?: "Failed to load this order")
            }
        }
    }

    /** Refreshes the concierge thread while the screen is open. */
    fun refreshChat() {
        if (_state.value !is OrderDetailState.Ready) return
        scope.launch(dispatcher) {
            runCatching { api.listChat(orderId) }.onSuccess { messages ->
                _state.update { current ->
                    if (current is OrderDetailState.Ready) current.copy(chat = messages) else current
                }
            }
        }
    }

    fun sendMessage(body: String) {
        val text = body.trim()
        if (text.isEmpty()) return
        val ready = _state.value as? OrderDetailState.Ready ?: return
        if (ready.busy) return
        _state.value = ready.copy(busy = true, message = null)
        scope.launch(dispatcher) {
            try {
                api.sendChat(orderId, text)
                val messages = api.listChat(orderId)
                _state.update { current ->
                    if (current is OrderDetailState.Ready) current.copy(chat = messages, busy = false) else current
                }
            } catch (e: Exception) {
                _state.update { current ->
                    if (current is OrderDetailState.Ready) {
                        current.copy(busy = false, message = e.message ?: "Message failed to send")
                    } else current
                }
            }
        }
    }

    fun openDispute(reason: String, note: String) {
        val ready = _state.value as? OrderDetailState.Ready ?: return
        if (ready.busy) return
        _state.value = ready.copy(busy = true, message = null)
        scope.launch(dispatcher) {
            try {
                api.openDispute(orderId, reason, note.ifBlank { null })
                val order = api.getOrder(orderId)
                _state.update { current ->
                    if (current is OrderDetailState.Ready) current.copy(order = order, busy = false, message = "Dispute opened. Our concierge will be in touch.") else current
                }
            } catch (e: Exception) {
                _state.update { current ->
                    if (current is OrderDetailState.Ready) current.copy(busy = false, message = e.message ?: "Dispute failed") else current
                }
            }
        }
    }

    fun cancelOrder() {
        val ready = _state.value as? OrderDetailState.Ready ?: return
        if (ready.busy) return
        _state.value = ready.copy(busy = true, message = null)
        scope.launch(dispatcher) {
            try {
                val order = api.cancelOrder(orderId)
                _state.update { current ->
                    if (current is OrderDetailState.Ready) current.copy(order = order, busy = false) else current
                }
            } catch (e: Exception) {
                _state.update { current ->
                    if (current is OrderDetailState.Ready) current.copy(busy = false, message = e.message ?: "Cancel failed") else current
                }
            }
        }
    }
}
