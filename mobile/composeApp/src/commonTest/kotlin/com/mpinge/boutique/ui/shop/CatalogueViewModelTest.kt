package com.mpinge.boutique.ui.shop

import com.mpinge.boutique.data.api.MpingeApi
import com.mpinge.boutique.data.api.createMpingeHttpClient
import com.mpinge.boutique.data.api.dto.Product
import io.ktor.client.engine.mock.MockEngine
import io.ktor.client.engine.mock.respond
import io.ktor.http.HttpHeaders
import io.ktor.http.HttpStatusCode
import io.ktor.http.headersOf
import kotlinx.coroutines.test.advanceUntilIdle
import kotlinx.coroutines.test.runTest
import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertTrue

class CatalogueViewModelTest {

    private fun api(engine: MockEngine) = MpingeApi(
        client = createMpingeHttpClient(
            engine = engine,
            tokenProvider = { null },
            cartSessionProvider = { null },
            onCartSession = {},
        ),
        baseUrl = "http://test/api/v1",
    )

    @Test fun load_sets_loading_then_success() = runTest {
        val engine = MockEngine {
            respond(
                content = """[{\n                    "id": 1,\n                    "title": "Silk Evening Dress",\n                    "slug": "silk-evening-dress",\n                    "category": "women",\n                    "base_price": 2450.00,\n                    "status": "active",\n                    "variants": []\n                }]""",
                status = HttpStatusCode.OK,
                headers = headersOf(HttpHeaders.ContentType to listOf("application/json")),
            )
        }
        val vm = CatalogueViewModel(api(engine))

        advanceUntilIdle()

        assertEquals(true, vm.state.value is CatalogueState.Success)
        val products = (vm.state.value as CatalogueState.Success).products
        assertEquals(1, products.size)
        assertEquals("Silk Evening Dress", products.first().title)
    }

    @Test fun load_api_failure_sets_failure_state() = runTest {
        val engine = MockEngine {
            respond(
                content = """{"detail":"Server error"}""",
                status = HttpStatusCode.InternalServerError,
                headers = headersOf(HttpHeaders.ContentType to listOf("application/json")),
            )
        }
        val vm = CatalogueViewModel(api(engine))

        advanceUntilIdle()

        assertEquals(true, vm.state.value is CatalogueState.Failure)
        val failure = vm.state.value as CatalogueState.Failure
        assertTrue(failure.message.isNotEmpty())
    }
}
