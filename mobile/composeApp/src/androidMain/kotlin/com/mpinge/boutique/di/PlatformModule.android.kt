package com.mpinge.boutique.di

import com.mpinge.boutique.data.local.DataStoreKeyValueStore
import com.mpinge.boutique.data.local.KeyValueStore
import com.mpinge.boutique.data.local.KeystoreSecureTokenStore
import com.mpinge.boutique.data.local.SecureTokenStore
import io.ktor.client.engine.HttpClientEngine
import io.ktor.client.engine.okhttp.OkHttp
import org.koin.android.ext.koin.androidContext
import org.koin.core.module.Module
import org.koin.dsl.module

actual fun platformModule(): Module = module {
    single<KeyValueStore> { DataStoreKeyValueStore(androidContext()) }
    single<SecureTokenStore> { KeystoreSecureTokenStore(get()) }
    single<HttpClientEngine> { OkHttp.create() }
}
