package com.mpinge.boutique.design

import kotlin.test.Test
import kotlin.test.assertEquals

class FormatTest {
    @Test fun whole_rand_has_no_decimals() = assertEquals("R2,450", formatZAR(2450f))

    @Test fun thousands_are_grouped() = assertEquals("R12,345", formatZAR(12345f))

    @Test fun cents_are_shown_when_present() = assertEquals("R1,234.50", formatZAR(1234.5f))

    @Test fun single_cent_pads_to_two_digits() = assertEquals("R99.05", formatZAR(99.05f))

    @Test fun zero_formats_cleanly() = assertEquals("R0", formatZAR(0f))

    @Test fun date_formats_iso_timestamp() = assertEquals("14 Dec 2026", formatDate("2026-12-14T10:30:00"))

    @Test fun date_handles_space_separator() = assertEquals("2 Jan 2025", formatDate("2025-01-02 09:05:00"))

    @Test fun date_time_includes_clock() = assertEquals("14 Dec 2026 · 10:30", formatDateTime("2026-12-14T10:30:00"))

    @Test fun date_time_without_clock_is_date_only() = assertEquals("14 Dec 2026", formatDateTime("2026-12-14"))

    @Test fun blank_date_is_empty() = assertEquals("", formatDate(null))
}
