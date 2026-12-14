package com.mpinge.boutique.navigation

import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.outlined.Home
import androidx.compose.material.icons.outlined.Person
import androidx.compose.material.icons.outlined.ShoppingBag
import androidx.compose.material.icons.outlined.Storefront
import androidx.compose.material3.Badge
import androidx.compose.material3.BadgedBox
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.NavigationBar
import androidx.compose.material3.NavigationBarItem
import androidx.compose.material3.NavigationBarItemDefaults
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.unit.dp
import com.mpinge.boutique.design.MpingeColors

private data class Tab(val route: Any, val label: String, val icon: ImageVector)

private val tabs = listOf(
    Tab(HomeRoute, "Home", Icons.Outlined.Home),
    Tab(ShopRoute, "Shop", Icons.Outlined.Storefront),
    Tab(BagRoute, "Bag", Icons.Outlined.ShoppingBag),
    Tab(AccountRoute, "Account", Icons.Outlined.Person),
)

@Composable
fun MpingeTabBar(selected: Any, onSelect: (Any) -> Unit, bagCount: Int = 0) {
    NavigationBar(
        containerColor = MpingeColors.Surface,
        tonalElevation = 0.dp,
    ) {
        tabs.forEach { tab ->
            NavigationBarItem(
                selected = selected == tab.route,
                onClick = { onSelect(tab.route) },
                icon = {
                    if (tab.route == BagRoute && bagCount > 0) {
                        BadgedBox(
                            badge = {
                                Badge(containerColor = MpingeColors.Rose) {
                                    Text(bagCount.toString(), color = MpingeColors.Surface)
                                }
                            },
                        ) { Icon(tab.icon, contentDescription = tab.label) }
                    } else {
                        Icon(tab.icon, contentDescription = tab.label)
                    }
                },
                label = { Text(tab.label, style = MaterialTheme.typography.labelSmall) },
                colors = NavigationBarItemDefaults.colors(
                    selectedIconColor = MpingeColors.Rose,
                    selectedTextColor = MpingeColors.Rose,
                    indicatorColor = MpingeColors.BlushSoft,
                    unselectedIconColor = MpingeColors.InkMuted,
                    unselectedTextColor = MpingeColors.InkMuted,
                ),
            )
        }
    }
}
