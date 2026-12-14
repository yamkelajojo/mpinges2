package com.mpinge.boutique.navigation

import kotlinx.serialization.Serializable

@Serializable
data object HomeRoute

@Serializable
data object ShopRoute

@Serializable
data object BagRoute

@Serializable
data object AccountRoute

@Serializable
data class ProductDetailRoute(val slug: String)
