package com.mpinge.boutique.data.local

import kotlinx.coroutines.test.runTest
import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertFalse
import kotlin.test.assertTrue

class InMemoryKeyValueStore : KeyValueStore {
    private val map = mutableMapOf<String, String>()
    override suspend fun getString(key: String): String? = map[key]
    override suspend fun putString(key: String, value: String?) {
        if (value == null) map.remove(key) else map[key] = value
    }
    override suspend fun remove(key: String) {
        map.remove(key)
    }
}

class WishlistStoreTest {
    @Test fun toggle_adds_and_removes_slug_and_persists() = runTest {
        val kv = InMemoryKeyValueStore()
        val store = WishlistStore(kv)
        store.load()
        store.toggle("silk-dress")
        assertTrue(store.isWishlisted("silk-dress"))
        assertEquals(setOf("silk-dress"), store.slugs.value)

        val reloaded = WishlistStore(kv)
        reloaded.load()
        assertEquals(setOf("silk-dress"), reloaded.slugs.value)

        reloaded.toggle("silk-dress")
        assertFalse(reloaded.isWishlisted("silk-dress"))
        assertEquals(emptySet(), reloaded.slugs.value)
    }
}
