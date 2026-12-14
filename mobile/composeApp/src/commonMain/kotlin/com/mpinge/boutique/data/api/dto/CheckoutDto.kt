package com.mpinge.boutique.data.api.dto

import kotlinx.serialization.Serializable

@Serializable
data class Address(
    val id: Int? = null,
    val label: String? = null,
    val recipient_name: String? = null,
    val phone: String? = null,
    val line1: String,
    val line2: String? = null,
    val city: String,
    val state: String? = null,
    val postal: String,
    val country: String = "South Africa",
    val lat: Float? = null,
    val lng: Float? = null,
    val is_default: Boolean = false,
) {
    val oneLine: String
        get() = listOfNotNull(line1, line2, city, state, postal).filter { it.isNotBlank() }.joinToString(", ")
}

@Serializable
data class CheckoutRequest(
    val address: Address? = null,
    val address_id: Int? = null,
    val payment_method: String,
    val phone: String? = null,
    val notes: String? = null,
    val pep_store_id: String? = null,
    val pep_store_name: String? = null,
    val pep_store_address: String? = null,
    val pep_store_lat: Float? = null,
    val pep_store_lng: Float? = null,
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
