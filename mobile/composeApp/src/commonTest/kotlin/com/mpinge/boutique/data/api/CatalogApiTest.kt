package com.mpinge.boutique.data.api

import com.mpinge.boutique.data.api.dto.Product
import io.ktor.client.engine.mock.MockEngine
import io.ktor.client.engine.mock.respond
import io.ktor.http.HttpHeaders
import io.ktor.http.HttpStatusCode
import io.ktor.http.headersOf
import kotlinx.coroutines.test.runTest
import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertFailsWith
import kotlin.test.assertNotNull
import kotlin.test.assertTrue

class CatalogApiTest {

    private fun api(engine: MockEngine) = MpingeApi(
        client = createMpingeHttpClient(
            engine = engine,
            tokenProvider = { null },
            cartSessionProvider = { null },
            onCartSession = {},
        ),
        baseUrl = "http://test/api/v1",
    )

    @Test fun list_products_unwraps_the_paged_envelope() = runTest {
        val engine = MockEngine {
            respond(
                content = """{
                    "items": [{
                    "id": 1,
                    "title": "Silk Evening Dress",
                    "slug": "silk-evening-dress",
                    "description": "Luxurious silk.",
                    "category": "women",
                    "base_price": 2450.00,
                    "images": ["https://cdn.mpinge.example/dress.jpg"],
                    "brand": "Mpinge's Atelier",
                    "season": "AW26",
                    "is_featured": true,
                    "status": "active",
                    "variants": [{
                        "id": 10,
                        "product_id": 1,
                        "sku": "SED-S-RED",
                        "size": "S",
                        "color_name": "Red",
                        "color_hex": "#C41E3A",
                        "price": 2450.00,
                        "stock": 8,
                        "image": null
                    }]
                    }],
                    "total": 1, "page": 1, "page_size": 24, "pages": 1
                }""",
                status = HttpStatusCode.OK,
                headers = headersOf(HttpHeaders.ContentType to listOf("application/json")),
            )
        }
        val products = api(engine).listProducts()
        assertEquals(1, products.size)
        val p = products.first()
        assertEquals("Silk Evening Dress", p.title)
        assertEquals("silk-evening-dress", p.slug)
        assertEquals(2450.00f, p.base_price)
        assertEquals("women", p.category)
        assertTrue(p.is_featured)
        assertEquals(1, p.variants.size)
        val v = p.variants.first()
        assertEquals("SED-S-RED", v.sku)
        assertEquals("S", v.size)
        assertEquals("Red", v.color_name)
        assertEquals("#C41E3A", v.color_hex)
        assertEquals(2450.00f, v.price)
        assertEquals(8, v.stock)
    }

    @Test fun list_products_passes_query_params() = runTest {
        var seenPath = ""
        var seenUrl = ""
        val engine = MockEngine { request ->
            seenPath = request.url.encodedPath
            seenUrl = request.url.toString()
            respond(
                content = """{"items":[],"total":0,"page":1,"page_size":24,"pages":0}""",
                status = HttpStatusCode.OK,
                headers = headersOf(HttpHeaders.ContentType to listOf("application/json")),
            )
        }
        api(engine).listProducts(category = "women", featured = true, minPrice = 1000f, maxPrice = 5000f)
        assertEquals("/api/v1/products", seenPath)
        assertTrue(seenUrl.contains("category=women"))
        assertTrue(seenUrl.contains("featured=true"))
        assertTrue(seenUrl.contains("min_price=1000"))
        assertTrue(seenUrl.contains("max_price=5000"))
    }

    @Test fun get_product_by_slug() = runTest {
        val engine = MockEngine { request ->
            respond(
                content = """{"id":2,"title":"Wool Coat","slug":"wool-coat","category":"men","base_price":3800.00,"status":"active","variants":[]}""",
                status = HttpStatusCode.OK,
                headers = headersOf(HttpHeaders.ContentType to listOf("application/json")),
            )
        }
        val product = api(engine).getProduct("wool-coat")
        assertEquals("wool-coat", product.slug)
        assertEquals("Wool Coat", product.title)
    }

    @Test fun product_not_found_throws_api_error() = runTest {
        val engine = MockEngine {
            respond(
                content = """{"detail":"Product not found."}""",
                status = HttpStatusCode.NotFound,
                headers = headersOf(HttpHeaders.ContentType to listOf("application/json")),
            )
        }
        val error = assertFailsWith<ApiError> { api(engine).getProduct("nope") }
        assertEquals(404, error.status)
        assertEquals("Product not found.", error.message)
    }

    @Test fun product_facets_maps_dto() = runTest {
        val engine = MockEngine {
            respond(
                content = """{
                    "categories": [{"name": "women", "count": 3}],
                    "sizes": ["S", "M", "L"],
                    "colors": [{"name": "Red", "hex": "#C41E3A"}],
                    "seasons": ["AW26"]
                }""",
                status = HttpStatusCode.OK,
                headers = headersOf(HttpHeaders.ContentType to listOf("application/json")),
            )
        }
        val facets = api(engine).productFacets()
        assertEquals(1, facets.categories.size)
        assertEquals("women", facets.categories.first().name)
        assertEquals(3, facets.categories.first().count)
        assertEquals(listOf("S", "M", "L"), facets.sizes)
        assertEquals("#C41E3A", facets.colors.first().hex)
        assertEquals(listOf("AW26"), facets.seasons)
    }
}
