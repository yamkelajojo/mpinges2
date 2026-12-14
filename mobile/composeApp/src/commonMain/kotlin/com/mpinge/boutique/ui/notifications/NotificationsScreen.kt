package com.mpinge.boutique.ui.notifications

import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.outlined.ArrowBack
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.material3.TopAppBar
import androidx.compose.material3.TopAppBarDefaults
import androidx.compose.runtime.Composable
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.remember
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import com.mpinge.boutique.data.api.MpingeApi
import com.mpinge.boutique.data.api.dto.Notification
import com.mpinge.boutique.design.MpingeColors
import com.mpinge.boutique.design.MpingeDimens
import com.mpinge.boutique.design.components.PlaceholderScreen
import com.mpinge.boutique.design.formatDateTime

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun NotificationsScreen(
    api: MpingeApi,
    onBack: () -> Unit,
) {
    val viewModel: NotificationsViewModel = remember { NotificationsViewModel(api) }
    val state = viewModel.state.collectAsState().value

    Scaffold(
        containerColor = MpingeColors.Canvas,
        topBar = {
            TopAppBar(
                title = { Text("Notifications", style = MaterialTheme.typography.headlineMedium) },
                navigationIcon = {
                    IconButton(onClick = onBack) {
                        Icon(Icons.AutoMirrored.Outlined.ArrowBack, contentDescription = "Back", tint = MpingeColors.Ink)
                    }
                },
                actions = {
                    if (state is NotificationsState.Success && state.items.any { !it.is_read }) {
                        TextButton(onClick = { viewModel.markAllRead() }) {
                            Text("Mark all read", color = MpingeColors.Rose, style = MaterialTheme.typography.labelSmall)
                        }
                    }
                },
                colors = TopAppBarDefaults.topAppBarColors(containerColor = MpingeColors.Canvas),
            )
        },
    ) { padding ->
        when (val current = state) {
            is NotificationsState.Loading -> PlaceholderScreen("Notifications", "Listening for news…")
            is NotificationsState.Failure -> PlaceholderScreen("Notifications", current.message)
            is NotificationsState.Success -> {
                if (current.items.isEmpty()) {
                    PlaceholderScreen("Notifications", "Nothing new. Order updates will arrive here.")
                } else {
                    LazyColumn(modifier = Modifier.fillMaxSize().padding(padding).padding(horizontal = MpingeDimens.Gutter)) {
                        items(current.items, key = { it.id }) { item ->
                            NotificationRow(item = item, onClick = { viewModel.markRead(item) })
                            HorizontalDivider(color = MpingeColors.Border)
                        }
                    }
                }
            }
        }
    }
}

@Composable
private fun NotificationRow(item: Notification, onClick: () -> Unit) {
    Row(
        modifier = Modifier
            .fillMaxWidth()
            .clickable(onClick = onClick)
            .padding(vertical = 14.dp),
        horizontalArrangement = Arrangement.spacedBy(10.dp),
        verticalAlignment = Alignment.Top,
    ) {
        Box(
            modifier = Modifier
                .padding(top = 6.dp)
                .size(if (item.is_read) 6.dp else 8.dp)
                .background(if (item.is_read) MpingeColors.BorderStrong else MpingeColors.Rose, CircleShape),
        )
        Column(modifier = Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(3.dp)) {
            Text(
                item.title,
                style = MaterialTheme.typography.titleMedium,
                color = if (item.is_read) MpingeColors.InkSoft else MpingeColors.Ink,
            )
            Text(item.body, style = MaterialTheme.typography.bodyMedium, color = MpingeColors.InkMuted)
            Text(
                formatDateTime(item.created_at),
                style = MaterialTheme.typography.labelSmall,
                color = MpingeColors.InkMuted,
            )
        }
    }
}
