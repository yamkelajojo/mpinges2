package com.mpinge.boutique.design.components

import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier

@Composable
actual fun StoreMap(
    stores: List<MapStore>,
    selectedStoreId: String?,
    latitude: Double,
    longitude: Double,
    onCenterChanged: (latitude: Double, longitude: Double) -> Unit,
    onStoreSelected: (storeId: String) -> Unit,
    modifier: Modifier,
) {
    // TODO(iOS): render a MapLibre native map when the iOS target is built.
}
