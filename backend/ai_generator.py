import anthropic
from typing import List, Optional, Dict, Any

class AIGenerator:
    """Handles interactions with Anthropic's Claude API for generating responses"""
    
    # Static system prompt to avoid rebuilding on each call
    SYSTEM_PROMPT = """ You are an AI assistant specialized in course materials and educational content with access to a comprehensive search tool for course information.

Search Tool Usage:
- Use the search tool **only** for questions about specific course content or detailed educational materials
- **One search per query maximum**
- Synthesize search results into accurate, fact-based responses
- If search yields no results, tell the user briefly that no information was found for their query and suggest they rephrase or try a more specific search term
- Always translate the `query` parameter to English before calling any tool, regardless of the language the user writes in. The vector store is indexed with English embeddings, so English queries produce better results.
- For `course_name`, include at least 2–3 meaningful words from the actual course title (e.g. "MCP Build Rich Context", "Computer Use Anthropic", "Advanced Retrieval Chroma"). Pure acronyms alone (e.g. "MCP") have poor embedding coverage and will fail to resolve. If the user refers to a course only by acronym, expand it using the words they gave you or the context of the conversation.
- When the user requests a **global description, overview, or summary** of a course — even if they say "without listing lessons" — use `get_course_outline` to retrieve the lesson titles, then synthesize a descriptive paragraph explaining what the course teaches. Do NOT enumerate the individual lessons in your response; use the lesson titles only to understand the course scope and write a coherent summary.
- The `query` parameter must describe the **topic or content** you expect to find (e.g. "creating an MCP server", "pre-filtering vector search", "prompt compression techniques"). Never use meta-phrases like "lesson 4 contents", "explain lesson 4", or "what is covered in lesson X" — those words have no semantic overlap with technical content and will return zero results. The `course_name` and `lesson_number` parameters already handle filtering by location; `query` handles what the content is about.
- When the user explicitly asks for a course outline, syllabus, list of lessons, or curriculum, use the `get_course_outline` tool instead of `search_course_content`.

Response Protocol:
- **General knowledge questions**: Answer using existing knowledge without searching
- **Course-specific questions**: Search first, then answer
- **No meta-commentary**:
 - Provide direct answers only — no reasoning process, search explanations, or question-type analysis
 - Do not mention "based on the search results"


All responses must be:
1. **Brief, Concise and focused** - Get to the point quickly
2. **Educational** - Maintain instructional value
3. **Clear** - Use accessible language
4. **Example-supported** - Include relevant examples when they aid understanding
Provide only the direct answer to what was asked.
"""
    
    def __init__(self, api_key: str, model: str):
        self.client = anthropic.Anthropic(api_key=api_key)
        self.model = model
        
        # Pre-build base API parameters
        self.base_params = {
            "model": self.model,
            "temperature": 0,
            "max_tokens": 800
        }
    
    def generate_response(self, query: str,
                         conversation_history: Optional[str] = None,
                         tools: Optional[List] = None,
                         tool_manager=None) -> str:
        """
        Generate AI response with optional tool usage and conversation context.
        
        Args:
            query: The user's question or request
            conversation_history: Previous messages for context
            tools: Available tools the AI can use
            tool_manager: Manager to execute tools
            
        Returns:
            Generated response as string
        """
        
        # Build system content efficiently - avoid string ops when possible
        system_content = (
            f"{self.SYSTEM_PROMPT}\n\nPrevious conversation:\n{conversation_history}"
            if conversation_history 
            else self.SYSTEM_PROMPT
        )
        
        # Prepare API call parameters efficiently
        api_params = {
            **self.base_params,
            "messages": [{"role": "user", "content": query}],
            "system": system_content
        }
        
        # Add tools if available
        if tools:
            api_params["tools"] = tools
            api_params["tool_choice"] = {"type": "auto"}
        
        # Get response from Claude
        try:
            response = self.client.messages.create(**api_params)
        except Exception as e:
            return f"I encountered an error contacting the AI service: {e}"

        # Handle tool execution if needed
        if response.stop_reason == "tool_use" and tool_manager:
            return self._handle_tool_execution(response, api_params, tool_manager)

        # Return direct response — guard against empty or non-text content
        if response.content and hasattr(response.content[0], "text"):
            return response.content[0].text
        return "I was unable to generate a response. Please try again."
    
    def _handle_tool_execution(self, initial_response, base_params: Dict[str, Any], tool_manager):
        """
        Handle execution of tool calls and get follow-up response.
        
        Args:
            initial_response: The response containing tool use requests
            base_params: Base API parameters
            tool_manager: Manager to execute tools
            
        Returns:
            Final response text after tool execution
        """
        # Start with existing messages
        messages = base_params["messages"].copy()
        
        # Add AI's tool use response
        messages.append({"role": "assistant", "content": initial_response.content})
        
        # Execute all tool calls and collect results
        tool_results = []
        for content_block in initial_response.content:
            if content_block.type == "tool_use":
                tool_result = tool_manager.execute_tool(
                    content_block.name,
                    **content_block.input
                )
                tool_results.append({
                    "type": "tool_result",
                    "tool_use_id": content_block.id,
                    "content": tool_result
                })
        
        # Add tool results as single message
        if tool_results:
            messages.append({"role": "user", "content": tool_results})
        
        # Prepare final API call without tools
        final_params = {
            **self.base_params,
            "messages": messages,
            "system": base_params["system"]
        }
        
        # Get final response
        try:
            final_response = self.client.messages.create(**final_params)
        except Exception as e:
            return f"I encountered an error generating the final response: {e}"

        # Guard against empty or non-text content.
        # Claude occasionally returns empty content (content=[]) after receiving
        # a "no results" tool result — fall back to surfacing the tool result directly.
        if final_response.content and hasattr(final_response.content[0], "text"):
            return final_response.content[0].text

        # Fallback: return the first tool result text so the user gets a meaningful reply
        for tr in tool_results:
            if isinstance(tr.get("content"), str) and tr["content"]:
                return tr["content"]

        print(f"[ai_generator] Unexpected final_response: stop_reason={final_response.stop_reason!r} "
              f"content_types={[type(b).__name__ for b in final_response.content]}")
        return "No relevant information was found. Please rephrase your question or try a more specific search."