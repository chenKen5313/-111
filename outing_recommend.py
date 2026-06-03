import asyncio
import json
from mcp import ClientSession
from mcp.client.sse import sse_client

# 目标城市
TARGET_CITY = "上海"

async def get_weather(city_name: str):
    """步骤一：获取城市天气状况"""
    url = "https://mcp.amap.com/sse?key=bbfab26546274808711b6aae1a408f1a"
    
    async with sse_client(url) as (read_stream, write_stream):
        async with ClientSession(read_stream, write_stream) as session:
            await session.initialize()
            
            # 调用高德的天气查询工具，传入城市参数
            result = await session.call_tool(
                name="maps_weather", 
                arguments={"city": city_name}
            )
            
            # 解析天气数据
            for content in result.content:
                weather_data = json.loads(content.text)
                if weather_data.get("forecasts"):
                    forecast = weather_data["forecasts"][0]
                    return forecast.get("dayweather", "")
    return None

async def search_pois(city_name: str, keywords: str):
    """步骤三：使用关键字搜索POI"""
    url = "https://mcp.amap.com/sse?key=bbfab26546274808711b6aae1a408f1a"
    
    async with sse_client(url) as (read_stream, write_stream):
        async with ClientSession(read_stream, write_stream) as session:
            await session.initialize()
            
            # 调用文本搜索工具
            result = await session.call_tool(
                name="maps_text_search",
                arguments={
                    "keywords": keywords,
                    "city": city_name
                }
            )
            
            # 解析返回的POI数据
            for content in result.content:
                poi_data = json.loads(content.text)
                return poi_data.get("pois", [])
    return []

# 类型码中文映射表
TYPECODE_MAP = {
    "140100": "博物馆",
    "140200": "展览馆",
    "140000": "人文景点",
    "110000": "景点",
    "110200": "公园",
    "110210": "纪念馆",
    "150000": "购物场所",
    "100000": "美食",
    "060000": "娱乐场所",
    "080000": "运动健身",
}

def get_type_name(typecode: str) -> str:
    """根据类型码获取中文名称"""
    return TYPECODE_MAP.get(typecode, "休闲场所")

def decide_keywords(weather: str):
    """步骤二：根据天气状况决定搜索关键字"""
    # 晴朗天气 - 推荐室外场所
    outdoor_keywords = "风景区|公园|植物园|动物园"
    # 阴雨天 - 推荐室内场所
    indoor_keywords = "博物馆|美术馆|电影院|商场"
    
    if weather in ["晴", "多云"]:
        return outdoor_keywords, "室外"
    else:
        return indoor_keywords, "室内"

async def main():
    """主函数：动态场景推荐"""
    print("=" * 50)
    print("          外出休闲推荐系统")
    print("=" * 50)
    
    # 步骤一：环境感知 - 获取天气
    print(f"\n【步骤一】正在查询 {TARGET_CITY} 的天气状况...")
    weather = await get_weather(TARGET_CITY)
    
    if not weather:
        print("天气查询失败，请检查网络或API配置")
        return
    
    print(f"当前天气：{weather}")
    
    # 步骤二：决策路由 - 确定搜索关键字
    print(f"\n【步骤二】根据天气进行决策路由...")
    keywords, category = decide_keywords(weather)
    print(f"推荐类型：{category}活动场所")
    print(f"搜索关键字：{keywords}")
    
    # 步骤三：精准推荐 - 搜索POI
    print(f"\n【步骤三】正在搜索 {TARGET_CITY} 的优质POI...")
    pois = await search_pois(TARGET_CITY, keywords)
    
    if not pois:
        print("未找到相关推荐地点")
        return
    
    # 步骤四：终端呈现 - 输出推荐结果
    print(f"\n【步骤四】{TARGET_CITY} 外出休闲推荐方案 TOP3：")
    print("-" * 50)
    
    for i, poi in enumerate(pois[:3], 1):
        name = poi.get("name", "未知地点")
        address = poi.get("address", "未知地址")
        typecode = poi.get("typecode", "")
        type_name = get_type_name(typecode)
        print(f"  {i}. {name}")
        print(f"     地址：{address}")
        print(f"     类型：{type_name}")
        print()
    
    print("-" * 50)
    print(f"温馨提示：当前天气为【{weather}】，适合{category}活动！")
    print("=" * 50)

if __name__ == "__main__":
    asyncio.run(main())
