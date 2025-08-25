import hashlib
import asyncio
import os
from dotenv import load_dotenv
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from pinecone import PineconeAsyncio, ServerlessSpec
from langchain_core.messages import AIMessage, HumanMessage

load_dotenv()
api_key = os.getenv("PINECONE_API_KEY")
GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")


class VectorDBMemory:
    def __init__(self, index_name: str):
        self.embed_model = GoogleGenerativeAIEmbeddings(
            model="models/embedding-001",
            google_api_key=GOOGLE_API_KEY,
        )

        self.index_name = index_name
        self.pc = PineconeAsyncio(api_key=api_key)
        self.index = None
        self._initialised = False

    async def _aembed_query(self, text: str):
        if hasattr(self.embed_model, "aembed_query"):
            return await self.embed_model.aembed_query(text)
        
        return await asyncio.to_thread(self.embed_model.embed_query, text)

    async def ainit(self):
        if self._initialised:
            return self

        await self.pc.__aenter__()

        sample_embed = await self._aembed_query("engineerLambda")
        dim = len(sample_embed)

        if not await self.pc.has_index(self.index_name):
            await self.pc.create_index(
                name=self.index_name,
                dimension=dim,
                spec=ServerlessSpec(cloud="aws", region="us-east-1"),
            )

        desc = await self.pc.describe_index(self.index_name)
        index_host = desc.host
        self.index = self.pc.IndexAsyncio(host=index_host)

        self._initialised = True
        return self


    def generate_id(self, content: str) -> str:
        return hashlib.sha256(content.encode("utf-8")).hexdigest()

    async def add_to_store(self, content: str, kind: str):
        if not self._initialised:
            await self.ainit()

        id_ = self.generate_id(content)
        embedding = await self._aembed_query(content)

        vector = [
            {
                "id": id_,
                "values": embedding,
                "metadata": {"content": content, "kind": kind},
            }
        ]
        await self.index.upsert(vectors=vector)
        print(f"Added message with ID {id_} to the store.")

    def _format_messages(self, results):
        messages = []
        for match in results.get("matches", []):
            kind = match["metadata"].get("kind")
            content = match["metadata"].get("content", "")
            messages.append(HumanMessage(content=content) if kind == "user" else AIMessage(content=content))
        return messages

    async def query_store(self, query: str, k: int = 5):
        if not self._initialised:
            await self.ainit()

        query_embedding = await self._aembed_query(query)
        results = await self.index.query(vector=query_embedding, top_k=k, include_metadata=True)
        return self._format_messages(results)
