package com.mpinge.boutique.data.api

import io.ktor.client.engine.mock.MockEngine
import io.ktor.client.engine.mock.respond
import io.ktor.http.HttpHeaders
import io.ktor.http.HttpStatusCode
import io.ktor.http.headersOf
import kotlinx.coroutines.test.runTest
import kotlinx.serialization.json.jsonPrimitive
import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertFalse
import kotlin.test.assertTrue

class OrdersApiTest {

    private fun api(engine: MockEngine) = MpingeApi(
        client = createMpingeHttpClient(
            engine = engine,
            tokenProvider = { null },
            cartSessionProvider = { null },
            onCartSession = {},
        ),
        baseUrl = "http://test/api/v1",
    )

    private val orderJson = """{
        "id": 42,
        "order_number": "MP-2026-0042",
        "shipping_snapshot": {"line1": "14 Tyrwhitt Ave", "city": "Rosebank", "postal": "2196", "recipient_name": "Naledi"},
        "subtotal": 2450.0,
        "shipping": 0.0,
        "total": 2450.0,
        "currency": "ZAR",
        "status": "shipped",
        "delivery_adapter": "mock",
        "created_at": "2026-12-14T10:30:00",
        "items": [{
            "id": 1, "product_variant_id": 10, "title_snapshot": "Silk Evening Dress",
            "sku_snapshot": "SED-S-RED", "size_snapshot": "S", "color_snapshot": "Red",
            "image_snapshot": "/images/prod-silk-dress.jpg", "quantity": 1,
            "unit_price": 2450.0, "line_total": 2450.0
        }],
        "delivery": {
            "id": 5, "order_id": 42, "adapter": "mock", "reference": "PAXI-ABC123",
            "status": "shipped",
            "status_updates": [{"status": "processing", "at": "2026-12-14T11:00:00", "note": "Prepared", "location": "Atelier"}]
        },
        "payment": {"id": 3, "order_id": 42, "amount": 2450.0, "refunded_amount": 0.0, "currency": "ZAR", "status": "paid", "method": "stripe", "paid_at": null},
        "disputes": [],
        "chat_count": 2,
        "google_maps_url": "https://maps.google.com/?q=Rosebank",
        "osm_url": null
    }"""

    @Test fun order_parses_nested_shapes() = runTest {
        val engine = MockEngine {
            respond(orderJson, HttpStatusCode.OK, headersOf(HttpHeaders.ContentType, "application/json"))
        }
        val order = api(engine).getOrder(42)
        assertEquals("MP-2026-0042", order.order_number)
        assertEquals("shipped", order.status)
        assertEquals("14 Tyrwhitt Ave", order.shipping_snapshot?.get("line1")?.jsonPrimitive?.content)
        assertEquals("Silk Evening Dress", order.items.first().title_snapshot)
        assertEquals("PAXI-ABC123", order.delivery?.reference)
        assertEquals("processing", order.delivery?.status_updates?.first()?.get("status")?.jsonPrimitive?.content)
        assertEquals("paid", order.payment?.status)
        assertEquals(2, order.chat_count)
    }

    @Test fun chat_message_parses_and_sends() = runTest {
        var sentBody: String? = null
        val engine = MockEngine { request ->
            if (request.method.value == "POST") {
                sentBody = (request.body as? io.ktor.http.content.TextContent)?.text
                respond(
                    """{"id": 9, "order_id": 42, "sender_id": 1, "sender_name": "Naledi", "sender_role": "customer", "body": "Is the hem adjustable?", "encrypted": true, "created_at": "2026-12-14T12:00:00"}""",
                    HttpStatusCode.Created,
                    headersOf(HttpHeaders.ContentType, "application/json"),
                )
            } else {
                respond(
                    """[{"id": 9, "order_id": 42, "sender_id": 1, "sender_name": "Naledi", "sender_role": "customer", "body": "Is the hem adjustable?", "encrypted": true, "created_at": "2026-12-14T12:00:00"}]""",
                    HttpStatusCode.OK,
                    headersOf(HttpHeaders.ContentType, "application/json"),
                )
            }
        }
        val api = api(engine)
        val messages = api.listChat(42)
        assertEquals("Is the hem adjustable?", messages.first().body)
        val sent = api.sendChat(42, "Is the hem adjustable?")
        assertEquals(9, sent.id)
        assertTrue(sentBody?.contains("Is the hem adjustable?") == true)
    }

    @Test fun notifications_parse_and_mark_read() = runTest {
        val engine = MockEngine { request ->
            if (request.method.value == "PATCH") {
                respond(
                    """{"id": 1, "type": "order_status", "title": "Shipped", "body": "On its way", "is_read": true, "created_at": "2026-12-14T10:30:00"}""",
                    HttpStatusCode.OK,
                    headersOf(HttpHeaders.ContentType, "application/json"),
                )
            } else {
                respond(
                    """[{"id": 1, "type": "order_status", "title": "Shipped", "body": "On its way", "is_read": false, "created_at": "2026-12-14T10:30:00"}]""",
                    HttpStatusCode.OK,
                    headersOf(HttpHeaders.ContentType, "application/json"),
                )
            }
        }
        val api = api(engine)
        val items = api.listNotifications()
        assertFalse(items.first().is_read)
        val updated = api.markNotificationRead(1)
        assertTrue(updated.is_read)
    }
}
