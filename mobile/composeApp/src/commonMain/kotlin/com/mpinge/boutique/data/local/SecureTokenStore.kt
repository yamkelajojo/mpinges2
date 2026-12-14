package com.mpinge.boutique.data.local

interface SecureTokenStore {
    suspend fun getToken(): String?
    suspend fun setToken(token: String?)
}
