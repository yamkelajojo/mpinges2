package com.mpinge.boutique.data.session

import com.mpinge.boutique.data.api.MpingeApi
import com.mpinge.boutique.data.api.createMpingeHttpClient
import com.mpinge.boutique.data.local.SecureTokenStore
import io.ktor.client.engine.mock.MockEngine
import io.ktor.client.engine.mock.respond
import io.ktor.http.HttpHeaders
import io.ktor.http.HttpStatusCode
import io.ktor.http.headersOf
import kotlinx.coroutines.test.runTest
import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertFalse
import kotlin.test.assertNull
import kotlin.test.assertTrue

class AuthSessionTest {

    private class FakeTokenStore(var token: String? = null) : SecureTokenStore {
        override suspend fun getToken(): String? = token
        override suspend fun setToken(token: String?) { this.token = token }
    }

    private fun api(engine: MockEngine) = MpingeApi(
        client = createMpingeHttpClient(
            engine = engine,
            tokenProvider = { null },
            cartSessionProvider = { null },
            onCartSession = {},
        ),
        baseUrl = "http://test/api/v1",
    )

    private val tokenJson = """{"access_token":"jwt-123","token_type":"bearer","user":{"id":7,"name":"Naledi","email":"n@mpinge.test","role":"customer","is_active":true}}"""

    @Test fun login_stores_token_and_user() = runTest {
        val store = FakeTokenStore()
        val engine = MockEngine {
            respond(tokenJson, HttpStatusCode.OK, headersOf(HttpHeaders.ContentType, "application/json"))
        }
        val session = AuthSession(api(engine), store)

        val result = session.login("n@mpinge.test", "password123")

        assertTrue(result.isSuccess)
        assertEquals("jwt-123", store.token)
        assertEquals("Naledi", session.user.value?.name)
        assertTrue(session.isSignedIn)
    }

    @Test fun login_failure_keeps_signed_out() = runTest {
        val store = FakeTokenStore()
        val engine = MockEngine {
            respond("""{"detail":"Invalid email or password."}""", HttpStatusCode.Unauthorized, headersOf(HttpHeaders.ContentType, "application/json"))
        }
        val session = AuthSession(api(engine), store)

        val result = session.login("n@mpinge.test", "wrong")

        assertTrue(result.isFailure)
        assertNull(store.token)
        assertFalse(session.isSignedIn)
    }

    @Test fun restore_rehydrates_user_when_token_exists() = runTest {
        val store = FakeTokenStore(token = "jwt-123")
        val engine = MockEngine {
            respond("""{"id":7,"name":"Naledi","email":"n@mpinge.test","role":"customer","is_active":true}""", HttpStatusCode.OK, headersOf(HttpHeaders.ContentType, "application/json"))
        }
        val session = AuthSession(api(engine), store)

        session.restore()

        assertEquals("n@mpinge.test", session.user.value?.email)
    }

    @Test fun restore_clears_stale_token_on_failure() = runTest {
        val store = FakeTokenStore(token = "expired")
        val engine = MockEngine {
            respond("""{"detail":"Not authenticated"}""", HttpStatusCode.Unauthorized, headersOf(HttpHeaders.ContentType, "application/json"))
        }
        val session = AuthSession(api(engine), store)

        session.restore()

        assertNull(store.token)
        assertNull(session.user.value)
    }

    @Test fun logout_clears_token_and_user() = runTest {
        val store = FakeTokenStore(token = "jwt-123")
        val engine = MockEngine { request ->
            if (request.url.encodedPath.endsWith("/auth/me")) {
                respond("""{"id":7,"name":"Naledi","email":"n@mpinge.test","role":"customer","is_active":true}""", HttpStatusCode.OK, headersOf(HttpHeaders.ContentType, "application/json"))
            } else {
                respond("""{"ok":true}""", HttpStatusCode.OK, headersOf(HttpHeaders.ContentType, "application/json"))
            }
        }
        val session = AuthSession(api(engine), store)
        session.restore()

        session.logout()

        assertNull(store.token)
        assertNull(session.user.value)
    }
}
