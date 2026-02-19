import json
from channels.generic.websocket import AsyncWebsocketConsumer
from django.contrib.auth.models import User
from channels.db import database_sync_to_async
from .models import Message


class ChatConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        self.other_username = self.scope["url_route"]["kwargs"]["username"]
        self.user = self.scope["user"]

        if not self.user.is_authenticated:
            await self.close()
            return

        self.room_name = self.get_room_name(self.user.username, self.other_username)

        await self.channel_layer.group_add(self.room_name, self.channel_name)
        await self.accept()

        await self.channel_layer.group_send(
            self.room_name,
            {
                "type": "online_status",
                "online": True,
                "user": self.user.username,
            }
        )

    async def disconnect(self, close_code):
        await self.channel_layer.group_discard(self.room_name, self.channel_name)

        await self.channel_layer.group_send(
            self.room_name,
            {
                "type": "online_status",
                "online": False,
                "user": self.user.username,
            }
        )

    async def receive(self, text_data):
        data = json.loads(text_data)
        msg_type = data.get("type")

        # Typing
        if msg_type == "typing":
            await self.channel_layer.group_send(
                self.room_name,
                {"type": "typing", "sender": self.user.username}
            )
            return

        # Online ping
        if msg_type == "online_ping":
            await self.channel_layer.group_send(
                self.room_name,
                {"type": "online_status", "online": True, "user": self.user.username}
            )
            return

        # Send chat message
        if msg_type == "chat_message":
            message = data.get("message", "").strip()
            if not message:
                return

            receiver = await self.get_user(self.other_username)

            msg_obj = await self.save_message(self.user, receiver, message)

            await self.channel_layer.group_send(
                self.room_name,
                {
                    "type": "chat_message",
                    "id": msg_obj.id,
                    "message": msg_obj.text,
                    "sender": self.user.username,
                    "timestamp": msg_obj.timestamp.strftime("%I:%M %p"),
                }
            )
            return

        # Delete message
        if msg_type == "delete_message":
            msg_id = data.get("message_id")
            if not msg_id:
                return

            deleted = await self.delete_message(msg_id, self.user)

            if deleted:
                await self.channel_layer.group_send(
                    self.room_name,
                    {
                        "type": "message_deleted",
                        "message_id": msg_id,
                    }
                )
            return

    async def chat_message(self, event):
        await self.send(text_data=json.dumps({
            "type": "chat_message",
            "id": event["id"],
            "message": event["message"],
            "sender": event["sender"],
            "timestamp": event["timestamp"],
        }))

    async def message_deleted(self, event):
        await self.send(text_data=json.dumps({
            "type": "message_deleted",
            "message_id": event["message_id"],
        }))

    async def typing(self, event):
        if event["sender"] != self.user.username:
            await self.send(text_data=json.dumps({"type": "typing"}))

    async def online_status(self, event):
        await self.send(text_data=json.dumps({
            "type": "online_status",
            "online": event["online"]
        }))

    def get_room_name(self, u1, u2):
        users = sorted([u1, u2])
        return f"chat_{users[0]}_{users[1]}"

    @database_sync_to_async
    def get_user(self, username):
        return User.objects.get(username=username)

    @database_sync_to_async
    def save_message(self, sender, receiver, text):
        return Message.objects.create(sender=sender, receiver=receiver, text=text)

    @database_sync_to_async
    def delete_message(self, msg_id, user):
        try:
            msg = Message.objects.get(id=msg_id)
        except Message.DoesNotExist:
            return False

        # Only sender can delete
        if msg.sender != user:
            return False

        msg.is_deleted = True
        msg.text = "🗑 Message deleted"
        msg.save()
        return True
