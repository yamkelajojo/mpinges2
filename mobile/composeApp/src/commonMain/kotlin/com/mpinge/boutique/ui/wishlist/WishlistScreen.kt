package com.mpinge.boutique.ui.wishlist

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.lazy.grid.GridCells
import androidx.compose.foundation.lazy.grid.LazyVerticalGrid
import androidx.compose.foundation.lazy.grid.items
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.outlined.ArrowBack
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Text
import androidx.compose.material3.TopAppBar
import androidx.compose.material3.TopAppBarDefaults
import androidx.compose.runtime.Composable
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.remember
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import com.mpinge.boutique.data.api.MpingeApi
import com.mpinge.boutique.data.local.WishlistStore
import com.mpinge.boutique.design.MpingeColors
import com.mpinge.boutique.design.MpingeDimens
import com.mpinge.boutique.design.components.PlaceholderScreen
import com.mpinge.boutique.ui.shop.ProductCard

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun WishlistScreen(
    api: MpingeApi,
    wishlist: WishlistStore,
    onProductClick: (String) -> Unit,
    onBack: () -> Unit,
) {
    val viewModel: WishlistViewModel = remember { WishlistViewModel(api, wishlist) }
    val state = viewModel.state.collectAsState().value

    Scaffold(
        containerColor = MpingeColors.Canvas,
        topBar = {
            TopAppBar(
                title = { Text("Wishlist", style = MaterialTheme.typography.headlineMedium) },
                navigationIcon = {
                    IconButton(onClick = onBack) {
                        Icon(
                            Icons.AutoMirrored.Outlined.ArrowBack,
                            contentDescription = "Back",
                            tint = MpingeColors.Ink,
                        )
                    }
                },
                colors = TopAppBarDefaults.topAppBarColors(containerColor = MpingeColors.Canvas),
            )
        },
    ) { padding ->
        when (state) {
            is WishlistState.Loading -> PlaceholderScreen(
                title = "Wishlist",
                subtitle = "Gathering your saved pieces…",
            )
            is WishlistState.Failure -> PlaceholderScreen(
                title = "Wishlist",
                subtitle = state.message,
            )
            is WishlistState.Success -> {
                if (state.products.isEmpty()) {
                    PlaceholderScreen(
                        title = "Wishlist",
                        subtitle = "Pieces you save will wait for you here.",
                    )
                } else {
                    LazyVerticalGrid(
                        modifier = Modifier
                            .fillMaxSize()
                            .padding(padding)
                            .padding(horizontal = MpingeDimens.Gutter),
                        columns = GridCells.Adaptive(minSize = 150.dp),
                        verticalArrangement = Arrangement.spacedBy(20.dp),
                        horizontalArrangement = Arrangement.spacedBy(16.dp),
                    ) {
                        items(state.products, key = { it.slug }) { product ->
                            ProductCard(product = product, onClick = { onProductClick(product.slug) })
                        }
                    }
                }
            }
        }
    }
}
