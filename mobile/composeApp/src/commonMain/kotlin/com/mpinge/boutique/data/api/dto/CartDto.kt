package com.mpinge.boutique.data.api.dto

import kotlinx.serialization.Serializable

@Serializable
data class CartItem(
    val id: Int,
    val product_variant_id: Int,
    val product_id: Int,
    val product_title: String,
    val product_slug: String,
    val sku: String,
    val size: String,
    val color_name: String,
    val color_hex: String? = null,
    val image: String? = null,
    val unit_price: Float,
    val quantity: Int,
    val line_total: Float,
    val stock: Int,
)

@Serializable
data class Cart(
    val id: Int? = null,
    val items: List<CartItem> = emptyList(),
    val item_count: Int = 0,
    val subtotal: Float = 0f,
    val shipping: Float = 0f,
    val total: Float = 0f,
    val free_shipping_threshold: Float = 1500f,
    val currency: String = "ZAR",
)

@Serializable
data class AddCartItemRequest(
    val product_variant_id: Int,
    val quantity: Int = 1,
)

@Serializable
data class UpdateCartItemRequest(val quantity: Int)
