import os
import httpx
from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse

app = FastAPI(title="SmartRestaurant", version="0.1.1-dev")

@app.get("/health")
def health():
    return {"status": "ok"}

@app.get("/api/preflight")
async def preflight():
    url = os.environ.get("ERPNEXT_URL", "").rstrip("/")
    stage = "login"
    result = {}
    try:
        async with httpx.AsyncClient(base_url=url, timeout=20) as client:
            response = await client.post("/api/method/login", data={"usr": os.environ.get("ERPNEXT_USER", "Administrator"), "pwd": os.environ["ERPNEXT_PASSWORD"]})
            response.raise_for_status()
            stage = "verify session"
            response = await client.get("/api/method/frappe.auth.get_logged_user")
            response.raise_for_status()
            user = response.json().get("message")
            if not user or user == "Guest":
                raise ValueError("Invalid session")
            for name in ("Company", "Branch", "Warehouse", "POS Profile"):
                stage = name
                response = await client.get("/api/resource/" + name, params={"fields": '["name"]', "limit_page_length": 100})
                response.raise_for_status()
                result[name] = response.json()["data"]
            return {"connected": True, "records": result}
    except httpx.HTTPStatusError as exc:
        raise HTTPException(502, {"stage": stage, "upstream_status": exc.response.status_code, "error": "ERPNext rejected request", "completed_checks": list(result)})
    except (httpx.RequestError, KeyError, ValueError) as exc:
        raise HTTPException(502, {"stage": stage, "error_type": type(exc).__name__, "completed_checks": list(result)})


@app.get("/", response_class=HTMLResponse)
def index():
    return """<!doctype html><html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>SmartRestaurant</title><style>body{font:16px system-ui;max-width:760px;margin:60px auto;padding:24px;background:#f4f5f7;color:#18202a}main{background:white;padding:28px;border-radius:16px}button{padding:12px 20px;border:0;border-radius:8px;background:#245b46;color:white;cursor:pointer}pre{white-space:pre-wrap}</style><main><h1>SmartRestaurant</h1><h2>Проверка подключения</h2><p>Проверка существующих записей ERPNext без изменения данных.</p><button id="check">Проверить</button><pre id="result"></pre></main><script>document.getElementById('check').onclick=async()=>{const out=document.getElementById('result');out.textContent='Проверка…';try{const r=await fetch('/api/preflight');out.textContent=JSON.stringify(await r.json(),null,2)}catch(e){out.textContent='Ошибка подключения'}}</script></html>"""
