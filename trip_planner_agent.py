import asyncio
import json
from typing import TypedDict, Annotated, List, Dict, Optional
from langgraph.graph import StateGraph, END
from langchain_ollama import ChatOllama
from mcp import ClientSession
from mcp.client.sse import sse_client

# ================== 状态定义 ==================
class TripState(TypedDict):
    city: str
    days: int
    weather_info: Optional[str]
    attractions: Optional[List[Dict]]
    foods: Optional[List[Dict]]
    itineraries: Optional[List[Dict]]
    budget: Optional[Dict]
    step: str

# ================== 高德MCP工具封装 ==================
MCP_URL = "https://mcp.amap.com/sse?key=bbfab26546274808711b6aae1a408f1a"

async def call_mcp_tool(tool_name: str, arguments: Dict) -> Dict:
    """调用高德MCP工具的统一方法"""
    async with sse_client(MCP_URL) as (read_stream, write_stream):
        async with ClientSession(read_stream, write_stream) as session:
            await session.initialize()
            result = await session.call_tool(name=tool_name, arguments=arguments)
            return json.loads(result.content[0].text)

async def get_weather(city: str) -> str:
    """获取城市天气信息"""
    result = await call_mcp_tool("maps_weather", {"city": city})
    if result.get("forecasts"):
        forecast = result["forecasts"][0]
        return f"{forecast['dayweather']}, {forecast['daytemp']}°C"
    return "天气信息未知"

async def search_attractions(city: str) -> List[Dict]:
    """搜索城市景点"""
    result = await call_mcp_tool(
        "maps_text_search",
        {"keywords": f"{city}著名景点|公园|博物馆", "city": city}
    )
    return result.get("pois", [])[:10]

async def search_food(city: str) -> List[Dict]:
    """搜索当地美食"""
    result = await call_mcp_tool(
        "maps_text_search",
        {"keywords": f"{city}特色美食|餐厅", "city": city}
    )
    return result.get("pois", [])[:8]

async def get_route(origin: str, destination: str, city: str) -> Dict:
    """获取两点之间的路线"""
    # 先获取起点坐标
    origin_geo = await call_mcp_tool("maps_geo", {"address": f"{city}{origin}", "city": city})
    origin_loc = origin_geo["results"][0]["location"]
    
    # 获取终点坐标
    dest_geo = await call_mcp_tool("maps_geo", {"address": f"{city}{destination}", "city": city})
    dest_loc = dest_geo["results"][0]["location"]
    
    # 获取路线
    route_result = await call_mcp_tool(
        "maps_direction_transit_integrated",
        {"origin": origin_loc, "destination": dest_loc, "city": city, "cityd": city}
    )
    return {"origin": origin_loc, "destination": dest_loc, "route": route_result}

# ================== Agent节点 ==================
async def weather_node(state: TripState) -> TripState:
    """节点1：获取天气"""
    print(f"📍 [步骤1] 查询 {state['city']} 天气信息...")
    weather = await get_weather(state["city"])
    state["weather_info"] = weather
    state["step"] = "weather_done"
    print(f"   当前天气：{weather}")
    return state

async def search_node(state: TripState) -> TripState:
    """节点2：搜索景点和美食"""
    print(f"\n📍 [步骤2] 搜索 {state['city']} 的景点和美食...")
    attractions = await search_attractions(state["city"])
    foods = await search_food(state["city"])
    state["attractions"] = attractions
    state["foods"] = foods
    state["step"] = "search_done"
    print(f"   找到 {len(attractions)} 个景点，{len(foods)} 家餐厅")
    return state

async def plan_node(state: TripState) -> TripState:
    """节点3：AI规划行程"""
    print(f"\n📍 [步骤3] 使用 Ollama 大模型规划 {state['days']} 天行程...")
    
    # 准备上下文（简化提示词以适配小模型）
    context = f"""你是一个专业的旅游规划师。

城市：{state['city']}
游玩天数：{state['days']}天
天气：{state['weather_info']}

景点推荐：
{[f"{i+1}. {a['name']}" for i, a in enumerate(state['attractions'][:6])]}

餐厅推荐：
{[f"{i+1}. {f['name']}" for i, f in enumerate(state['foods'][:4])]}

请规划一个{state['days']}天的旅游行程。直接用中文回答，不要包含JSON格式代码，按以下格式输出：

---
第1天：
上午：活动名称
午餐：餐厅名称
下午：活动名称
晚上：活动名称
交通：交通建议

---
预算建议：
住宿：XX元/天
餐饮：XX元/天
交通：XX元/天
门票：XX元/天
总计：XX元/天
---
"""
    
    # 调用Ollama
    llm = ChatOllama(model="qwen3:0.6b", temperature=0.7)
    response = await llm.ainvoke(context)
    
    # 保存大模型输出
    state["itineraries"] = [{"raw_text": response.content}]
    state["budget"] = {}
    
    state["step"] = "plan_done"
    return state

async def output_node(state: TripState) -> TripState:
    """节点4：输出最终结果"""
    print(f"\n{'='*60}")
    print(f"           {state['city']} {state['days']}日游完整规划")
    print(f"{'='*60}")
    print(f"当前天气：{state['weather_info']}\n")
    
    # 输出大模型生成的行程
    if state.get("itineraries") and len(state["itineraries"]) > 0:
        print(state["itineraries"][0].get("raw_text", ""))
    else:
        print("提示：AI未返回行程，以下是推荐景点列表：")
        for i, a in enumerate(state.get("attractions", [])[:5], 1):
            print(f"  {i}. {a['name']} - {a.get('address', '')}")
    
    print(f"\n{'='*60}")
    print("祝您旅途愉快！")
    state["step"] = "done"
    return state

# ================== 工作流构建 ==================
def create_trip_planner() -> StateGraph:
    """创建旅游规划工作流"""
    workflow = StateGraph(TripState)
    
    # 添加节点
    workflow.add_node("weather", weather_node)
    workflow.add_node("search", search_node)
    workflow.add_node("plan", plan_node)
    workflow.add_node("output", output_node)
    
    # 设置边（顺序执行）
    workflow.set_entry_point("weather")
    workflow.add_edge("weather", "search")
    workflow.add_edge("search", "plan")
    workflow.add_edge("plan", "output")
    workflow.add_edge("output", END)
    
    return workflow.compile()

# ================== 主入口 ==================
async def main():
    print("🎯 旅游规划Agent启动")
    print("-------------------------------")
    
    # 获取用户输入
    city = input("请输入目标城市：").strip() or "上海"
    days_input = input("请输入游玩天数：").strip()
    days = int(days_input) if days_input.isdigit() else 2
    
    # 初始化状态
    initial_state: TripState = {
        "city": city,
        "days": days,
        "weather_info": None,
        "attractions": None,
        "foods": None,
        "itineraries": None,
        "budget": None,
        "step": "start"
    }
    
    # 创建并运行工作流
    app = create_trip_planner()
    await app.ainvoke(initial_state)

if __name__ == "__main__":
    asyncio.run(main())
