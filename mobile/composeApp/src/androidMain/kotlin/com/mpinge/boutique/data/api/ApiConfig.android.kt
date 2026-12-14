package com.mpinge.boutique.data.api

import com.mpinge.boutique.BuildConfig

actual object ApiConfig {
    actual val baseUrl: String = BuildConfig.API_BASE_URL
}
