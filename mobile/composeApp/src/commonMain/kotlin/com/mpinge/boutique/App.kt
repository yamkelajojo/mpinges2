package com.mpinge.boutique

import androidx.compose.animation.Crossfade
import androidx.compose.animation.core.tween
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import com.mpinge.boutique.data.api.MpingeApi
import com.mpinge.boutique.data.local.WishlistStore
import com.mpinge.boutique.data.session.AuthSession
import com.mpinge.boutique.data.session.CartCountStore
import com.mpinge.boutique.data.session.ChatSocket
import com.mpinge.boutique.design.MpingeMotion
import com.mpinge.boutique.design.MpingeTheme
import com.mpinge.boutique.navigation.MpingeNavHost
import com.mpinge.boutique.ui.splash.SplashScreen
import kotlinx.coroutines.delay

@Composable
fun App(
    api: MpingeApi,
    wishlist: WishlistStore,
    session: AuthSession,
    chatSocket: ChatSocket,
    cartCount: CartCountStore,
) {
    var showSplash by remember { mutableStateOf(true) }

    LaunchedEffect(Unit) {
        wishlist.load()
        session.restore()
        delay(MpingeMotion.DurZoom.toLong())
        showSplash = false
    }

    MpingeTheme {
        Crossfade(
            targetState = showSplash,
            animationSpec = tween(durationMillis = MpingeMotion.DurSlow),
            label = "splash-crossfade",
        ) { splash ->
            if (splash) {
                SplashScreen()
            } else {
                MpingeNavHost(
                    api = api,
                    wishlist = wishlist,
                    session = session,
                    chatSocket = chatSocket,
                    cartCount = cartCount,
                )
            }
        }
    }
}
