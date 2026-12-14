package com.mpinge.boutique.ui

import com.mpinge.boutique.data.api.MpingeApi
import com.mpinge.boutique.data.api.createMpingeHttpClient
import com.mpinge.boutique.data.local.SecureTokenStore
import io.ktor.client.engine.mock.MockEngine
import io.ktor.client.engine.mock.MockRequestHandleScope
import io.ktor.client.engine.mock.respond
import io.ktor.client.request.HttpRequestData
import io.ktor.client.request.HttpResponseData
import io.ktor.http.HttpHeaders
import io.ktor.http.HttpStatusCode
import io.ktor.http.headersOf

typealias MockHandler = suspend MockRequestHandleScope.(HttpRequestData) -> HttpResponseData

fun mockApi(handler: MockHandler): MpingeApi = MpingeApi(
    client = createMpingeHttpClient(
        engine = MockEngine(handler),
        tokenProvider = { null },
        cartSessionProvider = { null },
        onCartSession = {},
    ),
    baseUrl = "http://test/api/v1",
)

fun MockRequestHandleScope.jsonResponse(body: String, status: HttpStatusCode = HttpStatusCode.OK): HttpResponseData =
    respond(body, status, headersOf(HttpHeaders.ContentType, "application/json"))

class InMemoryTokenStore(var token: String? = null) : SecureTokenStore {
    override suspend fun getToken(): String? = token
    override suspend fun setToken(token: String?) {
        this.token = token
    }
}

const val EMPTY_CART_JSON =
    """{"id":1,"items":[],"item_count":0,"subtotal":0.0,"shipping":0.0,"total":0.0,"free_shipping_threshold":1500.0,"currency":"ZAR"}"""
