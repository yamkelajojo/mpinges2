package com.mpinge.boutique.data.api

import io.ktor.client.HttpClient
import io.ktor.client.engine.HttpClientEngine
import io.ktor.client.plugins.HttpSend
import io.ktor.client.plugins.HttpTimeout
import io.ktor.client.plugins.contentnegotiation.ContentNegotiation
import io.ktor.client.plugins.plugin
import io.ktor.client.plugins.websocket.WebSockets
import io.ktor.http.HttpHeaders
import io.ktor.serialization.kotlinx.json.json
import kotlinx.serialization.json.Json
import kotlin.time.Duration.Companion.seconds

/**
 * Builds the shared Ktor client. Every request carries the bearer token and the
 * cart session when available, and a cart session returned by the backend is
 * persisted through [onCartSession].
 */
fun createMpingeHttpClient(
    engine: HttpClientEngine,
    tokenProvider: suspend () -> String?,
    cartSessionProvider: suspend () -> String?,
    onCartSession: suspend (String) -> Unit,
): HttpClient {
    val client = HttpClient(engine) {
        expectSuccess = false
        // Without a timeout a request to an unreachable host hangs until the
        // platform gives up, leaving a screen stuck on a spinner with no error.
        install(HttpTimeout) {
            connectTimeoutMillis = 15.seconds.inWholeMilliseconds
            requestTimeoutMillis = 30.seconds.inWholeMilliseconds
            socketTimeoutMillis = 30.seconds.inWholeMilliseconds
        }
        install(WebSockets)
        install(ContentNegotiation) {
            json(
                Json {
                    ignoreUnknownKeys = true
                    isLenient = true
                },
            )
        }
    }

    client.plugin(HttpSend).intercept { request ->
        tokenProvider()?.let { request.headers.append(HttpHeaders.Authorization, "Bearer $it") }
        cartSessionProvider()?.let { request.headers.append(CART_SESSION_HEADER, it) }
        val call = execute(request)
        call.response.headers[CART_SESSION_HEADER]?.let { onCartSession(it) }
        call
    }

    return client
}

const val CART_SESSION_HEADER = "X-Cart-Session"
