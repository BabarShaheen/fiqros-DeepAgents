# from deepagents import create_deep_agent
# from copilotkit import CopilotKitMiddleware
# from copilotkit import CopilotKitState 
# from typing import Any
# from copilotkit import CopilotKitState
# from langchain.agents.middleware import AgentMiddleware 
# from langgraph.runtime import Runtime
# from langgraph.types import interrupt 
# from langchain.tools import tool
# import asyncio
# from copilotkit.langgraph import copilotkit_emit_state 
# from langchain_core.runnables import RunnableConfig
# from typing import Literal  
# from typing import List
# from langgraph.graph import StateGraph, START, END
# from langchain_openai import ChatOpenAI
# from langchain_core.messages import SystemMessage
# from langchain_core.messages import BaseMessage

# # class AgentState(CopilotKitState): 
# #     pass


# # class YourAgentState(CopilotKitState): 
# #     your_additional_properties: str\

# # add the agent state definition from the previous step
# # class AgentState(CopilotKitState):
# #     agent_name: str
# # class AgentNameMiddleware(AgentMiddleware[AgentState, Any]):
# #     state_schema = AgentState
# #     def before_model(self, state: AgentState, runtime: Runtime[Any]) -> dict[str, Any] | None:
# #         if not state.get("agent_name"):
# #             # Interrupt and wait for the user to respond with a name
# #             name = interrupt("Before we start, what would you like to call me?") 
# #             return {"agent_name": name}
# #         return None
    

    
# # class AgentState(CopilotKitState):
# #     searches: list[dict]



# #     # Inside a custom tool or middleware hook where you have access to state and config:
# # async def emit_research_progress(state: AgentState, config: RunnableConfig):
# #     state["searches"] = [
# #         {"query": "Initial research", "done": False},
# #         {"query": "Retrieving sources", "done": False},
# #         {"query": "Forming an answer", "done": False},
# #     ]
# #     await copilotkit_emit_state(config, state) 
# #     for search in state["searches"]:
# #         await asyncio.sleep(1)
# #         search["done"] = True
# #         await copilotkit_emit_state(config, state) 

# # class YourAgentState(CopilotKitState): 
# #     your_additional_properties: str

# # class AgentState(CopilotKitState):
# #     language: Literal["english", "spanish"] = "english"

# # class AgentState(CopilotKitState):
# #     language: Literal["english", "spanish"] = "english"


# class AgentState(CopilotKitState):
#     question: str
#     answer: str
#     resources: list[str]

# # Divide the state to 3 parts

# # Input schema for inputs you are willing to accept from the frontend
# class InputState(CopilotKitState):
#   question: str

# # Output schema for output you are willing to pass to the frontend
# class OutputState(CopilotKitState):
#   answer: str

# # The full schema, including the inputs, outputs and internal state ("resources" in our case)
# class OverallState(InputState, OutputState):
#   resources: List[str]

# async def answer_node(state: OverallState, config: RunnableConfig):
#   """
#   Standard chat node, meant to answer general questions.
#   """

#   model = ChatOpenAI()

#   # add the input question in the system prompt so it's passed to the LLM
#   system_message = SystemMessage(
#     content=f"You are a helpful assistant. Answer the question: {state.get('question')}"
#   )

#   response = await model.ainvoke([
#     system_message,
#     *state["messages"],
#   ], config)

#   # ...add the rest of the agent implementation

#   # extract the answer, which will be assigned to the state soon
#   answer = response.content

#   return {
#      "messages": response,
#       # include the answer in the returned state
#      "answer": answer
#   }


# # finally, before compiling the graph, we define the 3 state components
# builder = StateGraph(OverallState, input=InputState, output=OutputState)

# # add all the different nodes and edges and compile the graph
# builder.add_node("answer_node", answer_node)
# builder.add_edge(START, "answer_node")
# builder.add_edge("answer_node", END)
# graph = builder.compile()
# agent = graph

#------------------------------------------------------------------------------------
#-------------------Above File is for Input/Output Schemas & Above ------------------
#------------------------------------------------------------------------------------


from copilotkit import CopilotKitMiddleware, StateStreamingMiddleware, StateItem  
from deepagents import create_deep_agent
from langchain.tools import tool
from copilotkit import CopilotKitState
from copilotkit.langgraph import copilotkit_emit_state 
from langchain_core.runnables import RunnableConfig
from langgraph.types import Command
from typing import Literal
import asyncio
from copilotkit.langgraph import copilotkit_customize_config
from langgraph.types import Command
from langgraph.graph import END
from langchain.tools import tool
from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, AIMessage
from langchain_core.runnables import RunnableConfig


class AgentState(CopilotKitState):
    observed_steps: list[str]  # Array of completed steps

# @tool
# def step_progress_tool(steps: list[str]):
#     """Reports the current steps being executed"""

# async def chat_node(state: AgentState, config: RunnableConfig) -> Command[Literal["cpk_action_node", "tool_node", "__end__"]]:
#     # ...
#     # Simulate executing steps one by one
#     steps = [
#         "Analyzing input data...",
#         "Identifying key patterns...",
#         "Generating recommendations...",
#         "Formatting final output..."
#     ]
#     for step in steps:
#         self.state["observed_steps"] = self.state.get("observed_steps", []) + [step]
#         await copilotkit_emit_state(config, state) 
#         await asyncio.sleep(1)


# Define a step progress tool for the llm to report the steps
@tool
def step_progress_tool(steps: list[str]):
    """Reads and reports steps"""
async def frontend_actions_node(state: AgentState, config: RunnableConfig):
    # Configure CopilotKit to treat step progress tool calls as predictive of the final state
    config = copilotkit_customize_config(
        config,
        emit_intermediate_state=[
            {
                "state_key": "observed_steps",
                "tool": "step_progress_tool",
                "tool_argument": "steps"
            },
        ]
    )
    system_message = SystemMessage(
        content=f"You are a task performer. Pretend doing tasks you are given, report the steps using step_progress_tool."
    )
    # Provide the actions to the LLM
    model = ChatOpenAI(model="gpt-4").bind_tools(
        [
            *state["copilotkit"]["actions"],
            step_progress_tool
            # your other tools here
        ],
    )
    # Call the model with CopilotKit's modified config
    response = await model.ainvoke([
        system_message,
        *state["messages"],
    ], config)
    # Set the steps in state so they are persisted and communicated to the frontend
    if isinstance(response, AIMessage) and response.tool_calls and response.tool_calls[0].get("name") == 'step_progress_tool':
        return Command(
            goto=END,
            update={
                "messages": response,
                "observed_steps": response.tool_calls[0].get("args", None).get('steps')
            }
        )
    return Command(goto=END, update={"messages": response})

agent = create_deep_agent(
    model="openai:gpt-4o",
    tools=[],
    middleware=[CopilotKitMiddleware()],
    system_prompt="You are a task performer. Report your steps using step_progress_tool.",
)