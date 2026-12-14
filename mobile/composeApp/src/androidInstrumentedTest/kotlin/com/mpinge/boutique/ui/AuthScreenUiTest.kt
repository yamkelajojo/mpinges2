package com.mpinge.boutique.ui

import androidx.compose.ui.test.assertIsNotEnabled
import androidx.compose.ui.test.junit4.createComposeRule
import androidx.compose.ui.test.onNodeWithText
import androidx.compose.ui.test.performClick
import androidx.test.ext.junit.runners.AndroidJUnit4
import com.mpinge.boutique.data.session.AuthSession
import com.mpinge.boutique.design.MpingeTheme
import com.mpinge.boutique.ui.auth.AuthScreen
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith

@RunWith(AndroidJUnit4::class)
class AuthScreenUiTest {

    @get:Rule
    val compose = createComposeRule()

    private fun setContent() {
        val api = mockApi { jsonResponse("""{"detail":"not used"}""") }
        compose.setContent {
            MpingeTheme {
                AuthScreen(session = AuthSession(api, InMemoryTokenStore()), onAuthenticated = {})
            }
        }
    }

    @Test
    fun starts_on_sign_in_and_toggles_to_register() {
        setContent()

        compose.onNodeWithText("Welcome back").assertExists()

        compose.onNodeWithText("New here? Create an account").performClick()

        compose.onNodeWithText("Join the House").assertExists()
    }

    @Test
    fun create_account_button_is_disabled_until_fields_filled() {
        setContent()
        compose.onNodeWithText("New here? Create an account").performClick()

        compose.onNodeWithText("Create account").assertIsNotEnabled()
    }
}
