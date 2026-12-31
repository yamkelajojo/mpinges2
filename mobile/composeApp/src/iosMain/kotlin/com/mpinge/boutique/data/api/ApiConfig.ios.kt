package com.mpinge.boutique.data.api

import platform.Foundation.NSBundle

/**
 * iOS API base URL.
 *
 * `localhost:8000` is unreachable from a phone or a simulator pointing at the
 * host machine in a different namespace, so the URL is read from the app's
 * Info.plist (`MpingeApiBaseUrl`) at runtime and falls back to the loopback
 * address only for local development on the simulator.
 *
 * The release build injects `MpingeApiBaseUrl` in Info.plist; it is not a
 * hardcoded placeholder that would ship to users.
 */
actual val baseUrl: String
    get() {
        val configured = NSBundle.mainBundle
            .objectForInfoDictionaryKey("MpingeApiBaseUrl") as? String
        if (!configured.isNullOrBlank()) {
            return configured
        }
        return "http://localhost:8000/api/v1"
    }
