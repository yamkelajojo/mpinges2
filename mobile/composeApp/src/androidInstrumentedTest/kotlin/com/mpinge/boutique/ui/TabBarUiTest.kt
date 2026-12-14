package com.mpinge.boutique.ui

import androidx.compose.ui.test.junit4.createComposeRule
import androidx.compose.ui.test.onNodeWithText
import androidx.compose.ui.test.performClick
import androidx.test.ext.junit.runners.AndroidJUnit4
import com.mpinge.boutique.design.MpingeTheme
import com.mpinge.boutique.navigation.HomeRoute
import com.mpinge.boutique.navigation.MpingeTabBar
import com.mpinge.boutique.navigation.ShopRoute
import org.junit.Assert.assertEquals
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith

@RunWith(AndroidJUnit4::class)
class TabBarUiTest {

    @get:Rule
    val compose = createComposeRule()

    @Test
    fun tapping_shop_reports_shop_route() {
        var selected: Any? = null
        compose.setContent {
            MpingeTheme {
                MpingeTabBar(selected = HomeRoute, onSelect = { selected = it })
            }
        }

        compose.onNodeWithText("Shop").performClick()

        assertEquals(ShopRoute, selected)
    }

    @Test
    fun bag_badge_shows_item_count() {
        compose.setContent {
            MpingeTheme {
                MpingeTabBar(selected = HomeRoute, onSelect = {}, bagCount = 3)
            }
        }

        compose.onNodeWithText("3", useUnmergedTree = true).assertExists()
    }
}
