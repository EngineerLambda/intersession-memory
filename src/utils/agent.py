from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import (
    HumanMessagePromptTemplate,
    SystemMessagePromptTemplate,
    MessagesPlaceholder,
    ChatPromptTemplate,
    PromptTemplate,
)
from langchain.output_parsers import PydanticOutputParser
from langchain_community.tools.tavily_search import TavilySearchResults
from langchain.agents import create_tool_calling_agent, AgentExecutor
from pydantic import BaseModel, Field
from dotenv import load_dotenv
import os

load_dotenv()

system_prompt_template = """Be a helpful and respectful assistant"""
GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")

if not GOOGLE_API_KEY:
    raise ValueError("GOOGLE_API_KEY environment variable not set.")

chat_prompts = [
    SystemMessagePromptTemplate(
        prompt=PromptTemplate(template=system_prompt_template, input_variables=[])
    ),
    MessagesPlaceholder(variable_name="chat_history"),
    MessagesPlaceholder(variable_name="intersession_chat_history"),
    HumanMessagePromptTemplate(
        prompt=PromptTemplate(template="{input}", input_variables=["input"])
    ),
    MessagesPlaceholder(variable_name="agent_scratchpad"),
]

prompt = ChatPromptTemplate(chat_prompts)

llm = ChatGoogleGenerativeAI(model="gemini-2.5-flash", google_api_key=GOOGLE_API_KEY)

def get_search_tool() -> TavilySearchResults:
    """Returns the Tavily search tool instance."""
    search_desc = "Search tool based on Tavily. Useful when users ask questions requiring general knowledge or recent information beyond the provided document context. Input should be a search query."
    return TavilySearchResults(description=search_desc, name="tavily_search_results_json")

def get_agent_executor(tools: list) -> AgentExecutor:
    """
    Creates and returns an AgentExecutor configured with the provided tools.

    Args:
        tools (list): A list of Langchain tools for the agent.

    Returns:
        AgentExecutor: The configured agent executor instance.
    """
    if not tools:
        tools = [get_search_tool()]
    elif not any(isinstance(t, TavilySearchResults) for t in tools):
        tools.append(get_search_tool())

    agent = create_tool_calling_agent(llm=llm, tools=tools, prompt=prompt)
    agent_executor = AgentExecutor(
        agent=agent,
        tools=tools,
        verbose=True,
        handle_parsing_errors=True
    )
    return agent_executor

class TitleParser(BaseModel):
    title: str = Field(description="Title of the chat session")

title_parser = PydanticOutputParser(pydantic_object=TitleParser)

def generate_title_llm(first_message: str) -> str:
    """Generates the base title (without unique ID)."""
    prompt = PromptTemplate(
        template="Based on the given message, suggest a suitable title for the chat (max 5 words).\nMessage: {message}\n{format_instructions}",
        input_variables=["message"],
        partial_variables={"format_instructions": title_parser.get_format_instructions()}
    )
    chain = prompt | llm | title_parser
    try:
        result = chain.invoke({"message": first_message})
        title = result.title
        title = title.strip()
        return title if title else "Chat Session"
    except Exception:
        return "Chat Session"
