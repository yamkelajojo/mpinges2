package com.mpinge.boutique.data.api

import platform.Foundation.NSBundle

/**
 * iOS API base URL.
 *
 * `localhost:8000` is unreachable from a physical device, so the URL is read
 * from the app's Info.plist (`MpingeApiBaseUrl`) at runtime and falls back to
 * loopback only for local development on the simulator.
 *
 * This must remain an `actual object`: commonMain declares
 * `expect object ApiConfig { val baseUrl }` and callers use `ApiConfig.baseUrl`
 * (di/AppModule.kt, data/api/MpingeApi.kt, data/api/ImageUrls.kt). A top-level
 * `actual val` does not satisfy that contract and breaks the iOS targets
 * (iosX64, iosArm64, iosSimulatorArm64).
 */
actual object ApiConfig {
    actual val baseUrl: String
        get() {
            val configured = NSBundle.mainBundle
                .objectForInfoDictionaryKey("MpingeApiBaseUrl") as? String
            if (!configured.isNullOrBlank()) {
                return configured
            }
            return "http://localhost:8000/api/v1"
        }
}
