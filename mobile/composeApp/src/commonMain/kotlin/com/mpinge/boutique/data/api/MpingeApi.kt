package com.mpinge.boutique.data.api

import com.mpinge.boutique.data.api.dto.Product
import com.mpinge.boutique.data.api.dto.ProductFacets
import com.mpinge.boutique.data.api.dto.StorefrontConfig
import io.ktor.client.HttpClient
import io.ktor.client.call.body
import io.ktor.client.request.get
import io.ktor.client.request.parameter
import io.ktor.client.statement.HttpResponse
import io.ktor.http.isSuccess
import kotlinx.serialization.Serializable

class MpingeApi(
    private val client: HttpClient,
    private val baseUrl: String = ApiConfig.baseUrl,
) {

    suspend fun storefrontConfig(): StorefrontConfig =
        client.get("$baseUrl/storefront/config").parse()

    suspend fun listProducts(
        category: String? = null,
        subcategory: String? = null,
        size: String? = null,
        color: String? = null,
        season: String? = null,
        search: String? = null,
        featured: Boolean? = null,
        minPrice: Float? = null,
        maxPrice: Float? = null,
        sort: String? = null,
    ): List<Product> = client.get("$baseUrl/products") {
        category?.let { parameter("category", it) }
        subcategory?.let { parameter("subcategory", it) }
        size?.let { parameter("size", it) }
        color?.let { parameter("color", it) }
        season?.let { parameter("season", it) }
        search?.let { parameter("search", it) }
        featured?.let { parameter("featured", it.toString()) }
        minPrice?.let { parameter("min_price", it.toString()) }
        maxPrice?.let { parameter("max_price", it.toString()) }
        sort?.let { parameter("sort", it) }
    }.parse()

    suspend fun getProduct(slug: String): Product =
        client.get("$baseUrl/products/$slug").parse()

    suspend fun productFacets(
        category: String? = null,
        search: String? = null,
    ): ProductFacets = client.get("$baseUrl/products/meta/facets") {
        category?.let { parameter("category", it) }
        search?.let { parameter("search", it) }
    }.parse()

    private suspend inline fun <reified T> HttpResponse.parse(): T {
        if (status.isSuccess()) return body()
        val detail = runCatching { body<ErrorBody>().detail }.getOrNull()
        throw ApiError(status.value, detail ?: "Request failed (${status.value})")
    }
}

@Serializable
private data class ErrorBody(val detail: String? = null)
