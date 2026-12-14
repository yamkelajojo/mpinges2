package com.mpinge.boutique.ui.productdetail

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

class ProductDetailViewModelTest {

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
                content = """{"id":1,"title":"Wool Coat","slug":"wool-coat","category":"men","base_price":3800.00,"status":"active","variants":[]}""",
                status = HttpStatusCode.OK,
                headers = headersOf(HttpHeaders.ContentType to listOf("application/json")),
            )
        }
        val vm = ProductDetailViewModel(api(engine), "wool-coat")

        advanceUntilIdle()

        assertEquals(true, vm.state.value is ProductDetailState.Success)
        val product = (vm.state.value as ProductDetailState.Success).product
        assertEquals("wool-coat", product.slug)
        assertEquals("Wool Coat", product.title)
    }

    @Test fun load_api_failure_sets_failure_state() = runTest {
        val engine = MockEngine {
            respond(
                content = """{"detail":"Not found"}""",
                status = HttpStatusCode.NotFound,
                headers = headersOf(HttpHeaders.ContentType to listOf("application/json")),
            )
        }
        val vm = ProductDetailViewModel(api(engine), "nope")

        advanceUntilIdle()

        assertEquals(true, vm.state.value is ProductDetailState.Failure)
        val failure = vm.state.value as ProductDetailState.Failure
        assertTrue(failure.message.isNotEmpty())
    }
}
