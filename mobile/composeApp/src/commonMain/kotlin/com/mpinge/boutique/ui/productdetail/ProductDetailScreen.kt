package com.mpinge.boutique.ui.productdetail

import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.Button
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Text
import androidx.compose.material3.TopAppBar
import androidx.compose.runtime.Composable
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.remember
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.mpinge.boutique.data.api.MpingeApi
import com.mpinge.boutique.data.api.dto.Product
import com.mpinge.boutique.design.MpingeColors
import com.mpinge.boutique.design.MpingeDimens
import com.mpinge.boutique.design.components.PlaceholderScreen

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun ProductDetailScreen(api: MpingeApi, slug: String) {
    val viewModel: ProductDetailViewModel = remember { ProductDetailViewModel(api, slug) }
    val state = viewModel.state.collectAsState().value

    when (state) {
        is ProductDetailState.Loading -> {
            PlaceholderScreen(
                title = "Product",
                subtitle = "Loading the piece…",
            )
        }
        is ProductDetailState.Failure -> {
            Scaffold(
                containerColor = MpingeColors.Canvas,
            ) { padding ->
                Column(
                    modifier = Modifier
                        .fillMaxSize()
                        .padding(padding)
                        .padding(horizontal = 24.dp),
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
        }
        is ProductDetailState.Success -> {
            ProductDetailContent(product = state.product)
        }
    }
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
private fun ProductDetailContent(product: Product) {
    Scaffold(
        containerColor = MpingeColors.Canvas,
        topBar = {
            TopAppBar(
                title = { Text(text = product.title) },
                colors = androidx.compose.material3.TopAppBarDefaults.topAppBarColors(
                    containerColor = MpingeColors.Canvas,
                ),
            )
        },
    ) { padding ->
        Column(
            modifier = Modifier
                .fillMaxSize()
                .padding(padding)
                .padding(horizontal = 24.dp),
            verticalArrangement = Arrangement.spacedBy(20.dp),
        ) {
            // Image placeholder — art arrives in M2 (Coil KMP not resolving in commonMain)
            Box(
                modifier = Modifier
                    .fillMaxWidth()
                    .height(320.dp)
                    .background(MpingeColors.Stone, androidx.compose.foundation.shape.RoundedCornerShape(MpingeDimens.CardRadius)),
            )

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
                    letterSpacing = 1.sp,
                )
            }

            Text(
                text = "£${product.base_price}",
                style = MaterialTheme.typography.headlineMedium,
                color = MpingeColors.Rose,
                fontWeight = androidx.compose.ui.text.font.FontWeight.Medium,
            )

            product.description?.let { description ->
                Text(
                    text = description,
                    style = MaterialTheme.typography.bodyLarge,
                    color = MpingeColors.InkSoft,
                    lineHeight = 24.sp,
                )
            }

            LazyColumn(
                modifier = Modifier.fillMaxWidth(),
                verticalArrangement = Arrangement.spacedBy(12.dp),
            ) {
                items(product.variants, key = { it.sku }) { variant ->
                    Text(
                        text = "${variant.size} · ${variant.color_name} · £${variant.price} · ${variant.stock} left",
                        style = MaterialTheme.typography.bodyMedium,
                        color = MpingeColors.InkSoft,
                    )
                }
            }

            Button(
                modifier = Modifier
                    .fillMaxWidth()
                    .padding(top = 16.dp),
                onClick = {},
                colors = androidx.compose.material3.ButtonDefaults.buttonColors(
                    containerColor = MpingeColors.Rose,
                ),
            ) {
                Text(text = "Add to bag")
            }
        }
    }
}
