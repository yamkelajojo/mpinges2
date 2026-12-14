package com.mpinge.boutique.design

import kotlin.math.abs
import kotlin.math.roundToLong

/**
 * Mirrors the web storefront's `formatZAR`: `R2,450` for whole amounts and
 * `R2,450.50` when cents are present.
 */
fun formatZAR(amount: Float): String {
    val cents = (amount * 100).roundToLong()
    val sign = if (cents < 0) "-" else ""
    val absolute = abs(cents)
    val whole = absolute / 100
    val fraction = (absolute % 100).toInt()
    val grouped = whole.toString()
        .reversed()
        .chunked(3)
        .joinToString(",")
        .reversed()
    return if (fraction == 0) {
        "$sign R$grouped".trim()
    } else {
        "$sign R$grouped.${fraction.toString().padStart(2, '0')}".trim()
    }
}

private val Months = listOf(
    "Jan", "Feb", "Mar", "Apr", "May", "Jun",
    "Jul", "Aug", "Sep", "Oct", "Nov", "Dec",
)

/**
 * Formats an API timestamp (`2026-12-14T10:30:00` or space-separated) as
 * `14 Dec 2026` without pulling in a date library.
 */
fun formatDate(iso: String?): String {
    if (iso.isNullOrBlank()) return ""
    val datePart = iso.substringBefore('T').substringBefore(' ')
    val parts = datePart.split('-')
    if (parts.size != 3) return iso
    val month = Months.getOrNull((parts[1].toIntOrNull() ?: return iso) - 1) ?: return iso
    val day = parts[2].toIntOrNull() ?: return iso
    return "$day $month ${parts[0]}"
}

/** `14 Dec 2026 · 10:30` when a time component is present. */
fun formatDateTime(iso: String?): String {
    if (iso.isNullOrBlank()) return ""
    val date = formatDate(iso)
    val timePart = iso.substringAfter('T', "").ifBlank { iso.substringAfter(' ', "") }
    if (timePart.isBlank()) return date
    val hhmm = timePart.take(5)
    return "$date · $hhmm"
}
