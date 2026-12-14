package com.mpinge.boutique.util

import android.content.Intent
import android.net.Uri

actual fun openUrl(url: String) {
    val context = AppContextHolder.appContext ?: return
    val intent = Intent(Intent.ACTION_VIEW, Uri.parse(url)).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
    context.startActivity(intent)
}
