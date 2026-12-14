package com.mpinge.boutique.ui

import androidx.compose.ui.test.junit4.createComposeRule
import androidx.compose.ui.test.onNodeWithText
import androidx.test.ext.junit.runners.AndroidJUnit4
import com.mpinge.boutique.design.MpingeTheme
import com.mpinge.boutique.ui.bag.BagScreen
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith

@RunWith(AndroidJUnit4::class)
class BagScreenUiTest {

    @get:Rule
    val compose = createComposeRule()

    @Test
    fun empty_cart_shows_invitation() {
        val api = mockApi { request ->
            check(request.url.encodedPath.endsWith("/cart"))
            jsonResponse(EMPTY_CART_JSON)
        }
        compose.setContent {
            MpingeTheme { BagScreen(api = api) }
        }

        compose.onNodeWithText("Your bag is empty. Pieces you add will be kept here.").assertExists()
    }
}
