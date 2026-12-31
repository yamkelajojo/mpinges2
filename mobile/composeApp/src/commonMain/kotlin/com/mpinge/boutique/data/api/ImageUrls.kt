package com.mpinge.boutique.data.api

/**
 * Resolve a backend-relative path against the API origin.
 *
 * [ApiConfig.baseUrl] points at the `/api/v1` prefix while the backend also
 * serves other paths from the server root (`/images/...`, `/checkout/ozow/...`),
 * so anything that came back as a path needs the origin prepended before it can
 * be loaded or opened. Absolute URLs are returned untouched: a real payment
 * provider hands back a fully qualified address, and that must not be rewritten.
 */
fun resolveBackendUrl(path: String?): String? {
    if (path.isNullOrBlank()) return null
    if (path.startsWith("http://") || path.startsWith("https://")) return path
    val origin = ApiConfig.baseUrl.substringBefore("/api/v1").trimEnd('/')
    return if (path.startsWith("/")) "$origin$path" else "$origin/$path"
}

/** The backend serves storefront imagery from the server root (`/images/...`),
 * so image paths go through the same origin resolution. */
fun resolveImageUrl(path: String?): String? = resolveBackendUrl(path)
