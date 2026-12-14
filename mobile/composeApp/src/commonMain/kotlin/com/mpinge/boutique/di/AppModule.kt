package com.mpinge.boutique.di

import com.mpinge.boutique.data.api.MpingeApi
import com.mpinge.boutique.data.api.ApiConfig
import com.mpinge.boutique.data.api.createMpingeHttpClient
import com.mpinge.boutique.data.local.KeyValueStore
import com.mpinge.boutique.data.local.SecureTokenStore
import com.mpinge.boutique.data.local.WishlistStore
import com.mpinge.boutique.data.session.AuthSession
import com.mpinge.boutique.data.session.CartCountStore
import com.mpinge.boutique.data.session.ChatSocket
import io.ktor.client.engine.HttpClientEngine
import org.koin.dsl.module

fun appModule(
    engine: HttpClientEngine,
    keyValueStore: KeyValueStore,
    secureTokenStore: SecureTokenStore,
): org.koin.core.module.Module = module {
    single {
        createMpingeHttpClient(
            engine = engine,
            tokenProvider = { secureTokenStore.getToken() },
            cartSessionProvider = { keyValueStore.getString(CART_SESSION_KEY) },
            onCartSession = { keyValueStore.putString(CART_SESSION_KEY, it) },
        )
    }
    single { MpingeApi(get()) }
    single { WishlistStore(keyValueStore) }
    single { AuthSession(api = get(), tokenStore = secureTokenStore) }
    single { CartCountStore() }
    single { ChatSocket(client = get(), baseUrl = ApiConfig.baseUrl, tokenProvider = { secureTokenStore.getToken() }) }
}

const val CART_SESSION_KEY = "cart_session"
