package com.mpinge.boutique

import androidx.compose.runtime.Composable
import com.mpinge.boutique.data.api.MpingeApi
import com.mpinge.boutique.design.MpingeTheme
import com.mpinge.boutique.navigation.MpingeNavHost

@Composable
fun App(api: MpingeApi) {
    MpingeTheme { MpingeNavHost(api = api) }
}
