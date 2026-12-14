package com.mpinge.boutique

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import coil3.ImageLoader
import coil3.compose.setSingletonImageLoaderFactory
import coil3.network.ktor3.KtorNetworkFetcherFactory
import coil3.request.crossfade
import com.mpinge.boutique.data.api.MpingeApi
import com.mpinge.boutique.data.local.WishlistStore
import com.mpinge.boutique.data.session.AuthSession
import com.mpinge.boutique.data.session.CartCountStore
import com.mpinge.boutique.data.session.ChatSocket
import org.koin.core.component.KoinComponent
import org.koin.core.component.inject

class MainActivity : ComponentActivity(), KoinComponent {

    private val api: MpingeApi by inject<MpingeApi>()
    private val wishlist: WishlistStore by inject<WishlistStore>()
    private val session: AuthSession by inject<AuthSession>()
    private val chatSocket: ChatSocket by inject<ChatSocket>()
    private val cartCount: CartCountStore by inject<CartCountStore>()

    override fun onCreate(savedInstanceState: Bundle?) {
        enableEdgeToEdge()
        super.onCreate(savedInstanceState)
        setContent {
            setSingletonImageLoaderFactory { context ->
                ImageLoader.Builder(context)
                    .components { add(KtorNetworkFetcherFactory()) }
                    .crossfade(true)
                    .build()
            }
            App(
                api = api,
                wishlist = wishlist,
                session = session,
                chatSocket = chatSocket,
                cartCount = cartCount,
            )
        }
    }
}
