package com.mpinge.boutique.design.components

import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberUpdatedState
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.LocalLifecycleOwner
import androidx.compose.ui.unit.dp
import androidx.compose.ui.viewinterop.AndroidView
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.LifecycleEventObserver
import com.mpinge.boutique.design.MpingeColors
import org.maplibre.android.camera.CameraPosition
import org.maplibre.android.geometry.LatLng
import org.maplibre.android.maps.MapLibreMap
import org.maplibre.android.maps.MapView
import org.maplibre.android.maps.Style
import org.maplibre.android.style.layers.CircleLayer
import org.maplibre.android.style.layers.PropertyFactory
import org.maplibre.android.style.sources.GeoJsonSource
import org.maplibre.geojson.Feature
import org.maplibre.geojson.FeatureCollection
import org.maplibre.geojson.Point
import kotlin.math.asin
import kotlin.math.cos
import kotlin.math.sin
import kotlin.math.sqrt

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
    val context = LocalContext.current
    val lifecycle = LocalLifecycleOwner.current.lifecycle
    val currentOnCenter = rememberUpdatedState(onCenterChanged)
    val currentOnSelect = rememberUpdatedState(onStoreSelected)
    val currentStores = rememberUpdatedState(stores)
    val mapRef = remember { mutableStateOf<MapLibreMap?>(null) }
    val storesSource = remember { mutableStateOf<GeoJsonSource?>(null) }
    val selectedSource = remember { mutableStateOf<GeoJsonSource?>(null) }

    val mapView = remember {
        MapView(context).apply {
            onCreate(null)
            getMapAsync { map ->
                map.setStyle(Style.Builder().fromUri(STYLE_URL)) { style ->
                    val allSource = GeoJsonSource(SOURCE_STORES, storesToFeatureCollection(currentStores.value))
                    val oneSource = GeoJsonSource(SOURCE_SELECTED, FeatureCollection.fromFeatures(emptyArray()))
                    style.addSource(allSource)
                    style.addSource(oneSource)
                    style.addLayer(
                        CircleLayer(LAYER_STORES, SOURCE_STORES).withProperties(
                            PropertyFactory.circleColor(android.graphics.Color.parseColor("#8F2D56")),
                            PropertyFactory.circleRadius(6f),
                            PropertyFactory.circleStrokeWidth(2f),
                            PropertyFactory.circleStrokeColor(android.graphics.Color.WHITE),
                        ),
                    )
                    style.addLayer(
                        CircleLayer(LAYER_SELECTED, SOURCE_SELECTED).withProperties(
                            PropertyFactory.circleColor(android.graphics.Color.parseColor("#C4A46B")),
                            PropertyFactory.circleRadius(9f),
                            PropertyFactory.circleStrokeWidth(2f),
                            PropertyFactory.circleStrokeColor(android.graphics.Color.WHITE),
                        ),
                    )
                    storesSource.value = allSource
                    selectedSource.value = oneSource
                    map.addOnMapClickListener { point ->
                        nearestStore(currentStores.value, point.latitude, point.longitude)
                            ?.let { currentOnSelect.value(it.id) }
                        true
                    }
                    map.addOnCameraIdleListener {
                        map.cameraPosition.target?.let { target ->
                            currentOnCenter.value(target.latitude, target.longitude)
                        }
                    }
                    mapRef.value = map
                }
                map.cameraPosition = CameraPosition.Builder()
                    .target(LatLng(latitude, longitude))
                    .zoom(5.5)
                    .build()
            }
        }
    }

    LaunchedEffect(stores) {
        storesSource.value?.setGeoJson(storesToFeatureCollection(stores))
    }

    LaunchedEffect(selectedStoreId) {
        val selected = stores.firstOrNull { it.id == selectedStoreId }
        selectedSource.value?.setGeoJson(
            if (selected == null) FeatureCollection.fromFeatures(emptyArray())
            else storesToFeatureCollection(listOf(selected)),
        )
    }

    DisposableEffect(lifecycle) {
        val observer = LifecycleEventObserver { _, event ->
            when (event) {
                Lifecycle.Event.ON_START -> mapView.onStart()
                Lifecycle.Event.ON_RESUME -> mapView.onResume()
                Lifecycle.Event.ON_PAUSE -> mapView.onPause()
                Lifecycle.Event.ON_STOP -> mapView.onStop()
                else -> Unit
            }
        }
        lifecycle.addObserver(observer)
        onDispose {
            lifecycle.removeObserver(observer)
            mapView.onDestroy()
        }
    }

    Box(modifier = modifier) {
        AndroidView(factory = { mapView }, modifier = Modifier.fillMaxSize())
        Box(
            modifier = Modifier
                .align(Alignment.Center)
                .size(10.dp)
                .background(MpingeColors.Rose, CircleShape),
        )
        Box(
            modifier = Modifier
                .align(Alignment.Center)
                .size(18.dp)
                .background(Color.Transparent),
        )
    }
}

private fun storesToFeatureCollection(stores: List<MapStore>): FeatureCollection =
    FeatureCollection.fromFeatures(
        stores.map { store ->
            Feature.fromGeometry(Point.fromLngLat(store.longitude, store.latitude)).apply {
                addStringProperty("id", store.id)
                addStringProperty("name", store.name)
            }
        }.toTypedArray(),
    )

private fun nearestStore(stores: List<MapStore>, lat: Double, lng: Double): MapStore? =
    stores.minByOrNull { haversineKm(lat, lng, it.latitude, it.longitude) }
        ?.takeIf { haversineKm(lat, lng, it.latitude, it.longitude) <= 25.0 }

private fun haversineKm(lat1: Double, lng1: Double, lat2: Double, lng2: Double): Double {
    val dLat = Math.toRadians(lat2 - lat1)
    val dLng = Math.toRadians(lng2 - lng1)
    val a = sin(dLat / 2) * sin(dLat / 2) +
        cos(Math.toRadians(lat1)) * cos(Math.toRadians(lat2)) * sin(dLng / 2) * sin(dLng / 2)
    return 2 * 6371.0 * asin(sqrt(a))
}

private const val STYLE_URL = "https://tiles.openfreemap.org/styles/liberty"
private const val SOURCE_STORES = "pep-stores"
private const val SOURCE_SELECTED = "pep-selected"
private const val LAYER_STORES = "pep-stores-layer"
private const val LAYER_SELECTED = "pep-selected-layer"
