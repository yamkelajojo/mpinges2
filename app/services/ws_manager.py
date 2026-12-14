from collections import defaultdict
from fastapi import WebSocket


class ConnectionManager:
    """In-memory WebSocket hub keyed by order_id for realtime chat & delivery events."""

    def __init__(self):
        self.rooms: dict[int, list[WebSocket]] = defaultdict(list)

    async def connect(self, order_id: int, ws: WebSocket) -> None:
        await ws.accept()
        self.rooms[order_id].append(ws)

    def disconnect(self, order_id: int, ws: WebSocket) -> None:
        if order_id in self.rooms and ws in self.rooms[order_id]:
            self.rooms[order_id].remove(ws)
        if order_id in self.rooms and not self.rooms[order_id]:
            del self.rooms[order_id]

    async def broadcast(self, order_id: int, payload: dict) -> None:
        dead: list[WebSocket] = []
        for ws in list(self.rooms.get(order_id, [])):
            try:
                await ws.send_json(payload)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self.disconnect(order_id, ws)


ws_manager = ConnectionManager()
