import asyncio
import json
from mcp import ClientSession
from mcp.client.sse import sse_client

# 城市列表
CITIES = ["北京", "上海", "广州", "深圳"]

async def get_weather(city_name: str):
    """获取指定城市的天气信息"""
    url = "https://mcp.amap.com/sse?key=bbfab26546274808711b6aae1a408f1a"
    
    async with sse_client(url) as (read_stream, write_stream):
        async with ClientSession(read_stream, write_stream) as session:
            await session.initialize()
            
            # 调用高德的天气查询工具，传入城市参数
            result = await session.call_tool(
                name="maps_weather", 
                arguments={"city": city_name}
            )
            
            # 解析返回的天气数据
            for content in result.content:
                weather_data = json.loads(content.text)
                if weather_data.get("forecasts"):
                    forecast = weather_data["forecasts"][0]  # 取第一条预报（当天）
                    # 提取城市名称（去掉"市"后缀）
                    city_full = weather_data.get("city", city_name)
                    city_name_clean = city_full.replace("市", "")
                    return {
                        "city": city_name_clean,
                        "weather": forecast.get("dayweather", ""),
                        "temperature": forecast.get("daytemp_float", "")
                    }
    return None

async def main():
    """主函数：查询多个城市天气并输出对比表格"""
    print("正在查询城市天气...\n")
    
    # 查询所有城市的天气
    results = []
    for city in CITIES:
        weather_info = await get_weather(city)
        if weather_info:
            results.append(weather_info)
            print(f"已查询: {city}")
        else:
            print(f"查询失败: {city}")
    
    # 输出对比表格
    print("\n" + "=" * 40)
    print("          多城市天气对比")
    print("=" * 40)
    print(f"{'城市名称':<10} {'天气状况':<12} {'温度(°C)':<10}")
    print("-" * 40)
    
    for item in results:
        print(f"{item['city']:<10} {item['weather']:<12} {item['temperature']:<10}")
    
    print("=" * 40)

if __name__ == "__main__":
    asyncio.run(main())
