package com.mpinge.boutique.data.local

interface KeyValueStore {
    suspend fun getString(key: String): String?
    suspend fun putString(key: String, value: String?)
    suspend fun remove(key: String)
}
