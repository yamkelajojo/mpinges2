package com.mpinge.boutique.di

import com.mpinge.boutique.data.local.KeyValueStore
import com.mpinge.boutique.data.local.KeychainSecureTokenStore
import com.mpinge.boutique.data.local.NSUserDefaultsKeyValueStore
import com.mpinge.boutique.data.local.SecureTokenStore
import io.ktor.client.engine.HttpClientEngine
import io.ktor.client.engine.darwin.Darwin
import org.koin.core.module.Module
import org.koin.dsl.module

actual fun platformModule(): Module = module {
    single<KeyValueStore> { NSUserDefaultsKeyValueStore() }
    single<SecureTokenStore> { KeychainSecureTokenStore() }
    single<HttpClientEngine> { Darwin.create() }
}
