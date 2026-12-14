package com.mpinge.boutique.data.api

import io.ktor.client.engine.mock.MockEngine
import io.ktor.client.engine.mock.respond
import io.ktor.http.HttpHeaders
import io.ktor.http.HttpStatusCode
import io.ktor.http.headersOf
import kotlinx.coroutines.test.runTest
import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertFailsWith
import kotlin.test.assertTrue

class MpingeApiTest {
    private var lastAuth: String? = null
    private val capturedCartSessions = mutableListOf<String>()

    private fun api(engine: MockEngine) = MpingeApi(
        client = createMpingeHttpClient(
            engine = engine,
            tokenProvider = { "test-token" },
            cartSessionProvider = { "cart-123" },
            onCartSession = { capturedCartSessions += it },
        ),
        baseUrl = "http://test/api/v1",
    )

    @Test fun sends_bearer_token_and_cart_session() = runTest {
        var seenCart: String? = null
        val engine = MockEngine { request ->
            lastAuth = request.headers[HttpHeaders.Authorization]
            seenCart = request.headers["X-Cart-Session"]
            respond(
                content = """{"stripe_enabled":false,"delivery_adapter":"mock"}""",
                status = HttpStatusCode.OK,
                headers = headersOf(HttpHeaders.ContentType to listOf("application/json")),
            )
        }
        api(engine).storefrontConfig()
        assertEquals("Bearer test-token", lastAuth)
        assertEquals("cart-123", seenCart)
    }

    @Test fun captures_cart_session_from_response() = runTest {
        val engine = MockEngine {
            respond(
                content = """{"stripe_enabled":true,"delivery_adapter":"pep"}""",
                status = HttpStatusCode.OK,
                headers = headersOf(
                    HttpHeaders.ContentType to listOf("application/json"),
                    "X-Cart-Session" to listOf("new-session"),
                ),
            )
        }
        api(engine).storefrontConfig()
        assertEquals(listOf("new-session"), capturedCartSessions)
    }

    @Test fun error_carries_status_and_detail() = runTest {
        val engine = MockEngine {
            respond(
                content = """{"detail":"Invalid email or password."}""",
                status = HttpStatusCode.Unauthorized,
                headers = headersOf(HttpHeaders.ContentType to listOf("application/json")),
            )
        }
        val error = assertFailsWith<ApiError> { api(engine).storefrontConfig() }
        assertEquals(401, error.status)
        assertEquals("Invalid email or password.", error.message)
    }

    @Test fun storefront_config_maps_snake_case_json() = runTest {
        val engine = MockEngine {
            respond(
                content = """{"settings":{},"stripe_enabled":true,"delivery_adapter":"pep"}""",
                status = HttpStatusCode.OK,
                headers = headersOf(HttpHeaders.ContentType to listOf("application/json")),
            )
        }
        val config = api(engine).storefrontConfig()
        assertTrue(config.stripeEnabled)
        assertEquals("pep", config.deliveryAdapter)
    }
}
