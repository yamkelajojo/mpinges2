package com.mpinge.boutique.data.api

import com.mpinge.boutique.data.api.dto.StorefrontConfig
import io.ktor.client.HttpClient
import io.ktor.client.call.body
import io.ktor.client.request.get
import io.ktor.client.statement.HttpResponse
import io.ktor.http.isSuccess
import kotlinx.serialization.Serializable

class MpingeApi(
    private val client: HttpClient,
    private val baseUrl: String = ApiConfig.baseUrl,
) {
    suspend fun storefrontConfig(): StorefrontConfig =
        client.get("$baseUrl/storefront/config").parse()

    private suspend inline fun <reified T> HttpResponse.parse(): T {
        if (status.isSuccess()) return body()
        val detail = runCatching { body<ErrorBody>().detail }.getOrNull()
        throw ApiError(status.value, detail ?: "Request failed (${status.value})")
    }
}

@Serializable
private data class ErrorBody(val detail: String? = null)
