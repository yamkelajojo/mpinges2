package com.mpinge.boutique.data.api.dto

import kotlinx.serialization.json.Json
import kotlin.test.Test
import kotlin.test.assertEquals

/**
 * Locks the catalog envelope contract.
 *
 * The backend paginates `GET /api/v1/products` and returns
 * `{items, total, page, page_size, pages}`; decoding it as a bare array makes
 * every shop and home screen fail. This test fails if the envelope ever moves
 * again — the class of break that a compile cannot catch.
 */
class ProductListParsingTest {
    private val json = Json { ignoreUnknownKeys = true }

    @Test
    fun `catalog envelope decodes to items`() {
        val payload = """
            {"items":[{"id":1,"title":"T","slug":"t","category":"women","base_price":100.0,"status":"active"}],
             "total":1,"page":1,"page_size":24,"pages":1}
        """.trimIndent()
        val list = json.decodeFromString(ProductList.serializer(), payload)
        assertEquals(1, list.items.size)
        assertEquals(1, list.total)
        assertEquals(1, list.pages)
        assertEquals("T", list.items.first().title)
    }

    @Test
    fun `empty envelope decodes to an empty list`() {
        val payload = """{"items":[],"total":0,"page":1,"page_size":24,"pages":0}"""
        val list = json.decodeFromString(ProductList.serializer(), payload)
        assertEquals(0, list.items.size)
        assertEquals(0, list.total)
        assertEquals(0, list.pages)
    }

    @Test
    fun `a bare array is not the envelope and does not decode as one`() {
        // Documents why the old shape broke: a JSON array cannot populate a
        // ProductList, which is what the shop screen used to receive.
        val payload = """[{"id":1,"title":"T","slug":"t","category":"women","base_price":100.0,"status":"active"}]"""
        val failure = runCatching { json.decodeFromString(ProductList.serializer(), payload) }
        assert(failure.isFailure) { "a bare array must not decode as a ProductList" }
    }
}
