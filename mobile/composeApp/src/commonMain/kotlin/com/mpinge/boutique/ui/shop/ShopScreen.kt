package com.mpinge.boutique.ui.shop

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.lazy.grid.GridCells
import androidx.compose.foundation.lazy.grid.LazyVerticalGrid
import androidx.compose.foundation.lazy.grid.items
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.material3.pulltorefresh.PullToRefreshBox
import androidx.compose.runtime.Composable
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.remember
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import com.mpinge.boutique.data.api.MpingeApi
import com.mpinge.boutique.design.MpingeColors
import com.mpinge.boutique.design.MpingeDimens
import com.mpinge.boutique.design.components.PlaceholderScreen
import com.mpinge.boutique.design.components.ProductCardSkeleton

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun ShopScreen(
    api: MpingeApi,
    onProductClick: (String) -> Unit,
) {
    val viewModel: CatalogueViewModel = remember { CatalogueViewModel(api) }
    val state = viewModel.state.collectAsState().value
    val refreshing = viewModel.refreshing.collectAsState().value

    PullToRefreshBox(
        isRefreshing = refreshing,
        onRefresh = { viewModel.refresh() },
        modifier = Modifier.fillMaxSize(),
    ) {
        when (state) {
            is CatalogueState.Loading -> {
                LazyVerticalGrid(
                    modifier = Modifier.fillMaxSize().padding(horizontal = MpingeDimens.Gutter),
                    columns = GridCells.Adaptive(minSize = 150.dp),
                    verticalArrangement = Arrangement.spacedBy(20.dp),
                    horizontalArrangement = Arrangement.spacedBy(16.dp),
                    userScrollEnabled = false,
                ) {
                    items(6) { ProductCardSkeleton(modifier = Modifier.fillMaxWidth()) }
                }
            }
            is CatalogueState.Failure -> {
                Column(
                    modifier = Modifier
                        .fillMaxSize()
                        .padding(horizontal = 24.dp)
                        .padding(top = 96.dp),
                ) {
                    Text(
                        text = "We couldn't load the collection.",
                        style = MaterialTheme.typography.titleMedium,
                        color = MpingeColors.Ink,
                    )
                    Text(
                        text = state.message,
                        style = MaterialTheme.typography.bodyLarge,
                        color = MpingeColors.InkMuted,
                    )
                }
            }
            is CatalogueState.Success -> {
                if (state.products.isEmpty()) {
                    PlaceholderScreen(
                        title = "Catalogue",
                        subtitle = "No pieces match your selection.",
                    )
                } else {
                    LazyVerticalGrid(
                        modifier = Modifier.fillMaxSize().padding(horizontal = MpingeDimens.Gutter),
                        columns = GridCells.Adaptive(minSize = 150.dp),
                        verticalArrangement = Arrangement.spacedBy(20.dp),
                        horizontalArrangement = Arrangement.spacedBy(16.dp),
                    ) {
                        items(state.products, key = { it.slug }) { product ->
                            ProductCard(
                                product = product,
                                onClick = { onProductClick(product.slug) },
                                modifier = Modifier.fillMaxWidth(),
                            )
                        }
                    }
                }
            }
        }
    }
}
