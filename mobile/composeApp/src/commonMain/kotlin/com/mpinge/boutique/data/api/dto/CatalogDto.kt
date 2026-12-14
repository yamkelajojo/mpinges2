package com.mpinge.boutique.data.api.dto

import kotlinx.serialization.Serializable

@Serializable
data class Variant(
    val id: Int,
    val product_id: Int,
    val sku: String,
    val size: String,
    val color_name: String,
    val color_hex: String? = null,
    val price: Float,
    val stock: Int,
    val image: String? = null,
)

@Serializable
data class Product(
    val id: Int,
    val title: String,
    val slug: String,
    val description: String? = null,
    val editorial_note: String? = null,
    val care_instructions: String? = null,
    val category: String,
    val subcategory: String? = null,
    val base_price: Float,
    val images: List<String>? = null,
    val rating_rate: Float? = null,
    val rating_count: Int? = null,
    val material: String? = null,
    val brand: String? = null,
    val season: String? = null,
    val is_featured: Boolean = false,
    val status: String,
    val variants: List<Variant> = emptyList(),
)

@Serializable
data class ProductFacets(
    val categories: List<FacetCategory> = emptyList(),
    val sizes: List<String> = emptyList(),
    val colors: List<FacetColor> = emptyList(),
    val seasons: List<String> = emptyList(),
)

@Serializable
data class FacetCategory(val name: String, val count: Int)

@Serializable
data class FacetColor(val name: String, val hex: String? = null)
