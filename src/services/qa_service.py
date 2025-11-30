"""Question-answering service using agentic tool-based architecture.

This service uses a LangGraph ReAct agent to intelligently search and filter
member data before generating answers, rather than sending all data to the LLM.
"""

from langchain_core.messages import HumanMessage

from src.services.agent import create_qa_agent


class QAServiceError(Exception):
    """Raised when the QA service encounters an error."""

    pass


class QAService:
    """Service for answering natural-language questions about member data.

    This service uses an agentic approach where a ReAct agent decides which
    tools to use for retrieving relevant member data based on the question.
    This is more efficient than the naive approach of sending all data to
    the LLM, as it filters data first and stays within context limits.
    """

    def __init__(self, agent=None):
        """Initialize the QA service.

        Args:
            agent: Optional pre-configured agent for testing.
                Creates default agent if not provided.
        """
        self._agent = agent

    @property
    def agent(self):
        """Lazily initialize the ReAct agent.

        Returns:
            The LangGraph ReAct agent instance.
        """
        if self._agent is None:
            self._agent = create_qa_agent()
        return self._agent

    async def answer_question(self, question: str) -> str:
        """Answer a natural-language question about member data.

        The agent will:
        1. Analyze the question to determine which data is needed
        2. Use tools (search_messages, list_members, get_member_messages)
           to retrieve only relevant data
        3. Generate an answer based on the filtered data

        Args:
            question: The user's question about member data

        Returns:
            A natural-language answer to the question

        Raises:
            QAServiceError: If the agent fails to process the question
        """
        try:
            # Invoke the ReAct agent with the user's question
            result = await self.agent.ainvoke({
                "messages": [HumanMessage(content=question)]
            })

            # Extract the final answer from the agent's response
            # The last message should contain the answer
            if result and "messages" in result and result["messages"]:
                final_message = result["messages"][-1]
                return final_message.content.strip()

            return (
                "Sorry, I wasn't able to find an answer to your question. "
                "Please try rephrasing it."
            )

        except Exception:
            # Log the error in production
            # For now, return a user-friendly message
            return (
                "Sorry, I'm unable to process your question right now. "
                "Please try again later."
            )
