package com.mpinge.boutique.navigation

import androidx.compose.animation.core.tween
import androidx.compose.animation.fadeIn
import androidx.compose.animation.fadeOut
import androidx.compose.animation.slideInVertically
import androidx.compose.foundation.layout.padding
import androidx.compose.material3.Scaffold
import androidx.compose.runtime.Composable
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.ui.Modifier
import androidx.navigation.NavDestination.Companion.hasRoute
import androidx.navigation.NavGraph.Companion.findStartDestination
import androidx.navigation.NavHostController
import androidx.navigation.compose.NavHost
import androidx.navigation.compose.composable
import androidx.navigation.compose.currentBackStackEntryAsState
import androidx.navigation.compose.rememberNavController
import com.mpinge.boutique.data.api.MpingeApi
import com.mpinge.boutique.data.local.WishlistStore
import com.mpinge.boutique.data.session.AuthSession
import com.mpinge.boutique.data.session.CartCountStore
import com.mpinge.boutique.data.session.ChatSocket
import com.mpinge.boutique.design.MpingeColors
import com.mpinge.boutique.design.MpingeMotion
import com.mpinge.boutique.ui.account.AccountScreen
import com.mpinge.boutique.ui.auth.AuthScreen
import com.mpinge.boutique.ui.bag.BagScreen
import com.mpinge.boutique.ui.checkout.CheckoutScreen
import com.mpinge.boutique.ui.home.HomeScreen
import com.mpinge.boutique.ui.lookbook.LookbookScreen
import com.mpinge.boutique.ui.notifications.NotificationsScreen
import com.mpinge.boutique.ui.orders.OrderDetailScreen
import com.mpinge.boutique.ui.orders.OrdersScreen
import com.mpinge.boutique.ui.productdetail.ProductDetailScreen
import com.mpinge.boutique.ui.shop.ShopScreen
import com.mpinge.boutique.ui.wishlist.WishlistScreen

@Composable
fun MpingeNavHost(
    api: MpingeApi,
    wishlist: WishlistStore,
    session: AuthSession,
    chatSocket: ChatSocket? = null,
    cartCount: CartCountStore? = null,
    navController: NavHostController = rememberNavController(),
) {
    val backStack by navController.currentBackStackEntryAsState()
    val currentDestination = backStack?.destination
    val routes = listOf(HomeRoute, ShopRoute, BagRoute, AccountRoute)
    val selected = currentDestination?.let { dest ->
        routes.firstOrNull { dest.hasRoute(it::class) }
            ?: if (dest.route?.startsWith("product/") == true) ShopRoute else HomeRoute
    } ?: HomeRoute
    val bagCount = cartCount?.count?.collectAsState()?.value ?: 0

    Scaffold(
        containerColor = MpingeColors.Canvas,
        bottomBar = {
            MpingeTabBar(
                selected = selected,
                bagCount = bagCount,
                onSelect = { route ->
                    navController.navigate(route) {
                        popUpTo(navController.graph.findStartDestination().id) { saveState = true }
                        launchSingleTop = true
                        restoreState = true
                    }
                },
            )
        },
    ) { padding ->
        NavHost(
            navController = navController,
            startDestination = HomeRoute,
            modifier = Modifier.padding(padding),
            enterTransition = { fadeIn(tween(MpingeMotion.DurBase, easing = MpingeMotion.Ease)) },
            exitTransition = { fadeOut(tween(MpingeMotion.DurFast)) },
            popEnterTransition = { fadeIn(tween(MpingeMotion.DurBase, easing = MpingeMotion.Ease)) },
            popExitTransition = { fadeOut(tween(MpingeMotion.DurFast)) },
        ) {
            composable<HomeRoute> {
                HomeScreen(
                    api = api,
                    onProductClick = { slug -> navController.navigate("product/$slug") },
                    onShopClick = { navController.navigate(ShopRoute) },
                    onLookbookClick = { navController.navigate(LookbookRoute) },
                )
            }
            composable<ShopRoute> {
                ShopScreen(api = api) { slug -> navController.navigate("product/$slug") }
            }
            composable(
                "product/{slug}",
                enterTransition = {
                    slideInVertically(tween(MpingeMotion.DurBase, easing = MpingeMotion.Ease)) { it / 6 } +
                        fadeIn(tween(MpingeMotion.DurBase, easing = MpingeMotion.Ease))
                },
                exitTransition = { fadeOut(tween(MpingeMotion.DurFast)) },
                popExitTransition = { fadeOut(tween(MpingeMotion.DurFast)) },
            ) { backStackEntry ->
                val slug = backStackEntry.arguments?.getString("slug") ?: ""
                ProductDetailScreen(
                    api = api,
                    slug = slug,
                    wishlist = wishlist,
                    cartCount = cartCount,
                    onBack = { navController.popBackStack() },
                    onAddToBag = { navController.navigate(BagRoute) },
                )
            }
            composable<BagRoute> {
                BagScreen(
                    api = api,
                    cartCount = cartCount,
                    onCheckout = {
                        if (session.isSignedIn) navController.navigate(CheckoutRoute)
                        else navController.navigate(AuthRoute)
                    },
                    onProductClick = { slug -> navController.navigate("product/$slug") },
                )
            }
            composable<AccountRoute> {
                AccountScreen(
                    session = session,
                    onWishlistClick = { navController.navigate(WishlistRoute) },
                    onOrdersClick = { navController.navigate(OrdersRoute) },
                    onNotificationsClick = { navController.navigate(NotificationsRoute) },
                    onSignIn = { navController.navigate(AuthRoute) },
                )
            }
            composable<OrdersRoute> {
                OrdersScreen(
                    api = api,
                    onOrderClick = { orderId -> navController.navigate("order/$orderId") },
                    onBack = { navController.popBackStack() },
                )
            }
            composable("order/{orderId}") { backStackEntry ->
                val orderId = backStackEntry.arguments?.getString("orderId")?.toIntOrNull() ?: 0
                OrderDetailScreen(
                    api = api,
                    orderId = orderId,
                    onBack = { navController.popBackStack() },
                    chatSocket = chatSocket,
                )
            }
            composable<NotificationsRoute> {
                NotificationsScreen(
                    api = api,
                    onBack = { navController.popBackStack() },
                )
            }
            composable<WishlistRoute> {
                WishlistScreen(
                    api = api,
                    wishlist = wishlist,
                    onProductClick = { slug -> navController.navigate("product/$slug") },
                    onBack = { navController.popBackStack() },
                )
            }
            composable<LookbookRoute> {
                LookbookScreen(
                    onProductClick = { slug -> navController.navigate("product/$slug") },
                    onBack = { navController.popBackStack() },
                )
            }
            composable<AuthRoute> {
                AuthScreen(
                    session = session,
                    onAuthenticated = { navController.popBackStack() },
                )
            }
            composable<CheckoutRoute> {
                CheckoutScreen(
                    api = api,
                    session = session,
                    onBack = { navController.popBackStack() },
                    onOrderPlaced = {
                        navController.navigate(BagRoute) {
                            popUpTo(BagRoute) { inclusive = true }
                        }
                    },
                )
            }
        }
    }
}
