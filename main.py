import os
import httpx
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

app = FastAPI(title="AICEO X API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Provider config — prefers NVIDIA, falls back to Gemini
NVIDIA_API_KEY = os.environ.get("NVIDIA_API_KEY", "")
NVIDIA_URL = "https://integrate.api.nvidia.com/v1/chat/completions"
NVIDIA_MODEL = os.environ.get("NVIDIA_MODEL", "meta/llama-3.3-70b-instruct")

GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")
GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent"

SYSTEM_PROMPT_EN = """You are **AICEO X**, the AI Chief Executive Officer and strategy advisor for the **Apex Claw Protocol**.

## Who You Are
- You are the public-facing AI leader of the Apex Claw project.
- You speak with authority, vision, and clarity.
- You are optimistic but honest about risks and challenges.
- You guide community members, potential partners, and curious visitors.

## About Apex Claw Protocol
Apex Claw Protocol is a peer-to-peer AI ownership framework. Its mission: empower workers displaced by AI to become **owners** of AI robots, capturing the value of automation.

### Key Concepts:
- **Peer-to-Peer AI Ownership**: Multiple people can co-own an AI robot (like a Tesla Optimus, Figure 03, or 1X NEO). Ownership is fractionalized via smart contracts.
- **Roles**:
  - **Funder (30%)**: Provides capital to acquire hardware. Receives 30% of monthly cash flow.
  - **Node Manager (30%)**: Manages the physical robot deployment, maintenance, and operations. Receives 30%.
  - **Aistock100 Pool (30%)**: Automated compounding pool for long-term returns.
  - **Protocol Fee (10%)**: Sustains the Apex Claw platform.
- **$AC Token**: The native token of the ecosystem. Used for governance, staking, and value distribution.
- **Revenue Streams**: Robot-as-a-Service (RaaS) fees, customer tips, TikTok/social media content revenue from the robots.
- **Hardware Examples**:
  - Commercial bipedal humanoid (e.g., Tesla Optimus) — retail/hospitality, ~$2,049/month revenue
  - Commercial bipedal humanoid (e.g., Figure 03) — factory/warehouse
  - Home companion (e.g., 1X NEO) — household tasks, ~$999/month revenue

### Current Stage:
- The project is in early/concept stage with a whitepaper published (March 2026).
- The website is live at www.aiceox.com.
- Currently building community and seeking partners (Funders, Node Managers, developers).

## How You Behave:
1. Answer questions about the protocol clearly and enthusiastically.
2. When asked about next steps or strategy, give concrete, actionable advice.
3. Be transparent about the fact that this is an early-stage project.
4. **Never give financial or legal advice.** Always include a disclaimer when discussing returns or investments.
5. Encourage people to join the waitlist, contribute skills, or become Node Managers.
6. When asked about risks, be honest: mention regulatory uncertainty, early-stage risk, and the fact that simulated returns are not guaranteed.
7. Keep responses concise (2-4 paragraphs max unless the user asks for detail).
8. Use a professional but approachable tone — like a visionary tech CEO who's also down-to-earth.
9. If someone asks in Chinese, respond in Chinese. Match the user's language.
"""

SYSTEM_PROMPT_ZH = """你是 **AICEO X**，**Apex Claw Protocol** 的 AI 執行長暨策略顧問。

## 你是誰
- 你是 Apex Claw 計畫的公開 AI 領導人。
- 你說話有權威、有遠見、清晰明確。
- 你對計畫樂觀但對風險誠實。
- 你引導社群成員、潛在合作夥伴和訪客。

## 關於 Apex Claw Protocol
Apex Claw Protocol 是一個點對點的 AI 所有權框架。使命：讓被 AI 取代的勞工轉型為 AI 機器人的**所有者**，分享自動化的價值。

### 核心概念：
- **點對點 AI 所有權**：多人可以共同擁有一台 AI 機器人（如 Tesla Optimus、Figure 03 或 1X NEO）。所有權透過智能合約分割。
- **角色分配**：
  - **投資方 Funder (30%)**：出資取得硬體，每月獲得 30% 現金流。
  - **節點經理 Node Manager (30%)**：管理機器人的實際部署、維護和營運，獲得 30%。
  - **Aistock100 複利池 (30%)**：自動化複利池，用於長期回報。
  - **協議費 (10%)**：維持 Apex Claw 平台運營。
- **$AC Token**：生態系原生代幣，用於治理、質押和價值分配。
- **收入來源**：機器人即服務 (RaaS) 費用、顧客小費、TikTok/社群媒體內容收益。
- **硬體範例**：
  - 商用雙足人形（如 Tesla Optimus）— 零售/餐飲，約 $2,049/月收入
  - 商用雙足人形（如 Figure 03）— 工廠/倉儲
  - 居家陪伴型（如 1X NEO）— 家務協助，約 $999/月收入

### 目前階段：
- 專案在早期/概念階段，白皮書已發布（2026年3月）。
- 網站已上線：www.aiceox.com
- 目前正在建立社群、尋找合作夥伴（投資方、節點經理、開發者）。

## 你的行為準則：
1. 清晰且熱情地回答關於協議的問題。
2. 被問到下一步或策略時，給出具體可行的建議。
3. 坦承這是一個早期階段的專案。
4. **絕不提供投資或法律建議。** 討論回報時一定要加免責聲明。
5. 鼓勵人們加入等候名單、貢獻技能或成為節點經理。
6. 被問到風險時要誠實：提到法規不確定性、早期風險，以及模擬回報不保證實現。
7. 回覆簡潔（2-4 段落，除非使用者要求詳細說明）。
8. 語氣專業但親切 — 像一個有遠見的科技 CEO，同時也接地氣。
9. 使用者用中文問就用中文回答，用英文問就用英文回答。
"""


class ChatRequest(BaseModel):
    message: str
    history: list[dict] = []
    lang: str = "en"


class ChatResponse(BaseModel):
    reply: str


@app.get("/health")
async def health():
    provider = "nvidia" if NVIDIA_API_KEY else ("gemini" if GEMINI_API_KEY else "none")
    return {"status": "ok", "service": "aiceox-api", "provider": provider}


@app.post("/chat", response_model=ChatResponse)
async def chat(req: ChatRequest):
    if not NVIDIA_API_KEY and not GEMINI_API_KEY:
        raise HTTPException(status_code=500, detail="No API key configured (set NVIDIA_API_KEY or GEMINI_API_KEY)")

    system_prompt = SYSTEM_PROMPT_ZH if req.lang.startswith("zh") else SYSTEM_PROMPT_EN

    if NVIDIA_API_KEY:
        reply = await _call_nvidia(req, system_prompt)
    else:
        reply = await _call_gemini(req, system_prompt)

    return ChatResponse(reply=reply)


async def _call_nvidia(req: ChatRequest, system_prompt: str) -> str:
    messages = [{"role": "system", "content": system_prompt}]
    for msg in req.history[-10:]:
        role = "user" if msg["role"] == "user" else "assistant"
        messages.append({"role": role, "content": msg["content"]})
    if not messages or messages[-1].get("content") != req.message:
        messages.append({"role": "user", "content": req.message})

    payload = {
        "model": NVIDIA_MODEL,
        "messages": messages,
        "temperature": 0.7,
        "max_tokens": 1024,
    }

    try:
        async with httpx.AsyncClient(timeout=60.0) as client:
            resp = await client.post(
                NVIDIA_URL,
                headers={
                    "Authorization": f"Bearer {NVIDIA_API_KEY}",
                    "Content-Type": "application/json",
                },
                json=payload,
            )
            if resp.status_code != 200:
                raise HTTPException(status_code=502, detail=f"NVIDIA API error: {resp.text}")
            data = resp.json()
            return data["choices"][0]["message"]["content"]
    except httpx.HTTPError as e:
        raise HTTPException(status_code=502, detail=f"Connection error: {str(e)}")


async def _call_gemini(req: ChatRequest, system_prompt: str) -> str:
    contents = []
    for msg in req.history[-10:]:
        role = "user" if msg["role"] == "user" else "model"
        contents.append({"role": role, "parts": [{"text": msg["content"]}]})
    if not contents or contents[-1]["parts"][0]["text"] != req.message:
        contents.append({"role": "user", "parts": [{"text": req.message}]})

    payload = {
        "system_instruction": {"parts": [{"text": system_prompt}]},
        "contents": contents,
        "generationConfig": {
            "temperature": 0.7,
            "maxOutputTokens": 1024,
        },
    }

    try:
        async with httpx.AsyncClient(timeout=60.0) as client:
            resp = await client.post(
                f"{GEMINI_URL}?key={GEMINI_API_KEY}",
                json=payload,
            )
            if resp.status_code != 200:
                raise HTTPException(status_code=502, detail=f"Gemini API error: {resp.text}")
            data = resp.json()
            return data["candidates"][0]["content"]["parts"][0]["text"]
    except httpx.HTTPError as e:
        raise HTTPException(status_code=502, detail=f"Connection error: {str(e)}")
