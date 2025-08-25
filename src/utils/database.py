from motor.motor_asyncio import AsyncIOMotorClient
from langchain_core.messages import AIMessage, HumanMessage
import datetime
import os
from dotenv import load_dotenv
import uuid
from src.utils.vector_db import VectorDBMemory
load_dotenv()

class ChatDB:
    def __init__(self, db_url: str = "", db_name: str = "dual_memory", coll_name: str = "chat_history"):
        _db_url_from_env = os.getenv("DATABASE_URI")
        if db_url:
            final_db_url = db_url
        elif _db_url_from_env:
            final_db_url = _db_url_from_env
        else:
            raise ValueError("DATABASE_URI environment variable not set or db_url not provided.")
        client = AsyncIOMotorClient(final_db_url)
        database = client[db_name]
        self.collection = database[coll_name]

    # create new chat session
    async def create_chat_session(self, user_id: str, session_name: str = ""):
        session_id = str(uuid.uuid4())
        timestamp = datetime.datetime.now(datetime.timezone.utc)
        base_name = str(session_name) if session_name else "New Chat"
        
        await self.collection.insert_one({
            "id": session_id,
            "user_id": user_id,
            "session_name": base_name,
            "created_at": timestamp,
            "last_updated": timestamp,
            "messages": []
        })
        return session_id, base_name

    # update session name
    async def update_session_name(self, session_id: str, new_session_name: str):
        new_name = str(new_session_name) if new_session_name else "Chat Session"
        result = await self.collection.update_one(
            {"id": session_id},
            {
                "$set": {
                    "session_name": new_name,
                    "last_updated": datetime.datetime.now(datetime.timezone.utc)
                }
            }
        )
        return new_name if result.modified_count > 0 else None

    # add message to session
    async def add_message_to_session(self, session_id: str, content: str, kind: str, vectordb: VectorDBMemory):
        await self.collection.update_one(
            {"id": session_id},
            {
                "$push": {
                    "messages": {
                        "content": content,
                        "kind": kind,
                        "timestamp": datetime.datetime.now(datetime.timezone.utc)
                    }
                },
                "$set": {
                    "last_updated": datetime.datetime.now(datetime.timezone.utc)
                }
            }
        )

        # vector_db inclusion
        await vectordb.add_to_store(content=content, kind=kind)

    # get all chat sessions for user
    async def get_chat_sessions(self, user_id: str):
        cursor = self.collection.find(
            {"user_id": user_id},
            {"id": 1, "session_name": 1}
        ).sort("created_at", -1)

        sessions = []
        async for session in cursor:
            unique_name = session.get("session_name", f"Chat_{session['id']}")
            sessions.append((session["id"], unique_name))
        return sessions

    # prepare chat history
    async def prepare_chat_history(self, user_id: str, session_id: str, chat_history_limit: int = 20):
        session = await self.collection.find_one({"id": session_id, "user_id": user_id})
        chat_history = []

        if session:
            messages = session.get("messages", [])
            start_index = max(0, len(messages) - chat_history_limit)
            relevant_messages = messages[start_index:]

            for msg in relevant_messages:
                kind = msg.get("kind")
                content = msg.get("content", "")
                if kind == "user":
                    chat_history.append(HumanMessage(content=content))
                elif kind == "ai":
                    chat_history.append(AIMessage(content=content))

        return chat_history

    # pelete all sessions for a user
    async def delete_all_sessions_for_user(self, user_id: str):
        result = await self.collection.delete_many({"user_id": user_id})
        return result.deleted_count

    # get unique users and their session counts
    async def get_unique_users_and_session_counts(self):
        pipeline = [
            {
                "$group": {
                    "id": "$user_id",
                    "count": {"$sum": 1}
                }
            },
            {
                "$sort": {"count": -1}
            }
        ]
        cursor = self.collection.aggregate(pipeline)
        result = []
        async for user in cursor:
            result.append((user["id"], user["count"]))
        return result
        
    # delete a single chat (session) for a user
    async def delete_one_session(self, user_id: str, session_id: str):
        result = await self.collection.delete_one({"id": session_id, "user_id": user_id})
        return result.deleted_count
