package com.mpinge.boutique

import androidx.compose.runtime.Composable
import com.mpinge.boutique.design.MpingeTheme
import com.mpinge.boutique.navigation.MpingeNavHost

@Composable
fun App() {
    MpingeTheme { MpingeNavHost() }
}
