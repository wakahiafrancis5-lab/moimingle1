import asyncio
from channels.db import database_sync_to_async as db
from channels.generic.websocket import AsyncJsonWebsocketConsumer
from . import chat, presence


class LiveConsumer(AsyncJsonWebsocketConsumer):
    """One WebSocket per open page: chat, typing, read receipts, presence (notifications join in Stage 6)."""

    async def connect(self):
        u = self.scope.get("user")
        if not u or not u.is_authenticated:
            await self.close()
            return
        self.user, self.uid, self.tasks = u, u.id, set()
        self.group = f"user_{self.uid}"
        await self.channel_layer.group_add(self.group, self.channel_name)
        await self.accept()
        self.partners = await db(chat.partner_ids)(u)
        if presence.add(self.uid):
            await db(chat.touch)(u)
            await self._broadcast_presence(True)
        await self.send_json({"type": "online_list", "ids": [p for p in self.partners if presence.is_online(p)]})
        await self.send_json({"type": "unread", "count": await db(chat.unread_total)(u)})
        await self.send_json({"type": "notif_unread", "count": await db(chat.notif_unread)(u)})

    async def disconnect(self, code):
        if not hasattr(self, "uid"):
            return
        await self.channel_layer.group_discard(self.group, self.channel_name)
        if presence.remove(self.uid):
            await db(chat.touch)(self.user)
            await self._broadcast_presence(False)

    # ---- helpers
    async def _push(self, uid, payload):
        await self.channel_layer.group_send(f"user_{uid}", {"type": "live.event", "payload": payload})

    async def _broadcast_presence(self, online):
        for pid in self.partners:
            await self._push(pid, {"type": "presence", "user": self.uid, "online": online})

    async def _is_partner(self, pid):
        if pid not in self.partners:
            self.partners = await db(chat.partner_ids)(self.user)
        return pid in self.partners

    async def live_event(self, event):
        await self.send_json(event["payload"])

    # ---- incoming from the browser
    async def receive_json(self, content, **kw):
        t = content.get("type")
        if t == "ping":
            await db(chat.touch)(self.user)
        elif t == "notif_read":
            await db(chat.notif_mark_read)(self.user)
            await self._push(self.uid, {"type": "notif_unread", "count": 0})
        elif t == "send":
            await self._send(content)
        elif t == "typing":
            try:
                to = int(content.get("to"))
            except (TypeError, ValueError):
                return
            if await self._is_partner(to):
                await self._push(to, {"type": "typing", "from": self.uid, "on": bool(content.get("on"))})
        elif t == "read":
            try:
                to = int(content.get("to"))
            except (TypeError, ValueError):
                return
            n = await db(chat.mark_read)(self.user, to)
            if n:
                await self._push(to, {"type": "read", "by": self.uid})
                await self._push(self.uid, {"type": "unread", "count": await db(chat.unread_total)(self.user)})

    async def _send(self, content):
        res = await db(chat.create_message)(self.user, content.get("to"), content.get("body"))
        if not res:
            await self.send_json({"type": "error", "cid": content.get("cid")})
            return
        msg, to = res["msg"], res["msg"]["to"]
        await self._push(to, {"type": "message", **msg, "name": res["from_name"], "unread": res["to_unread"]})
        await self._push(self.uid, {"type": "message", **msg, "cid": content.get("cid")})
        if res["to_demo"]:  # demo students answer so you can test chat alone
            t = asyncio.create_task(self._demo_reply(to))
            self.tasks.add(t)
            t.add_done_callback(self.tasks.discard)

    async def _demo_reply(self, demo_id):
        try:
            await asyncio.sleep(1.2)
            await self._push(self.uid, {"type": "typing", "from": demo_id, "on": True})
            await asyncio.sleep(2.2)
            res = await db(chat.create_demo_reply)(demo_id, self.uid)
            await self._push(self.uid, {"type": "typing", "from": demo_id, "on": False})
            if res:
                await self._push(self.uid, {"type": "message", **res["msg"], "name": res["from_name"], "unread": res["to_unread"]})
        except Exception:
            pass
