package com.mpinge.boutique.design.components

import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier

/**
 * A map with a fixed centre pin: panning the map reports the new centre so
 * checkout can attach lat/lng to the delivery address. Android renders
 * MapLibre; other targets show nothing until built.
 */
@Composable
expect fun MapPinPicker(
    latitude: Double,
    longitude: Double,
    onCenterChanged: (latitude: Double, longitude: Double) -> Unit,
    modifier: Modifier,
)
