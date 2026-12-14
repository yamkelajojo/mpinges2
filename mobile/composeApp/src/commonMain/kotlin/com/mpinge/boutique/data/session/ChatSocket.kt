package com.mpinge.boutique.data.session

import com.mpinge.boutique.data.api.dto.ChatMessage
import io.ktor.client.HttpClient
import io.ktor.client.plugins.websocket.webSocket
import io.ktor.websocket.Frame
import io.ktor.websocket.readText
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.flow
import kotlinx.serialization.json.Json
import kotlinx.serialization.json.jsonObject
import kotlinx.serialization.json.jsonPrimitive

/**
 * Live concierge updates over the backend WebSocket
 * (`/api/v1/ws/orders/{id}/chat?token=`). The UI keeps its polling fallback,
 * so a dropped socket only degrades to slower updates.
 */
class ChatSocket(
    private val client: HttpClient,
    private val baseUrl: String,
    private val tokenProvider: suspend () -> String?,
) {
    private val json = Json { ignoreUnknownKeys = true }

    fun messages(orderId: Int): Flow<ChatMessage> = flow {
        val token = tokenProvider() ?: return@flow
        val wsUrl = baseUrl.replaceFirst("http", "ws") + "/ws/orders/$orderId/chat?token=$token"
        client.webSocket(wsUrl) {
            for (frame in incoming) {
                if (frame !is Frame.Text) continue
                val payload = runCatching { json.parseToJsonElement(frame.readText()).jsonObject }.getOrNull() ?: continue
                if (payload["event"]?.jsonPrimitive?.content != "chat.message") continue
                val message = payload["message"] ?: continue
                runCatching { json.decodeFromJsonElement(ChatMessage.serializer(), message) }
                    .onSuccess { emit(it) }
            }
        }
    }
}
