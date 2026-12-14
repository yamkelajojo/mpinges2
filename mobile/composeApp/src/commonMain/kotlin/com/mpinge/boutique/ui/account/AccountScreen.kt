package com.mpinge.boutique.ui.account

import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.outlined.KeyboardArrowRight
import androidx.compose.material.icons.outlined.FavoriteBorder
import androidx.compose.material.icons.outlined.NotificationsNone
import androidx.compose.material.icons.outlined.Receipt
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.unit.dp
import com.mpinge.boutique.data.session.AuthSession
import com.mpinge.boutique.design.MpingeColors
import com.mpinge.boutique.design.MpingeDimens
import kotlinx.coroutines.launch

@Composable
fun AccountScreen(
    session: AuthSession,
    onWishlistClick: () -> Unit = {},
    onOrdersClick: () -> Unit = {},
    onNotificationsClick: () -> Unit = {},
    onSignIn: () -> Unit = {},
) {
    val user = session.user.collectAsState().value
    val scope = rememberCoroutineScope()

    Column(
        modifier = Modifier
            .fillMaxSize()
            .padding(horizontal = MpingeDimens.Gutter)
            .padding(top = 96.dp),
        verticalArrangement = Arrangement.spacedBy(14.dp),
    ) {
        if (user == null) {
            Text("Account", style = MaterialTheme.typography.displayMedium, color = MpingeColors.Ink)
            Text(
                "Sign in to keep your bag, orders and encrypted concierge together.",
                style = MaterialTheme.typography.bodyLarge,
                color = MpingeColors.InkMuted,
            )
            Button(
                onClick = onSignIn,
                colors = ButtonDefaults.buttonColors(containerColor = MpingeColors.Rose),
            ) { Text("Sign in or create an account") }
        } else {
            Text(
                text = "Hello, ${user.name}",
                style = MaterialTheme.typography.displayMedium,
                color = MpingeColors.Ink,
            )
            Text(
                text = user.email,
                style = MaterialTheme.typography.bodyLarge,
                color = MpingeColors.InkMuted,
            )
        }

        HorizontalDivider(color = MpingeColors.Border)

        if (user != null) {
            AccountRow(label = "Orders", onClick = onOrdersClick, icon = Icons.Outlined.Receipt)
            AccountRow(label = "Notifications", onClick = onNotificationsClick, icon = Icons.Outlined.NotificationsNone)
        }
        AccountRow(label = "Wishlist", onClick = onWishlistClick, icon = Icons.Outlined.FavoriteBorder)

        if (user != null) {
            TextButton(onClick = { scope.launch { session.logout() } }) {
                Text("Sign out", color = MpingeColors.Rose)
            }
        }
    }
}

@Composable
private fun AccountRow(label: String, onClick: () -> Unit, icon: ImageVector) {
    Row(
        modifier = Modifier
            .fillMaxWidth()
            .clickable(onClick = onClick)
            .padding(vertical = 14.dp),
        verticalAlignment = Alignment.CenterVertically,
        horizontalArrangement = Arrangement.spacedBy(14.dp),
    ) {
        Icon(icon, contentDescription = null, tint = MpingeColors.InkMuted)
        Text(
            text = label,
            style = MaterialTheme.typography.titleMedium,
            color = MpingeColors.Ink,
            modifier = Modifier.weight(1f),
        )
        Icon(
            Icons.AutoMirrored.Outlined.KeyboardArrowRight,
            contentDescription = null,
            tint = MpingeColors.InkMuted,
        )
    }
}
