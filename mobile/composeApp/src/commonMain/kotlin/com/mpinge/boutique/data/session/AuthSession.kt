package com.mpinge.boutique.data.session

import com.mpinge.boutique.data.api.MpingeApi
import com.mpinge.boutique.data.api.dto.User
import com.mpinge.boutique.data.local.SecureTokenStore
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow

/**
 * Holds the signed-in customer for the session. The JWT itself lives in the
 * Keystore-backed [SecureTokenStore]; this exposes only the resolved [User].
 */
class AuthSession(
    private val api: MpingeApi,
    private val tokenStore: SecureTokenStore,
) {
    private val _user = MutableStateFlow<User?>(null)
    val user: StateFlow<User?> = _user.asStateFlow()

    val isSignedIn: Boolean get() = _user.value != null

    /** Re-hydrates the session on launch if a token survived from a previous run. */
    suspend fun restore() {
        if (tokenStore.getToken() == null) return
        runCatching { api.me() }
            .onSuccess { _user.value = it }
            .onFailure { tokenStore.setToken(null) }
    }

    suspend fun login(email: String, password: String): Result<User> = runCatching {
        val token = api.login(email.trim(), password)
        tokenStore.setToken(token.access_token)
        _user.value = token.user
        token.user
    }

    suspend fun register(name: String, email: String, password: String, phone: String?): Result<User> =
        runCatching {
            val token = api.register(name.trim(), email.trim(), password, phone?.takeIf { it.isNotBlank() })
            tokenStore.setToken(token.access_token)
            _user.value = token.user
            token.user
        }

    suspend fun logout() {
        runCatching { api.logout() }
        tokenStore.setToken(null)
        _user.value = null
    }
}
