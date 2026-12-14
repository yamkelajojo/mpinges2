package com.mpinge.boutique.ui

import androidx.compose.ui.test.junit4.createComposeRule
import androidx.compose.ui.test.onNodeWithText
import androidx.compose.ui.test.performClick
import androidx.test.ext.junit.runners.AndroidJUnit4
import com.mpinge.boutique.design.MpingeTheme
import com.mpinge.boutique.ui.productdetail.ProductDetailScreen
import io.ktor.http.HttpMethod
import org.junit.Assert.assertTrue
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith

@RunWith(AndroidJUnit4::class)
class ProductDetailUiTest {

    @get:Rule
    val compose = createComposeRule()

    private val productJson =
        """{"id":1,"title":"Silk Evening Dress","slug":"silk-evening-dress","category":"women","base_price":2450.0,"status":"active","images":[],"variants":[{"id":10,"product_id":1,"sku":"SED-S-RED","size":"S","color_name":"Red","price":2450.0,"stock":5},{"id":11,"product_id":1,"sku":"SED-M-RED","size":"M","color_name":"Red","price":2450.0,"stock":0}]}"""

    @Test
    fun selects_in_stock_variant_and_adds_to_bag() {
        var posted = false
        var navigated = false
        val api = mockApi { request ->
            when (request.method) {
                HttpMethod.Get -> jsonResponse(productJson)
                else -> {
                    posted = true
                    jsonResponse(
                        """{"id":1,"items":[{"id":1,"product_variant_id":10,"product_id":1,"product_title":"Silk Evening Dress","product_slug":"silk-evening-dress","sku":"SED-S-RED","size":"S","color_name":"Red","unit_price":2450.0,"quantity":1,"line_total":2450.0,"stock":5}],"item_count":1,"subtotal":2450.0,"shipping":0.0,"total":2450.0,"free_shipping_threshold":1500.0,"currency":"ZAR"}""",
                    )
                }
            }
        }

        compose.setContent {
            MpingeTheme {
                ProductDetailScreen(
                    api = api,
                    slug = "silk-evening-dress",
                    onAddToBag = { navigated = true },
                )
            }
        }

        compose.onNodeWithText("M · Red · R2,450").assertExists()
        compose.onNodeWithText("Sold out").assertExists()
        compose.onNodeWithText("Add to bag · R2,450").performClick()
        compose.waitForIdle()

        assertTrue(posted)
        assertTrue(navigated)
    }
}
