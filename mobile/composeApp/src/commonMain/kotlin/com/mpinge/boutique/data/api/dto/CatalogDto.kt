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

/**
 * The paginated catalog envelope from `GET /api/v1/products`.
 *
 * The list endpoint returns a page rather than a bare array, so the client can
 * show "page 2 of N" without downloading the whole catalog. Callers that only
 * want the items use [ProductList.items]; total/page/pages stay available for
 * when the shop screen wants real pagination.
 */
@Serializable
data class ProductList(
    val items: List<Product> = emptyList(),
    val total: Int = 0,
    val page: Int = 0,
    val page_size: Int = 0,
    val pages: Int = 0,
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
