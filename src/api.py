from fastapi import FastAPI, status, HTTPException, Response
from src.utils.agent import get_agent_executor
from src.utils.database import ChatDB
from src.utils.vector_db import VectorDBMemory
from src.utils.schema import User, MessageRequest, Session, Message
from datetime import datetime
import uuid

app = FastAPI()

@app.get("/")
async def root():
    return {"message": "Health checkpoint for dual memory agent"}

test_user = User(id="user001", name="engineerLambda", email="abdulabiola21@gmail.com")
test_session = Session(user=test_user, session_id="session001", session_name="test_session", created_at=datetime.now(), last_updated=datetime.now())


agent_executor = get_agent_executor(tools=[])
chatdb = ChatDB()
vector_db = VectorDBMemory(index_name=test_user.id)

@app.post("/create_chat", response_model=Session, status_code=status.HTTP_201_CREATED)
async def create_chat(user: User = test_user):
    try:
        session_id, unique_session_name = await chatdb.create_chat_session(user.id)
        response = Session(
            user=user,
            session_id=session_id,
            session_name=unique_session_name,
            created_at=datetime.now(),
            last_updated=datetime.now()
        )
        return response
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))

@app.put("/update_session", response_model=Session, status_code=status.HTTP_200_OK)
async def update_session(session_id: str, new_name: str):
    try:
        new_session_name = await chatdb.update_session_name(session_id, new_name)
        if new_session_name is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Session with ID {session_id} not found or no changes made.")
        return new_session_name
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))

# invoke agent executor endpoint
@app.post("/agent", response_model=Message, status_code=status.HTTP_201_CREATED)
async def invoke_agent_executor(message: MessageRequest, session_id):
    # session_id = test_session.session_id
    chat_history = await chatdb.prepare_chat_history(test_user.id, session_id)
    intersession_history = await vector_db.query_store(query=message.content)

    agent_response = await agent_executor.ainvoke({
        "input": message.content,
        "chat_history": chat_history,
        "intersession_chat_history": intersession_history
    })

    ai_message = agent_response["output"]

    await chatdb.add_message_to_session(session_id, message.content, "user", vector_db)
    await chatdb.add_message_to_session(session_id, ai_message, "ai", vector_db)
    response = Message(
        id=str(uuid.uuid4()),
        content=ai_message,
        kind="ai",
        created_at=datetime.now(),
        updated_at=datetime.now()
    )
    return response

@app.get("/sessions", status_code=status.HTTP_200_OK)
async def get_all_sessions(user_id: str = test_user.id):
    sessions = await chatdb.get_chat_sessions(user_id)
    return sessions

@app.get("/sessions/{session_id}", status_code=status.HTTP_200_OK)
async def get_session(session_id: str, user_id: str = test_user.id):
    history = await chatdb.prepare_chat_history(user_id=user_id, session_id=session_id)
    return history

@app.delete("/sessions", status_code=status.HTTP_204_NO_CONTENT)
async def delete_all_sessions(user_id: str = test_user.id):
    await chatdb.delete_all_sessions_for_user(user_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)

@app.delete("/sessions/{session_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_session(session_id: str, user_id: str = test_user.id):
    await chatdb.delete_one_session(user_id, session_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
