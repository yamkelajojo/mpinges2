package com.mpinge.boutique.data.api.dto

import kotlinx.serialization.Serializable
import kotlinx.serialization.json.JsonObject

@Serializable
data class OrderItem(
    val id: Int,
    val product_variant_id: Int? = null,
    val title_snapshot: String,
    val sku_snapshot: String,
    val size_snapshot: String,
    val color_snapshot: String,
    val image_snapshot: String? = null,
    val quantity: Int,
    val unit_price: Float,
    val line_total: Float,
)

@Serializable
data class Delivery(
    val id: Int,
    val order_id: Int,
    val adapter: String,
    val reference: String,
    val status: String,
    val status_updates: List<JsonObject>? = null,
    val label_url: String? = null,
    val estimated_delivery: String? = null,
    val tracking_url: String? = null,
)

@Serializable
data class Payment(
    val id: Int,
    val order_id: Int,
    val stripe_id: String? = null,
    val amount: Float,
    val refunded_amount: Float = 0f,
    val currency: String,
    val status: String,
    val method: String,
    val paid_at: String? = null,
)

@Serializable
data class Dispute(
    val id: Int,
    val order_id: Int,
    val customer_id: Int,
    val reason: String,
    val note: String? = null,
    val status: String,
    val resolution: String? = null,
    val resolution_note: String? = null,
    val refund_amount: Float? = null,
    val created_at: String,
    val updated_at: String,
)

@Serializable
data class Order(
    val id: Int,
    val order_number: String,
    val customer_id: Int? = null,
    val customer_name: String? = null,
    val customer_email: String? = null,
    val guest_email: String? = null,
    val guest_name: String? = null,
    val guest_phone: String? = null,
    val shipping_snapshot: JsonObject? = null,
    val subtotal: Float,
    val shipping: Float,
    val total: Float,
    val currency: String = "ZAR",
    val status: String,
    val delivery_adapter: String,
    val pep_reference: String? = null,
    val notes: String? = null,
    val created_at: String,
    val items: List<OrderItem> = emptyList(),
    val delivery: Delivery? = null,
    val payment: Payment? = null,
    val disputes: List<Dispute> = emptyList(),
    val chat_count: Int = 0,
    val google_maps_url: String? = null,
    val osm_url: String? = null,
)

@Serializable
data class ChatMessage(
    val id: Int,
    val order_id: Int,
    val sender_id: Int,
    val sender_name: String,
    val sender_role: String,
    val body: String,
    val encrypted: Boolean = true,
    val created_at: String,
)

@Serializable
data class ChatMessageRequest(val body: String)

@Serializable
data class Notification(
    val id: Int,
    val type: String,
    val title: String,
    val body: String,
    val data: JsonObject? = null,
    val is_read: Boolean,
    val created_at: String,
)

@Serializable
data class DisputeRequest(val reason: String, val note: String? = null)
