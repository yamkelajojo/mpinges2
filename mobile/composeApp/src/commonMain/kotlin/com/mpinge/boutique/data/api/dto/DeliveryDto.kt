package com.mpinge.boutique.data.api.dto

import kotlinx.serialization.Serializable

@Serializable
data class PepStore(
    val id: String,
    val name: String,
    val line1: String,
    val line2: String? = null,
    val city: String,
    val province: String,
    val postal: String,
    val country: String = "South Africa",
    val phone: String? = null,
    val lat: Float,
    val lng: Float,
    val hours: String? = null,
    val distance_km: Float? = null,
) {
    val oneLineAddress: String
        get() = listOfNotNull(line1, line2, city, province, postal).filter { it.isNotBlank() }.joinToString(", ")
}

@Serializable
data class PepStoreList(
    val stores: List<PepStore> = emptyList(),
    val count: Int = 0,
)
