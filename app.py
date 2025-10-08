from fastapi import FastAPI
from fastapi.responses import JSONResponse
import httpx
import time

app = FastAPI(title="中国股指实时查询 API", version="1.2")

# ====== 缓存设置 ======
cache = {}
CACHE_TTL = 60  # 缓存有效期（秒）

# ====== 支持的指数映射表 ======
INDEX_MAP = {
    "sh000001": {"secid": "1.000001", "name": "上证指数"},
    "sz399001": {"secid": "0.399001", "name": "深证成指"},
    "sz399006": {"secid": "0.399006", "name": "创业板指"},
    "sh000300": {"secid": "1.000300", "name": "沪深300"},
    "sh000016": {"secid": "1.000016", "name": "上证50"},
    "sz399005": {"secid": "0.399005", "name": "中小板指"},
}


@app.get("/index/list")
async def list_indexes():
    """返回支持的指数列表"""
    return JSONResponse([
        {"code": code, "name": info["name"]}
        for code, info in INDEX_MAP.items()
    ])


@app.get("/index/{code}")
async def get_index(code: str):
    """获取指定指数实时行情"""
    code = code.lower()

    # 判断是否支持该指数
    if code not in INDEX_MAP:
        return JSONResponse(
            {"error": f"不支持的指数代码：{code}", "supported": list(INDEX_MAP.keys())},
            status_code=400
        )

    # 检查缓存
    cached = cache.get(code)
    if cached and (time.time() - cached["time"] < CACHE_TTL):
        return JSONResponse({**cached["data"], "cached": True})

    try:
        secid = INDEX_MAP[code]["secid"]
        url = "https://push2.eastmoney.com/api/qt/stock/get"
        params = {"secid": secid, "fields": "f43,f44,f45,f46,f57,f58"}

        async with httpx.AsyncClient(timeout=5.0) as client:
            resp = await client.get(url, params=params)
            resp.raise_for_status()
            data = resp.json().get("data", {})

        result = {
            "name": data.get("f58", INDEX_MAP[code]["name"]),
            "code": code,
            "current": data.get("f43", 0) / 100,
            "high": data.get("f45", 0) / 100,
            "low": data.get("f46", 0) / 100,
            "open": data.get("f44", 0) / 100,
            "source": "eastmoney",
            "timestamp": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime()),
            "cached": False,
        }

        # 更新缓存
        cache[code] = {"time": time.time(), "data": result}

        return JSONResponse(result)
    except httpx.RequestError as e:
        return JSONResponse({"error": f"request error: {str(e)}"}, status_code=502)
    except httpx.HTTPStatusError as e:
        return JSONResponse({"error": f"bad status: {str(e)}"}, status_code=502)
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)
