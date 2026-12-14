package com.mpinge.boutique.ui.home

import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyRow
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.remember
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import com.mpinge.boutique.data.api.MpingeApi
import com.mpinge.boutique.design.MpingeColors
import com.mpinge.boutique.design.MpingeDimens
import com.mpinge.boutique.design.components.ProductImage
import com.mpinge.boutique.ui.shop.ProductCard

@Composable
fun HomeScreen(
    api: MpingeApi,
    onProductClick: (String) -> Unit,
    onShopClick: () -> Unit,
    onLookbookClick: () -> Unit = {},
) {
    val viewModel: HomeViewModel = remember { HomeViewModel(api) }
    val state = viewModel.state.collectAsState().value

    Column(
        modifier = Modifier
            .fillMaxSize()
            .verticalScroll(rememberScrollState()),
    ) {
        Hero(onShopClick = onShopClick, onLookbookClick = onLookbookClick)

        when (state) {
            is HomeState.Loading -> SectionCaption("Curating the atelier…")

            is HomeState.Failure -> Column(
                modifier = Modifier.padding(horizontal = MpingeDimens.Gutter),
                verticalArrangement = Arrangement.spacedBy(12.dp),
            ) {
                SectionCaption("We couldn't reach the atelier.")
                Text(
                    text = state.message,
                    style = MaterialTheme.typography.bodyMedium,
                    color = MpingeColors.InkMuted,
                )
                Button(
                    onClick = { viewModel.refresh() },
                    colors = ButtonDefaults.buttonColors(containerColor = MpingeColors.Rose),
                ) { Text("Try again") }
            }

            is HomeState.Success -> {
                if (state.featured.isNotEmpty()) {
                    SectionHeader(title = "The Featured Edit", eyebrow = "Autumn / Winter '26")
                    LazyRow(
                        contentPadding = androidx.compose.foundation.layout.PaddingValues(
                            horizontal = MpingeDimens.Gutter,
                        ),
                        horizontalArrangement = Arrangement.spacedBy(14.dp),
                    ) {
                        items(state.featured, key = { it.slug }) { product ->
                            ProductCard(product = product, onClick = { onProductClick(product.slug) })
                        }
                    }
                }
                Spacer(Modifier.height(MpingeDimens.Section))
                SectionCaption("Atelier online · ${state.deliveryAdapter} delivery")
                Spacer(Modifier.height(MpingeDimens.Section))
            }
        }
    }
}

@Composable
private fun Hero(onShopClick: () -> Unit, onLookbookClick: () -> Unit) {
    Box(
        modifier = Modifier
            .fillMaxWidth()
            .height(420.dp)
            .background(MpingeColors.Velvet),
    ) {
        ProductImage(
            url = null,
            modifier = Modifier.fillMaxSize(),
            shape = RoundedCornerShape(0.dp),
        )
        Column(
            modifier = Modifier
                .align(Alignment.BottomStart)
                .padding(MpingeDimens.Gutter)
                .padding(bottom = 24.dp),
            verticalArrangement = Arrangement.spacedBy(14.dp),
        ) {
            Text(
                text = "AUTUMN / WINTER '26 · CHAPTER I",
                style = MaterialTheme.typography.labelSmall,
                color = MpingeColors.Gold,
            )
            Text(
                text = "Draped in quiet\nrose & stone.",
                style = MaterialTheme.typography.displayMedium,
                color = MpingeColors.Surface,
            )
            Text(
                text = "Small-batch silhouettes cut from mulberry silk, Eastern Cape merino and plum-toned velvet.",
                style = MaterialTheme.typography.bodyMedium,
                color = MpingeColors.BlushSoft,
            )
            Row(horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                Button(
                    onClick = onShopClick,
                    colors = ButtonDefaults.buttonColors(
                        containerColor = MpingeColors.Surface,
                        contentColor = MpingeColors.Ink,
                    ),
                    shape = RoundedCornerShape(MpingeDimens.ButtonRadius),
                ) { Text("Explore the collection", style = MaterialTheme.typography.labelLarge) }
                Text(
                    text = "Lookbook",
                    style = MaterialTheme.typography.labelLarge,
                    color = MpingeColors.BlushSoft,
                    modifier = Modifier
                        .align(Alignment.CenterVertically)
                        .clickable(onClick = onLookbookClick)
                        .padding(vertical = 8.dp),
                )
            }
        }
    }
}

@Composable
private fun SectionHeader(title: String, eyebrow: String) {
    Column(
        modifier = Modifier.padding(horizontal = MpingeDimens.Gutter, vertical = 20.dp),
        verticalArrangement = Arrangement.spacedBy(6.dp),
    ) {
        Text(
            text = eyebrow.uppercase(),
            style = MaterialTheme.typography.labelSmall,
            color = MpingeColors.InkMuted,
        )
        Text(text = title, style = MaterialTheme.typography.headlineMedium, color = MpingeColors.Ink)
    }
}

@Composable
private fun SectionCaption(text: String) {
    Text(
        text = text,
        style = MaterialTheme.typography.bodyLarge,
        color = MpingeColors.InkMuted,
        textAlign = TextAlign.Center,
        modifier = Modifier
            .fillMaxWidth()
            .padding(horizontal = MpingeDimens.Gutter),
    )
}
