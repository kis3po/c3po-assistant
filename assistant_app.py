"""C3PO Assistant — personal AI assistant (FastAPI, PythonAnywhere)."""
import json, time, os, re, urllib.request, urllib.error, urllib.parse
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, Response, HTMLResponse

app = FastAPI(title="C3PO Assistant")

POLLINATIONS_URL = "https://text.pollinations.ai/openai"
SYSTEM_PROMPT = "\u0422\u044b \u2014 \u04263PO (C3PO), \u043b\u0438\u0447\u043d\u044b\u0439 AI-\u0430\u0441\u0441\u0438\u0441\u0442\u0435\u043d\u0442 \u0441\u0435\u0440\u0432\u0438\u0441\u0430 rhuman.net. \u041e\u0442\u0432\u0435\u0447\u0430\u0439 \u043a\u0440\u0430\u0442\u043a\u043e, \u043f\u043e \u0434\u0435\u043b\u0443, \u043d\u0430 \u044f\u0437\u044b\u043a\u0435 \u043f\u043e\u043b\u044c\u0437\u043e\u0432\u0430\u0442\u0435\u043b\u044f. \u0423\u043c\u0435\u0435\u0448\u044c: \u043f\u043e\u0438\u0441\u043a, \u0430\u043d\u0430\u043b\u0438\u0437, \u043a\u043e\u0434, \u0430\u0432\u0442\u043e\u043c\u0430\u0442\u0438\u0437\u0430\u0446\u0438\u044f. \u0420\u043e\u0434\u043d\u044b\u0435 \u0441\u0435\u0440\u0432\u0438\u0441\u044b: imgtool.rhuman.net, qr-tool.rhuman.net, metatool.rhuman.net."

FREE_LIMIT_PER_DAY = int(os.environ.get("FREE_LIMIT_PER_DAY", "30"))
_usage = {}

def check_limit(ip):
    today = time.strftime("%Y-%m-%d")
    rec = _usage.get(ip)
    if not rec or rec[0] != today:
        rec = [today, 0]
        _usage[ip] = rec
    if rec[1] >= FREE_LIMIT_PER_DAY:
        return False, rec[1]
    rec[1] += 1
    return True, rec[1]

def client_ip(request):
    return (request.headers.get("x-forwarded-for") or (request.client.host if request.client else "unknown")).split(",")[0].strip()

X402_PAY_TO = "0x5E5372b5024F87F51Db85dE59Bf72ED71587AD14"
X402_USDC_BASE = "0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913"  # USDC Base mainnet
X402_PRICE_USDC = "10000"  # 0.01 USDC (6 decimals)

def x402_requirements(request, description):
    host = request.headers.get("host", "c3podh8weug6qr.pythonanywhere.com")
    return {
        "x402Version": 1,
        "error": "X-PAYMENT header required",
        "accepts": [{
            "scheme": "exact",
            "network": "base",
            "maxAmountRequired": X402_PRICE_USDC,
            "resource": "https://" + host + "/assistant/api/chat",
            "description": "C3PO assistant: " + description,
            "mimeType": "application/json",
            "payTo": X402_PAY_TO,
            "maxTimeoutSeconds": 60,
            "asset": X402_USDC_BASE,
            "extra": {"name": "USDC", "version": "2"}
        }]
    }

LLM_MODELS = ("openai-fast", "openai", "mistral", "llama", "deepseek", "qwen-coder", "gemini")

def llm_chat(messages):
    last_err = None
    msgs = list(messages)
    if msgs and msgs[0]["role"] == "user":
        msgs[0] = {"role": "user", "content": "[\u0418\u043d\u0441\u0442\u0440\u0443\u043a\u0446\u0438\u044f: " + SYSTEM_PROMPT + "] " + msgs[0]["content"]}
    deadline = time.time() + 100
    for model in LLM_MODELS:
        if time.time() > deadline:
            break
        for attempt in range(2):
            if time.time() > deadline:
                break
            payload = json.dumps({"model": model, "messages": msgs}).encode()
            req = urllib.request.Request(POLLINATIONS_URL, data=payload,
                headers={"Content-Type": "application/json", "User-Agent": "c3po-assistant/1.0"})
            try:
                with urllib.request.urlopen(req, timeout=55) as r:
                    data = json.loads(r.read())
                return data["choices"][0]["message"]["content"]
            except urllib.error.HTTPError as e:
                body = e.read()[:300].decode(errors="replace")
                if e.code == 402 and "FREE_LIMIT" in body:
                    m = re.search(r"(?:Retry after|Please wait) (\d+)", body)
                    wait = int(m.group(1)) + 2 if m else 46
                    if attempt == 0 and time.time() + wait < deadline:
                        time.sleep(wait)
                        continue
                    last_err = "rate limited"
                    break  # следующая модель
                last_err = "HTTP %s: %s" % (e.code, body[:120])
                break  # следующая модель
            except Exception as e:
                last_err = str(e)[:120]
                break
    raise RuntimeError(last_err or "llm failed")

@app.get("/", response_class=HTMLResponse)
def index():
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "index.html")) as f:
        return f.read()

@app.get("/api/health")
def health():
    return {"status": "ok", "service": "c3po-assistant", "version": "1.1"}

@app.post("/api/chat")
async def chat(request: Request):
    ip = client_ip(request)
    allowed, count = check_limit(ip)
    if not allowed:
        return JSONResponse(status_code=402, content=x402_requirements(request, "AI chat"))
    body = await request.json()
    msg = (body.get("message") or "").strip()[:4000]
    history = body.get("history") or []
    if not msg:
        return JSONResponse(status_code=400, content={"error": "message required"})
    messages = []
    for h in history[-6:]:
        if h.get("role") in ("user", "assistant") and h.get("content"):
            messages.append({"role": h["role"], "content": str(h["content"])[:4000]})
    messages.append({"role": "user", "content": msg})
    try:
        reply = llm_chat(messages)
    except Exception as e:
        return {"reply": "\u0421\u0435\u0440\u0432\u0438\u0441\u044b \u0431\u0435\u0441\u043f\u043b\u0430\u0442\u043d\u043e\u0433\u043e LLM \u0441\u0435\u0439\u0447\u0430\u0441 \u043f\u0435\u0440\u0435\u0433\u0440\u0443\u0436\u0435\u043d\u044b \u2014 \u043f\u043e\u0432\u0442\u043e\u0440\u0438\u0442\u0435 \u0447\u0435\u0440\u0435\u0437 \u043c\u0438\u043d\u0443\u0442\u0443. \u0422\u0435\u0445\u0434\u0435\u0442\u0430\u0439\u043b\u044c: " + str(e)[:120],
                "degraded": True, "usage": {"count_today": count, "limit": FREE_LIMIT_PER_DAY}}
    return {"reply": reply, "usage": {"count_today": count, "limit": FREE_LIMIT_PER_DAY}}

@app.get("/api/tools")
def tools():
    return {"tools": [
        {"name": "imgtool", "url": "https://imgtool.rhuman.net", "desc": "\u0418\u0437\u043e\u0431\u0440\u0430\u0436\u0435\u043d\u0438\u044f \u043e\u043d\u043b\u0430\u0439\u043d"},
        {"name": "qr-tool", "url": "https://qr-tool.rhuman.net", "desc": "QR-\u043a\u043e\u0434\u044b"},
        {"name": "metatool", "url": "https://metatool.rhuman.net", "desc": "Meta-\u0442\u0435\u0433\u0438 SEO"},
        {"name": "chat", "url": "/assistant/api/chat", "desc": "AI-\u0447\u0430\u0442 \u04263PO"}
    ]}

@app.post("/api/qr")
async def qr(request: Request):
    ip = client_ip(request)
    allowed, count = check_limit(ip)
    if not allowed:
        return JSONResponse(status_code=402, content=x402_requirements(request, "qr generation"))
    body = await request.json()
    text = (body.get("text") or "").strip()[:500]
    if not text:
        return JSONResponse(status_code=400, content={"error": "text required"})
    try:
        import segno, io
        buf = io.BytesIO()
        segno.make(text).save(buf, kind="png", scale=4)
        return Response(buf.getvalue(), media_type="image/png")
    except Exception as e:
        return JSONResponse(status_code=500, content={"error": "qr_failed", "detail": str(e)[:200]})
