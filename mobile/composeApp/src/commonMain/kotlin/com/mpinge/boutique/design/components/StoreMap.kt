package com.mpinge.boutique.design.components

import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier

/** A delivery point drawn on the store map. */
data class MapStore(
    val id: String,
    val name: String,
    val latitude: Double,
    val longitude: Double,
)

/**
 * A map of PEP PAXI points. Dragging reports the new centre (the customer's
 * area) and tapping a store marker reports its id. Android renders MapLibre;
 * other targets show nothing until built.
 */
@Composable
expect fun StoreMap(
    stores: List<MapStore>,
    selectedStoreId: String?,
    latitude: Double,
    longitude: Double,
    onCenterChanged: (latitude: Double, longitude: Double) -> Unit,
    onStoreSelected: (storeId: String) -> Unit,
    modifier: Modifier,
)
