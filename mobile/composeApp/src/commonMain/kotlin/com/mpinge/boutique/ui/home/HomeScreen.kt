package com.mpinge.boutique.ui.home

import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.padding
import androidx.compose.material3.Button
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.remember
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import com.mpinge.boutique.data.api.MpingeApi
import com.mpinge.boutique.design.components.PlaceholderScreen

@Composable
fun HomeScreen(api: MpingeApi) {
    val viewModel: HomeViewModel = remember { HomeViewModel(api) }
    val connection = viewModel.connection.collectAsState().value

    Column(
        modifier = Modifier
            .fillMaxSize()
            .padding(horizontal = 24.dp)
            .padding(top = 96.dp),
    ) {
        PlaceholderScreen(
            title = "Home",
            subtitle = when (connection) {
                is HomeConnection.Loading -> "Connecting to the atelier…"
                is HomeConnection.Connected -> "Atelier online · ${connection.deliveryAdapter} delivery"
                is HomeConnection.Failed -> connection.message
            },
        )
        if (connection is HomeConnection.Failed) {
            Button(
                onClick = { viewModel.refresh() },
                modifier = Modifier.padding(top = 16.dp),
            ) { Text("Retry") }
        }
    }
}
