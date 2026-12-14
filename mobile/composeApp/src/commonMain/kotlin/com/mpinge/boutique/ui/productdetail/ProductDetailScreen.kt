package com.mpinge.boutique.ui.productdetail

import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.pager.HorizontalPager
import androidx.compose.foundation.pager.rememberPagerState
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.outlined.ArrowBack
import androidx.compose.material.icons.outlined.Favorite
import androidx.compose.material.icons.outlined.FavoriteBorder
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Text
import androidx.compose.material3.TopAppBar
import androidx.compose.material3.TopAppBarDefaults
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.remember
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.hapticfeedback.HapticFeedbackType
import androidx.compose.ui.platform.LocalHapticFeedback
import androidx.compose.ui.unit.dp
import com.mpinge.boutique.data.api.MpingeApi
import com.mpinge.boutique.data.api.dto.Product
import com.mpinge.boutique.data.local.WishlistStore
import com.mpinge.boutique.data.session.CartCountStore
import com.mpinge.boutique.design.MpingeColors
import com.mpinge.boutique.design.MpingeDimens
import com.mpinge.boutique.design.components.PlaceholderScreen
import com.mpinge.boutique.design.components.ProductImage
import com.mpinge.boutique.design.formatZAR
import kotlinx.coroutines.launch
import androidx.compose.runtime.rememberCoroutineScope

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun ProductDetailScreen(
    api: MpingeApi,
    slug: String,
    wishlist: WishlistStore? = null,
    cartCount: CartCountStore? = null,
    onBack: () -> Unit = {},
    onAddToBag: (Product) -> Unit = {},
) {
    val viewModel: ProductDetailViewModel = remember(slug) { ProductDetailViewModel(api, slug, cartCount) }
    val state = viewModel.state.collectAsState().value

    when (state) {
        is ProductDetailState.Loading -> {
            PlaceholderScreen(title = "Product", subtitle = "Loading the piece…")
        }
        is ProductDetailState.Failure -> {
            Column(
                modifier = Modifier
                    .fillMaxSize()
                    .padding(horizontal = 24.dp)
                    .padding(top = 96.dp),
                verticalArrangement = Arrangement.spacedBy(8.dp),
            ) {
                Text(
                    text = "We couldn't load this piece.",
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
        is ProductDetailState.Success -> {
            ProductDetailContent(
                product = state.product,
                wishlist = wishlist,
                viewModel = viewModel,
                onBack = onBack,
                onAddToBag = onAddToBag,
            )
        }
    }
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
private fun ProductDetailContent(
    product: Product,
    wishlist: WishlistStore?,
    viewModel: ProductDetailViewModel,
    onBack: () -> Unit,
    onAddToBag: (Product) -> Unit,
) {
    val slugs = wishlist?.slugs?.collectAsState()?.value ?: emptySet()
    val saved = product.slug in slugs
    val scope = rememberCoroutineScope()
    val haptics = LocalHapticFeedback.current
    val selectedVariantId = viewModel.selectedVariantId.collectAsState().value
    val addState = viewModel.addState.collectAsState().value
    val selectedVariant = product.variants.firstOrNull { it.id == selectedVariantId }
    val onTap = {
        haptics.performHapticFeedback(HapticFeedbackType.LongPress)
    }

    LaunchedEffect(addState) {
        if (addState is AddToBagState.Added) {
            onAddToBag(product)
            viewModel.resetAddState()
        }
    }

    Scaffold(
        containerColor = MpingeColors.Canvas,
        topBar = {
            TopAppBar(
                title = {},
                navigationIcon = {
                    IconButton(onClick = onBack) {
                        Icon(
                            Icons.AutoMirrored.Outlined.ArrowBack,
                            contentDescription = "Back",
                            tint = MpingeColors.Ink,
                        )
                    }
                },
                actions = {
                    if (wishlist != null) {
                        IconButton(onClick = {
                            onTap()
                            scope.launch { wishlist.toggle(product.slug) }
                        }) {
                            Icon(
                                if (saved) Icons.Outlined.Favorite else Icons.Outlined.FavoriteBorder,
                                contentDescription = if (saved) "Remove from wishlist" else "Save to wishlist",
                                tint = if (saved) MpingeColors.Rose else MpingeColors.Ink,
                            )
                        }
                    }
                },
                colors = TopAppBarDefaults.topAppBarColors(containerColor = MpingeColors.Canvas),
            )
        },
    ) { padding ->
        Column(
            modifier = Modifier
                .fillMaxSize()
                .padding(padding)
                .verticalScroll(rememberScrollState())
                .padding(horizontal = 24.dp),
            verticalArrangement = Arrangement.spacedBy(18.dp),
        ) {
            val images = product.images.orEmpty()
            if (images.size > 1) {
                val pagerState = rememberPagerState { images.size }
                HorizontalPager(
                    state = pagerState,
                    modifier = Modifier.fillMaxWidth().height(360.dp),
                ) { page ->
                    ProductImage(
                        url = images[page],
                        contentDescription = product.title,
                        modifier = Modifier.fillMaxSize(),
                    )
                }
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.Center,
                    verticalAlignment = Alignment.CenterVertically,
                ) {
                    repeat(images.size) { index ->
                        Box(
                            modifier = Modifier
                                .padding(horizontal = 3.dp)
                                .size(if (index == pagerState.currentPage) 7.dp else 5.dp)
                                .background(
                                    if (index == pagerState.currentPage) MpingeColors.Rose else MpingeColors.BorderStrong,
                                    androidx.compose.foundation.shape.CircleShape,
                                ),
                        )
                    }
                }
            } else {
                ProductImage(
                    url = images.firstOrNull(),
                    contentDescription = product.title,
                    modifier = Modifier.fillMaxWidth().height(360.dp),
                )
            }

            Text(
                text = product.title,
                style = MaterialTheme.typography.displayMedium,
                color = MpingeColors.Ink,
            )

            product.category?.let {
                Text(
                    text = it.uppercase(),
                    style = MaterialTheme.typography.labelLarge,
                    color = MpingeColors.InkMuted,
                )
            }

            Text(
                text = formatZAR(product.base_price),
                style = MaterialTheme.typography.headlineMedium,
                color = MpingeColors.Rose,
            )

            product.description?.let { description ->
                Text(
                    text = description,
                    style = MaterialTheme.typography.bodyLarge,
                    color = MpingeColors.InkSoft,
                )
            }

            if (product.variants.isNotEmpty()) {
                HorizontalDivider(color = MpingeColors.Border)
                Text("SELECT A SIZE", style = MaterialTheme.typography.labelSmall, color = MpingeColors.InkMuted)
                product.variants.forEach { variant ->
                    val isSelected = variant.id == selectedVariantId
                    val soldOut = variant.stock <= 0
                    Row(
                        modifier = Modifier
                            .fillMaxWidth()
                            .border(
                                MpingeDimens.Hairline,
                                if (isSelected) MpingeColors.Rose else MpingeColors.Border,
                                RoundedCornerShape(MpingeDimens.CardRadius),
                            )
                            .background(
                                if (isSelected) MpingeColors.BlushSoft else MpingeColors.Surface,
                                RoundedCornerShape(MpingeDimens.CardRadius),
                            )
                            .clickable(enabled = !soldOut) {
                                onTap()
                                viewModel.selectVariant(variant.id)
                            }
                            .padding(horizontal = 12.dp, vertical = 10.dp),
                        horizontalArrangement = Arrangement.SpaceBetween,
                        verticalAlignment = Alignment.CenterVertically,
                    ) {
                        Text(
                            text = "${variant.size} · ${variant.color_name} · ${formatZAR(variant.price)}",
                            style = MaterialTheme.typography.bodyMedium,
                            color = if (soldOut) MpingeColors.InkMuted else MpingeColors.Ink,
                        )
                        Text(
                            text = if (soldOut) "Sold out" else "${variant.stock} left",
                            style = MaterialTheme.typography.labelSmall,
                            color = if (soldOut) MpingeColors.RoseHover else MpingeColors.InkMuted,
                        )
                    }
                }
            }

            if (addState is AddToBagState.Failed) {
                Text(addState.message, style = MaterialTheme.typography.bodyMedium, color = MpingeColors.RoseHover)
            }

            Button(
                modifier = Modifier
                    .fillMaxWidth()
                    .padding(vertical = 16.dp),
                enabled = selectedVariant != null && selectedVariant.stock > 0 && addState !is AddToBagState.Adding,
                onClick = {
                    onTap()
                    viewModel.addToBag()
                },
                colors = ButtonDefaults.buttonColors(containerColor = MpingeColors.Rose),
            ) {
                Text(
                    text = when {
                        addState is AddToBagState.Adding -> "Adding…"
                        selectedVariant == null -> "Select a size"
                        selectedVariant.stock <= 0 -> "Sold out"
                        else -> "Add to bag · ${formatZAR(selectedVariant.price)}"
                    },
                    style = MaterialTheme.typography.labelLarge,
                )
            }
        }
    }
}
