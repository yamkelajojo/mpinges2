package com.mpinge.boutique.util

import android.content.Context

/**
 * Process-wide application context, set once by [com.mpinge.boutique.MpingeApplication],
 * so platform helpers (like opening a checkout URL) don't need to thread a Context
 * through common code.
 */
object AppContextHolder {
    var appContext: Context? = null
}
