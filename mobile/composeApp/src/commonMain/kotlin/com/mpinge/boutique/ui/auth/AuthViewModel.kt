package com.mpinge.boutique.ui.auth

import androidx.lifecycle.ViewModel
import com.mpinge.boutique.data.session.AuthSession
import kotlinx.coroutines.CoroutineDispatcher
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.launch

sealed interface AuthState {
    data object Idle : AuthState
    data object Submitting : AuthState
    data object Success : AuthState
    data class Failure(val message: String) : AuthState
}

class AuthViewModel(
    private val session: AuthSession,
    private val dispatcher: CoroutineDispatcher = Dispatchers.Main,
) : ViewModel() {

    private val scope = CoroutineScope(SupervisorJob())
    private val _state = MutableStateFlow<AuthState>(AuthState.Idle)
    val state: StateFlow<AuthState> = _state.asStateFlow()

    fun login(email: String, password: String) = submit {
        session.login(email, password).getOrThrow()
    }

    fun register(name: String, email: String, password: String, phone: String) = submit {
        session.register(name, email, password, phone).getOrThrow()
    }

    fun reset() {
        _state.value = AuthState.Idle
    }

    private fun submit(block: suspend () -> Unit) {
        if (_state.value is AuthState.Submitting) return
        scope.launch(dispatcher) {
            _state.value = AuthState.Submitting
            _state.value = try {
                block()
                AuthState.Success
            } catch (e: Exception) {
                AuthState.Failure(e.message ?: "Something went wrong")
            }
        }
    }
}
