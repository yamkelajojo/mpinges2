package com.mpinge.boutique.data.api.dto

import kotlinx.serialization.SerialName
import kotlinx.serialization.Serializable

@Serializable
data class StorefrontConfig(
    @SerialName("stripe_enabled") val stripeEnabled: Boolean = false,
    @SerialName("delivery_adapter") val deliveryAdapter: String = "mock",
)
