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
data object WishlistRoute

@Serializable
data object LookbookRoute

@Serializable
data object AuthRoute

@Serializable
data object CheckoutRoute

@Serializable
data object OrdersRoute

@Serializable
data object NotificationsRoute

@Serializable
data class ProductDetailRoute(val slug: String)
