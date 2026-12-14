package com.mpinge.boutique

import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import com.mpinge.boutique.data.api.MpingeApi
import com.mpinge.boutique.data.local.WishlistStore
import com.mpinge.boutique.data.session.AuthSession
import com.mpinge.boutique.design.MpingeTheme
import com.mpinge.boutique.navigation.MpingeNavHost

@Composable
fun App(api: MpingeApi, wishlist: WishlistStore, session: AuthSession) {
    LaunchedEffect(Unit) {
        wishlist.load()
        session.restore()
    }
    MpingeTheme { MpingeNavHost(api = api, wishlist = wishlist, session = session) }
}
