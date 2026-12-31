package com.mpinge.boutique.data.api

import com.mpinge.boutique.data.api.dto.AddCartItemRequest
import com.mpinge.boutique.data.api.dto.Address
import com.mpinge.boutique.data.api.dto.AuthToken
import com.mpinge.boutique.data.api.dto.Cart
import com.mpinge.boutique.data.api.dto.ChatMessage
import com.mpinge.boutique.data.api.dto.ChatMessageRequest
import com.mpinge.boutique.data.api.dto.CheckoutRequest
import com.mpinge.boutique.data.api.dto.CheckoutResult
import com.mpinge.boutique.data.api.dto.Dispute
import com.mpinge.boutique.data.api.dto.DisputeRequest
import com.mpinge.boutique.data.api.dto.LoginRequest
import com.mpinge.boutique.data.api.dto.Notification
import com.mpinge.boutique.data.api.dto.Order
import com.mpinge.boutique.data.api.dto.PepStore
import com.mpinge.boutique.data.api.dto.PepStoreList
import com.mpinge.boutique.data.api.dto.Product
import com.mpinge.boutique.data.api.dto.ProductFacets
import com.mpinge.boutique.data.api.dto.ProductList
import com.mpinge.boutique.data.api.dto.RegisterRequest
import com.mpinge.boutique.data.api.dto.StorefrontConfig
import com.mpinge.boutique.data.api.dto.UpdateCartItemRequest
import com.mpinge.boutique.data.api.dto.User
import io.ktor.client.HttpClient
import io.ktor.client.call.body
import io.ktor.client.request.delete
import io.ktor.client.request.get
import io.ktor.client.request.parameter
import io.ktor.client.request.patch
import io.ktor.client.request.post
import io.ktor.client.request.setBody
import io.ktor.client.statement.HttpResponse
import io.ktor.http.ContentType
import io.ktor.http.contentType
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
    }.parse<ProductList>().items

    suspend fun getProduct(slug: String): Product =
        client.get("$baseUrl/products/$slug").parse()

    suspend fun productFacets(
        category: String? = null,
        search: String? = null,
    ): ProductFacets = client.get("$baseUrl/products/meta/facets") {
        category?.let { parameter("category", it) }
        search?.let { parameter("search", it) }
    }.parse()

    suspend fun login(email: String, password: String): AuthToken =
        client.post("$baseUrl/auth/login") {
            contentType(ContentType.Application.Json)
            setBody(LoginRequest(email = email, password = password))
        }.parse()

    suspend fun register(name: String, email: String, password: String, phone: String? = null): AuthToken =
        client.post("$baseUrl/auth/register") {
            contentType(ContentType.Application.Json)
            setBody(RegisterRequest(name = name, email = email, password = password, phone = phone))
        }.parse()

    suspend fun me(): User = client.get("$baseUrl/auth/me").parse()

    suspend fun logout() {
        client.post("$baseUrl/auth/logout")
    }

    suspend fun getCart(): Cart = client.get("$baseUrl/cart").parse()

    suspend fun addToCart(variantId: Int, quantity: Int = 1): Cart =
        client.post("$baseUrl/cart/items") {
            contentType(ContentType.Application.Json)
            setBody(AddCartItemRequest(product_variant_id = variantId, quantity = quantity))
        }.parse()

    suspend fun updateCartItem(itemId: Int, quantity: Int): Cart =
        client.patch("$baseUrl/cart/items/$itemId") {
            contentType(ContentType.Application.Json)
            setBody(UpdateCartItemRequest(quantity = quantity))
        }.parse()

    suspend fun removeCartItem(itemId: Int): Cart =
        client.delete("$baseUrl/cart/items/$itemId").parse()

    suspend fun clearCart(): Cart = client.delete("$baseUrl/cart").parse()

    suspend fun checkout(request: CheckoutRequest): CheckoutResult =
        client.post("$baseUrl/checkout") {
            contentType(ContentType.Application.Json)
            setBody(request)
        }.parse()

    suspend fun listOrders(status: String? = null): List<Order> =
        client.get("$baseUrl/orders") {
            status?.let { parameter("status", it) }
        }.parse()

    suspend fun getOrder(orderId: Int): Order = client.get("$baseUrl/orders/$orderId").parse()

    suspend fun cancelOrder(orderId: Int): Order = client.post("$baseUrl/orders/$orderId/cancel").parse()

    suspend fun listChat(orderId: Int): List<ChatMessage> =
        client.get("$baseUrl/orders/$orderId/chat").parse()

    suspend fun sendChat(orderId: Int, body: String): ChatMessage =
        client.post("$baseUrl/orders/$orderId/chat") {
            contentType(ContentType.Application.Json)
            setBody(ChatMessageRequest(body = body))
        }.parse()

    suspend fun openDispute(orderId: Int, reason: String, note: String?): Dispute =
        client.post("$baseUrl/orders/$orderId/disputes") {
            contentType(ContentType.Application.Json)
            setBody(DisputeRequest(reason = reason, note = note))
        }.parse()

    suspend fun listNotifications(): List<Notification> =
        client.get("$baseUrl/notifications").parse()

    suspend fun markNotificationRead(id: Int): Notification =
        client.patch("$baseUrl/notifications/$id/read").parse()

    suspend fun markAllNotificationsRead() {
        client.post("$baseUrl/notifications/read-all")
    }

    suspend fun pepStores(
        lat: Float? = null,
        lng: Float? = null,
        radiusKm: Float? = null,
        limit: Int = 50,
    ): List<PepStore> =
        client.get("$baseUrl/delivery/stores") {
            lat?.let { parameter("lat", it.toString()) }
            lng?.let { parameter("lng", it.toString()) }
            radiusKm?.let { parameter("radius", it.toString()) }
            parameter("limit", limit.toString())
        }.parse<PepStoreList>().stores

    suspend fun listAddresses(): List<Address> =
        client.get("$baseUrl/addresses").parse()

    suspend fun createAddress(address: Address): Address =
        client.post("$baseUrl/addresses") {
            contentType(ContentType.Application.Json)
            setBody(address)
        }.parse()

    private suspend inline fun <reified T> HttpResponse.parse(): T {
        if (status.isSuccess()) return body()
        val detail = runCatching { body<ErrorBody>().detail }.getOrNull()
        throw ApiError(status.value, detail ?: "Request failed (${status.value})")
    }
}

@Serializable
private data class ErrorBody(val detail: String? = null)
