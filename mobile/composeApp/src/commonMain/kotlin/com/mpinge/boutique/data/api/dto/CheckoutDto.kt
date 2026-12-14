package com.mpinge.boutique.data.api.dto

import kotlinx.serialization.Serializable

@Serializable
data class Address(
    val label: String? = null,
    val recipient_name: String? = null,
    val phone: String? = null,
    val line1: String,
    val line2: String? = null,
    val city: String,
    val state: String? = null,
    val postal: String,
    val country: String = "South Africa",
    val is_default: Boolean = false,
)

@Serializable
data class CheckoutRequest(
    val address: Address,
    val payment_method: String,
    val phone: String? = null,
    val notes: String? = null,
)

@Serializable
data class CheckoutResult(
    val order_id: Int,
    val order_number: String,
    val status: String,
    val total: Float,
    val checkout_url: String? = null,
    val mode: String,
    val reference: String? = null,
    val phone: String? = null,
    val message: String? = null,
    val warning: String? = null,
)
