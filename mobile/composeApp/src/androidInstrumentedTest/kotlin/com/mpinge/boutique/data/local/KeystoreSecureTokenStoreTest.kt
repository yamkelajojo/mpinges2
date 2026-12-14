package com.mpinge.boutique.data.local

import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import kotlinx.coroutines.test.runTest
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Test
import org.junit.runner.RunWith

@RunWith(AndroidJUnit4::class)
class KeystoreSecureTokenStoreTest {
    @Test fun token_round_trips_and_clears() = runTest {
        val context = InstrumentationRegistry.getInstrumentation().targetContext
        val kv = DataStoreKeyValueStore(context)
        val store = KeystoreSecureTokenStore(kv)
        store.setToken("jwt-abc-123")
        assertEquals("jwt-abc-123", store.getToken())
        store.setToken(null)
        assertNull(store.getToken())
    }
}
