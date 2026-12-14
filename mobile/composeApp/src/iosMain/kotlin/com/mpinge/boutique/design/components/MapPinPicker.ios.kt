package com.mpinge.boutique.design.components

import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier

@Composable
actual fun MapPinPicker(
    latitude: Double,
    longitude: Double,
    onCenterChanged: (latitude: Double, longitude: Double) -> Unit,
    modifier: Modifier,
) {
    // TODO(iOS): render a MapLibre native map when the iOS target is built.
}
