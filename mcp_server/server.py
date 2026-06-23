# mcp_server/server.py
"""
把核心 Function 和 Action 暴露为 MCP Tools，
供任何支持 MCP 协议的 Agent（Claude、Cursor、Kimi 插件等）调用。
"""
from typing import Optional, List

from fastmcp import FastMCP

from actions.capture import capture_signal, capture_thought, crystallize_insight
from actions.produce import create_content, create_product
from actions.review import weekly_review
from functions.collisions import find_collisions
from functions.content import recommend_content_ideas
from functions.insights import goal_health_check
from functions.recommendations import recommend_output_action

mcp = FastMCP("personos")


@mcp.tool()
def tool_capture_signal(
    content: str,
    url: Optional[str] = None,
    source: Optional[str] = None,
    tags: Optional[List[str]] = None,
) -> dict:
    """捕捉一条外部信息（文章、推文、播客内容等）并自动评分分流。"""
    return capture_signal(content, url, source, tags or [])


@mcp.tool()
def tool_capture_thought(
    content: str,
    trigger: Optional[str] = None,
    type: str = "observation",
    energy: int = 5,
) -> dict:
    """捕捉一个个人想法。type: observation/question/hypothesis/disagreement/connection/vision"""
    return capture_thought(content, trigger, type, energy)


@mcp.tool()
def tool_crystallize_insight(
    statement: str,
    signal_ids: Optional[List[str]] = None,
    thought_ids: Optional[List[str]] = None,
    confidence: float = 0.6,
    concept_names: Optional[List[str]] = None,
) -> dict:
    """把若干 Signal 和 Thought 结晶成一个 Insight。"""
    return crystallize_insight(
        statement, signal_ids or [], thought_ids or [], confidence, concept_names or []
    )


@mcp.tool()
def tool_find_collisions(min_energy: int = 5) -> List[dict]:
    """找到个人想法和外部信息之间的碰撞点，返回最有原创价值的交叉点。"""
    return find_collisions(min_energy)


@mcp.tool()
def tool_recommend_content(audience_id: Optional[str] = None) -> List[dict]:
    """基于成熟 Insight 和受众痛点，推荐内容选题。"""
    return recommend_content_ideas(audience_id)


@mcp.tool()
def tool_recommend_output_action(insight_id: str) -> dict:
    """基于一个 Insight 推荐最合适的输出行动（内容/产品/概念/继续研究）。"""
    return recommend_output_action(insight_id)


@mcp.tool()
def tool_create_content(
    title: str,
    format: str,
    platform: str,
    insight_ids: List[str],
    audience_ids: Optional[List[str]] = None,
    body: Optional[str] = None,
) -> dict:
    """基于 Insight 创建内容草稿。"""
    return create_content(
        title, format, platform, insight_ids, audience_ids or [], body
    )


@mcp.tool()
def tool_create_product(
    name: str,
    type: str,
    description: str,
    insight_ids: Optional[List[str]] = None,
    audience_ids: Optional[List[str]] = None,
    revenue_model: Optional[str] = None,
) -> dict:
    """基于 Insight 创建产品构想。"""
    return create_product(
        name, type, description, insight_ids or [], audience_ids or [], revenue_model
    )


@mcp.tool()
def tool_weekly_review() -> dict:
    """运行完整的每周复盘，返回结构化报告。"""
    return weekly_review()


@mcp.tool()
def tool_health_check() -> List[dict]:
    """检查所有重要 Insight 的新鲜度，返回需要复盘的警告。"""
    return goal_health_check()


if __name__ == "__main__":
    mcp.run(transport="stdio")
