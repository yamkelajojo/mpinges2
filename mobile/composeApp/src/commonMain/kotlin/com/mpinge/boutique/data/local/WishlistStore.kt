package com.mpinge.boutique.data.local

import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.serialization.json.Json

class WishlistStore(private val kv: KeyValueStore) {
    private val json = Json
    private val _slugs = MutableStateFlow<Set<String>>(emptySet())
    val slugs: StateFlow<Set<String>> = _slugs.asStateFlow()

    suspend fun load() {
        val raw = kv.getString(KEY) ?: return
        _slugs.value = runCatching { json.decodeFromString<List<String>>(raw).toSet() }
            .getOrDefault(emptySet())
    }

    fun isWishlisted(slug: String): Boolean = slug in _slugs.value

    suspend fun toggle(slug: String) {
        val next = if (slug in _slugs.value) _slugs.value - slug else _slugs.value + slug
        _slugs.value = next
        kv.putString(KEY, json.encodeToString(next.toList()))
    }

    companion object {
        const val KEY = "wishlist_slugs"
    }
}
