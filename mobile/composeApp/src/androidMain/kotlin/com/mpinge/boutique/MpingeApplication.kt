package com.mpinge.boutique

import android.app.Application
import com.mpinge.boutique.data.local.DataStoreKeyValueStore
import com.mpinge.boutique.data.local.KeystoreSecureTokenStore
import com.mpinge.boutique.di.appModule
import com.mpinge.boutique.di.platformModule
import com.mpinge.boutique.util.AppContextHolder
import io.ktor.client.engine.okhttp.OkHttp
import org.koin.android.ext.koin.androidContext
import org.koin.core.context.startKoin
import org.maplibre.android.MapLibre

class MpingeApplication : Application() {
    override fun onCreate() {
        super.onCreate()
        AppContextHolder.appContext = this
        MapLibre.getInstance(this)
        val keyValueStore = DataStoreKeyValueStore(this)
        val secureTokenStore = KeystoreSecureTokenStore(keyValueStore)
        startKoin {
            androidContext(this@MpingeApplication)
            modules(
                appModule(
                    engine = OkHttp.create(),
                    keyValueStore = keyValueStore,
                    secureTokenStore = secureTokenStore,
                ),
                platformModule(),
            )
        }
    }
}
