package com.mpinge.boutique.ui.shop

import com.mpinge.boutique.data.api.MpingeApi
import com.mpinge.boutique.data.api.createMpingeHttpClient
import io.ktor.client.engine.mock.MockEngine
import io.ktor.client.engine.mock.respond
import io.ktor.http.HttpHeaders
import io.ktor.http.HttpStatusCode
import io.ktor.http.headersOf
import kotlinx.coroutines.flow.first
import kotlinx.coroutines.test.StandardTestDispatcher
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
                content = """[{"id": 1, "title": "Silk Evening Dress", "slug": "silk-evening-dress", "category": "women", "base_price": 2450.00, "status": "active", "variants": []}]""",
                status = HttpStatusCode.OK,
                headers = headersOf(HttpHeaders.ContentType to listOf("application/json")),
            )
        }
        val vm = CatalogueViewModel(api(engine), dispatcher = StandardTestDispatcher(testScheduler))

        val state = vm.state.first { it !is CatalogueState.Loading }

        assertEquals(true, state is CatalogueState.Success)
        val products = (state as CatalogueState.Success).products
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
        val vm = CatalogueViewModel(api(engine), dispatcher = StandardTestDispatcher(testScheduler))

        val state = vm.state.first { it !is CatalogueState.Loading }

        assertEquals(true, state is CatalogueState.Failure)
        assertTrue((state as CatalogueState.Failure).message.isNotEmpty())
    }
}
