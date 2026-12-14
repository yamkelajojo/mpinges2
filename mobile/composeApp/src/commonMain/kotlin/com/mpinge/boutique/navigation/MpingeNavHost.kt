package com.mpinge.boutique.navigation

import androidx.compose.foundation.layout.padding
import androidx.compose.material3.Scaffold
import androidx.compose.runtime.Composable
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
import com.mpinge.boutique.design.MpingeColors
import com.mpinge.boutique.ui.account.AccountScreen
import com.mpinge.boutique.ui.bag.BagScreen
import com.mpinge.boutique.ui.home.HomeScreen
import com.mpinge.boutique.ui.productdetail.ProductDetailScreen
import com.mpinge.boutique.ui.shop.ShopScreen

@Composable
fun MpingeNavHost(api: MpingeApi, navController: NavHostController = rememberNavController()) {
    val backStack by navController.currentBackStackEntryAsState()
    val currentDestination = backStack?.destination
    val routes = listOf(HomeRoute, ShopRoute, BagRoute, AccountRoute)
    val selected = currentDestination?.let { dest ->
        routes.firstOrNull { dest.hasRoute(it::class) }
            ?: if (dest.route?.startsWith("product/") == true) ShopRoute else HomeRoute
    } ?: HomeRoute

    Scaffold(
        containerColor = MpingeColors.Canvas,
        bottomBar = {
            MpingeTabBar(
                selected = selected,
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
        ) {
            composable<HomeRoute> { HomeScreen(api = api) }
            composable<ShopRoute> { ShopScreen(api = api) { slug ->
                navController.navigate("product/$slug")
            } }
            composable("product/{slug}") { backStackEntry ->
                val slug = backStackEntry.arguments?.getString("slug") ?: ""
                ProductDetailScreen(api = api, slug = slug)
            }
            composable<BagRoute> { BagScreen() }
            composable<AccountRoute> { AccountScreen() }
        }
    }
}
