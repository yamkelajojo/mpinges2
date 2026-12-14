package com.mpinge.boutique.di

import com.mpinge.boutique.data.api.MpingeApi
import com.mpinge.boutique.data.local.KeyValueStore
import com.mpinge.boutique.data.local.SecureTokenStore
import io.ktor.client.engine.mock.MockEngine
import io.ktor.client.engine.mock.respond
import io.ktor.http.HttpHeaders
import io.ktor.http.HttpStatusCode
import io.ktor.http.headersOf
import org.koin.dsl.koinApplication
import kotlin.test.Test
import kotlin.test.assertNotNull

class AppModuleTest {
    @Test fun api_is_resolvable_with_fake_bindings() {
        val koin = koinApplication {
            modules(
                appModule(
                    engine = MockEngine {
                        respond("{}", HttpStatusCode.OK, headersOf(HttpHeaders.ContentType to listOf("application/json")))
                    },
                    keyValueStore = object : KeyValueStore {
                        override suspend fun getString(key: String): String? = null
                        override suspend fun putString(key: String, value: String?) {}
                        override suspend fun remove(key: String) {}
                    },
                    secureTokenStore = object : SecureTokenStore {
                        override suspend fun getToken(): String? = null
                        override suspend fun setToken(token: String?) {}
                    },
                ),
            )
        }.koin
        assertNotNull(koin.get<MpingeApi>())
    }
}
