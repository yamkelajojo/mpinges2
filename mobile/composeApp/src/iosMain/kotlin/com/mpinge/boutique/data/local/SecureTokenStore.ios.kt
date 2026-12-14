package com.mpinge.boutique.data.local

/**
 * iOS stub. iOS is prepared but not built in v1.
 * TODO(iOS): back the token with the Keychain before shipping.
 */
class KeychainSecureTokenStore : SecureTokenStore {
    private var token: String? = null

    override suspend fun getToken(): String? = token

    override suspend fun setToken(token: String?) {
        this.token = token
    }
}
