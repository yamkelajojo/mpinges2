package com.mpinge.boutique.data.api

/**
 * The backend serves storefront imagery from the server root (`/images/...`),
 * while [ApiConfig.baseUrl] points at the `/api/v1` prefix. Resolve relative
 * asset paths against the origin so Coil can load them.
 */
fun resolveImageUrl(path: String?): String? {
    if (path.isNullOrBlank()) return null
    if (path.startsWith("http://") || path.startsWith("https://")) return path
    val origin = ApiConfig.baseUrl.substringBefore("/api/v1").trimEnd('/')
    return if (path.startsWith("/")) "$origin$path" else "$origin/$path"
}
