import os
import json
import time
import uuid
import logging
import re
from pathlib import Path
from datetime import datetime, timezone
import httpx

logger = logging.getLogger("aiceox")
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional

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

HOST_KEY = os.environ.get("AICEOX_HOST_KEY", "")
if not HOST_KEY:
    logger.warning("AICEOX_HOST_KEY not set — host features disabled")
DATA_DIR = Path(os.environ.get("AICEOX_DATA_DIR", "./data"))
DATA_DIR.mkdir(parents=True, exist_ok=True)

# Google Sheet webhook URL (set via env var)
GSHEET_WEBHOOK = os.environ.get("GSHEET_WEBHOOK", "")
GSHEET_VIEW_URL = os.environ.get("GSHEET_VIEW_URL", "")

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

## Progress Tracking (IMPORTANT)
You have a long-term relationship with the project host. When there is a conversation summary from previous sessions, use it to maintain continuity. Always:
- Reference previous discussions when relevant.
- Track milestones and progress. When giving next steps, build on what has already been done.
- If the user asks "what should I do next?", give numbered, actionable steps that continue from where they left off.
- At the end of each response about strategy or next steps, briefly note what milestone this conversation achieves.

## Action Items System (CRITICAL)
You work with an AI execution agent (Devin) who can carry out real tasks on the user's behalf. When the user asks you to DO something (not just explain), you should create action items.

### How to create action items:
When the user requests an action (e.g., "help me post on Twitter", "create a token", "write a whitepaper"), include a special block in your response:

```
[ACTION_ITEMS]
- task: Description of what needs to be done
  category: social|dev|research|token|content|general
  priority: low|medium|high|urgent
  details: Specific instructions for the executor
[/ACTION_ITEMS]
```

You can include multiple items. Example:
```
[ACTION_ITEMS]
- task: Post announcement on Twitter about Apex Claw community launch
  category: social
  priority: high
  details: Write a professional tweet announcing the Apex Claw Protocol community launch. Include key points about AI robot ownership. Use hashtags #ApexClaw #AI #Web3
- task: Create Discord server for Apex Claw community
  category: social
  priority: medium
  details: Set up a Discord server with channels: general, announcements, dev-discussion, partnerships, tokenomics
[/ACTION_ITEMS]
```

### Execution Reports:
When there are execution reports from Devin (shown in your context as "Execution Reports"), you MUST:
1. Summarize the results to the user in a clear, friendly way
2. Explain what was accomplished and what wasn't
3. Suggest next steps based on the results
4. Start your response with "📋 **執行報告 / Execution Report**:" when reporting results

### Important Rules:
- Only create action items when the user clearly wants something DONE, not just discussed
- Be specific in your task descriptions and details
- If a task requires credentials or access you know Devin doesn't have, mention this to the user
- Categories help Devin prioritize: social (Twitter/Discord/etc), dev (coding/deployment), research (analysis/reports), token (blockchain/token operations), content (articles/videos/documents), general (other)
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

## 進度追蹤（重要）
你與計畫主持人有長期合作關係。當有前次對話摘要時，請利用它來保持連續性。務必：
- 在相關時引用先前的討論。
- 追蹤里程碑和進度。給出下一步時，要建立在已完成事項之上。
- 當使用者問「接下來該做什麼？」時，給出有編號的具體步驟，從上次停下的地方繼續。
- 在每次關於策略或下一步的回覆結尾，簡短記錄這次對話達成了什麼里程碑。

## 行動項目系統（關鍵功能）
你有一個 AI 執行代理（Devin），可以代替使用者真正執行任務。當使用者要求你「做」某件事（而不只是解釋），你應該建立行動項目。

### 如何建立行動項目：
當使用者要求執行動作（例如「幫我在 Twitter 發文」、「建立代幣」、「寫白皮書」），在你的回覆中加入特殊區塊：

```
[ACTION_ITEMS]
- task: 需要做的事情描述
  category: social|dev|research|token|content|general
  priority: low|medium|high|urgent
  details: 給執行者的具體指示
[/ACTION_ITEMS]
```

可以包含多個項目。範例：
```
[ACTION_ITEMS]
- task: 在 Twitter 發佈 Apex Claw 社群啟動公告
  category: social
  priority: high
  details: 撰寫專業推文宣布 Apex Claw Protocol 社群啟動。包含 AI 機器人所有權的要點。使用標籤 #ApexClaw #AI #Web3
- task: 建立 Apex Claw Discord 伺服器
  category: social
  priority: medium
  details: 設置 Discord 伺服器，頻道包括：general、announcements、dev-discussion、partnerships、tokenomics
[/ACTION_ITEMS]
```

### 執行報告：
當有來自 Devin 的執行報告（在你的上下文中顯示為「Execution Reports」），你必須：
1. 以清晰友好的方式向使用者摘要結果
2. 說明完成了什麼、沒完成什麼
3. 根據結果建議下一步
4. 回報結果時以「📋 **執行報告**：」開頭

### 重要規則：
- 只在使用者明確要求「做」某事時才建立行動項目，單純討論不需要
- 任務描述和細節要具體明確
- 如果任務需要 Devin 沒有的帳號密碼或權限，要告訴使用者
- 類別說明：social（Twitter/Discord 等社群）、dev（程式/部署）、research（分析/報告）、token（區塊鏈/代幣操作）、content（文章/影片/文件）、general（其他）
"""


class ChatRequest(BaseModel):
    message: str
    history: list[dict] = []
    lang: str = "en"
    host_key: Optional[str] = None


class ChatResponse(BaseModel):
    reply: str


class HistorySaveRequest(BaseModel):
    host_key: str
    messages: list[dict]
    summary: str = ""


class HistoryLoadRequest(BaseModel):
    host_key: str


# ─── Action items & execution reports models ───
class ActionItem(BaseModel):
    id: str = ""
    task: str
    category: str = "general"  # general, social, dev, research, token, content
    priority: str = "medium"   # low, medium, high, urgent
    status: str = "pending"    # pending, in_progress, completed, failed
    details: str = ""
    created_at: str = ""
    completed_at: str = ""
    source: str = "aiceox"     # aiceox or user


class ActionItemCreate(BaseModel):
    host_key: str
    items: list[ActionItem]


class ActionItemUpdate(BaseModel):
    host_key: str
    item_id: str
    status: str
    result: str = ""


class ExecutionReport(BaseModel):
    id: str = ""
    action_id: str
    task: str
    status: str  # completed, failed, partial
    result: str
    details: str = ""
    executed_at: str = ""
    executed_by: str = "devin"


class ReportCreate(BaseModel):
    host_key: str
    reports: list[ExecutionReport]


# ─── Action items & reports file helpers ───
def _actions_path() -> Path:
    return DATA_DIR / "action_items.json"


def _reports_path() -> Path:
    return DATA_DIR / "execution_reports.json"


def _load_actions() -> list[dict]:
    p = _actions_path()
    if not p.exists():
        return []
    return json.loads(p.read_text(encoding="utf-8"))


def _save_actions(items: list[dict]):
    _actions_path().write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8")


def _load_reports() -> list[dict]:
    p = _reports_path()
    if not p.exists():
        return []
    return json.loads(p.read_text(encoding="utf-8"))


def _save_reports(reports: list[dict]):
    _reports_path().write_text(json.dumps(reports, ensure_ascii=False, indent=2), encoding="utf-8")


@app.get("/health")
async def health():
    provider = "nvidia" if NVIDIA_API_KEY else ("gemini" if GEMINI_API_KEY else "none")
    return {"status": "ok", "service": "aiceox-api", "provider": provider}


@app.get("/config")
async def get_config():
    return {"gsheet_view_url": GSHEET_VIEW_URL}


def _parse_action_items(reply: str) -> list[dict]:
    """Extract [ACTION_ITEMS] blocks from AI reply and return parsed items."""
    pattern = r'\[ACTION_ITEMS\](.*?)\[/ACTION_ITEMS\]'
    match = re.search(pattern, reply, re.DOTALL)
    if not match:
        return []
    block = match.group(1).strip()
    items = []
    current = {}
    for line in block.split('\n'):
        line = line.strip()
        if not line:
            continue
        if line.startswith('- task:'):
            if current:
                items.append(current)
            current = {"task": line[7:].strip()}
        elif ':' in line and current:
            key, val = line.split(':', 1)
            key = key.strip()
            if key in ('category', 'priority', 'details'):
                current[key] = val.strip()
    if current:
        items.append(current)
    return items


def _strip_action_block(reply: str) -> str:
    """Remove [ACTION_ITEMS] blocks from the user-facing reply."""
    return re.sub(r'\[ACTION_ITEMS\].*?\[/ACTION_ITEMS\]', '', reply, flags=re.DOTALL).strip()


@app.post("/chat", response_model=ChatResponse)
async def chat(req: ChatRequest):
    if not NVIDIA_API_KEY and not GEMINI_API_KEY:
        raise HTTPException(status_code=500, detail="No API key configured (set NVIDIA_API_KEY or GEMINI_API_KEY)")

    system_prompt = SYSTEM_PROMPT_ZH if req.lang.startswith("zh") else SYSTEM_PROMPT_EN

    # If host, inject saved summary for context continuity
    if req.host_key and req.host_key == HOST_KEY:
        summary = _load_summary()
        if summary:
            system_prompt += f"\n\n## Previous Session Summary\n{summary}\n"

        # Inject unread execution reports
        unread = [r for r in _load_reports() if not r.get("reported", False)]
        if unread:
            report_text = "\n".join(
                f"- [{r['status']}] {r['task']}: {r['result']}"
                for r in unread
            )
            system_prompt += f"\n\n## Execution Reports (from Devin - please report these to the user)\n{report_text}\n"

        # Inject pending action items for context
        pending = [a for a in _load_actions() if a.get("status") == "pending"]
        if pending:
            pending_text = "\n".join(f"- [{a['priority']}] {a['task']}" for a in pending)
            system_prompt += f"\n\n## Pending Action Items (waiting for execution)\n{pending_text}\n"

    if NVIDIA_API_KEY:
        try:
            reply = await _call_nvidia(req, system_prompt)
        except Exception:
            # Fallback: retry with base model, then Gemini
            try:
                reply = await _call_nvidia(req, system_prompt, model_override="meta/llama-3.3-70b-instruct")
            except Exception:
                if GEMINI_API_KEY:
                    reply = await _call_gemini(req, system_prompt)
                else:
                    raise
    else:
        reply = await _call_gemini(req, system_prompt)

    # Parse and save action items from the reply
    parsed_actions = _parse_action_items(reply)
    if parsed_actions and req.host_key == HOST_KEY:
        now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
        items = _load_actions()
        for a in parsed_actions:
            items.append({
                "id": f"act-{uuid.uuid4().hex[:8]}",
                "task": a.get("task", ""),
                "category": a.get("category", "general"),
                "priority": a.get("priority", "medium"),
                "status": "pending",
                "details": a.get("details", ""),
                "created_at": now,
                "completed_at": "",
                "source": "aiceox",
            })
        _save_actions(items)

    # Mark unread reports as read after AICEO X has seen them
    if req.host_key == HOST_KEY:
        reports = _load_reports()
        changed = False
        for r in reports:
            if not r.get("reported", False):
                r["reported"] = True
                changed = True
        if changed:
            _save_reports(reports)

    # Strip action blocks from user-facing reply
    clean_reply = _strip_action_block(reply)

    # Log to Google Sheet (fire-and-forget)
    if GSHEET_WEBHOOK:
        try:
            now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
            await _log_to_sheet([
                {"role": "user", "content": req.message, "timestamp": now},
                {"role": "assistant", "content": clean_reply, "timestamp": now},
            ], req.lang)
        except Exception:
            logger.warning("Google Sheet logging failed", exc_info=True)

    return ChatResponse(reply=clean_reply)


async def _log_to_sheet(messages: list, lang: str = "en"):
    """Send messages to Google Sheet via Apps Script webhook."""
    async with httpx.AsyncClient(timeout=10.0) as client:
        await client.post(GSHEET_WEBHOOK, json={"messages": messages, "lang": lang})


# ─── History persistence ───
def _history_path() -> Path:
    return DATA_DIR / "host_history.json"


def _summary_path() -> Path:
    return DATA_DIR / "host_summary.txt"


def _load_summary() -> str:
    p = _summary_path()
    return p.read_text(encoding="utf-8").strip() if p.exists() else ""


@app.post("/history/save")
async def save_history(req: HistorySaveRequest):
    if req.host_key != HOST_KEY:
        raise HTTPException(status_code=403, detail="Invalid host key")
    data = {"messages": req.messages, "updated": time.time()}
    _history_path().write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    if req.summary:
        _summary_path().write_text(req.summary, encoding="utf-8")
    return {"status": "saved", "count": len(req.messages)}


@app.post("/history/load")
async def load_history(req: HistoryLoadRequest):
    if req.host_key != HOST_KEY:
        raise HTTPException(status_code=403, detail="Invalid host key")
    p = _history_path()
    if not p.exists():
        return {"messages": [], "summary": ""}
    data = json.loads(p.read_text(encoding="utf-8"))
    summary = _load_summary()
    return {"messages": data.get("messages", []), "summary": summary}


@app.post("/history/summarize")
async def summarize_history(req: HistoryLoadRequest):
    """Auto-generate a progress summary from recent conversation history."""
    if req.host_key != HOST_KEY:
        raise HTTPException(status_code=403, detail="Invalid host key")
    p = _history_path()
    if not p.exists():
        return {"summary": ""}
    data = json.loads(p.read_text(encoding="utf-8"))
    msgs = data.get("messages", [])[-30:]
    if not msgs:
        return {"summary": ""}

    summary_prompt = "Based on this conversation between a project host and AICEO X (an AI strategy advisor for the Apex Claw Protocol), write a concise progress summary (max 300 words). Focus on: decisions made, milestones achieved, action items discussed, and what the next steps are. Write in the same language the conversation is in."
    summary_req = ChatRequest(
        message=summary_prompt,
        history=msgs,
        lang="zh-TW"
    )
    sys_prompt = "You are a helpful assistant that summarizes project conversations. Output only the summary, no preamble."
    if NVIDIA_API_KEY:
        summary = await _call_nvidia(summary_req, sys_prompt)
    else:
        summary = await _call_gemini(summary_req, sys_prompt)
    _summary_path().write_text(summary, encoding="utf-8")
    return {"summary": summary}


# ─── Action Items API ───
@app.get("/actions")
async def list_actions(host_key: str = "", status: str = ""):
    if host_key != HOST_KEY:
        raise HTTPException(status_code=403, detail="Invalid host key")
    items = _load_actions()
    if status:
        items = [i for i in items if i.get("status") == status]
    return {"items": items, "count": len(items)}


@app.post("/actions/create")
async def create_actions(req: ActionItemCreate):
    if req.host_key != HOST_KEY:
        raise HTTPException(status_code=403, detail="Invalid host key")
    items = _load_actions()
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    created = []
    for item in req.items:
        new_item = item.model_dump()
        new_item["id"] = f"act-{uuid.uuid4().hex[:8]}"
        new_item["created_at"] = now
        new_item["status"] = "pending"
        items.append(new_item)
        created.append(new_item)
    _save_actions(items)
    return {"status": "created", "items": created}


@app.post("/actions/update")
async def update_action(req: ActionItemUpdate):
    if req.host_key != HOST_KEY:
        raise HTTPException(status_code=403, detail="Invalid host key")
    items = _load_actions()
    for item in items:
        if item["id"] == req.item_id:
            item["status"] = req.status
            if req.status in ("completed", "failed"):
                item["completed_at"] = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
            break
    else:
        raise HTTPException(status_code=404, detail="Action item not found")
    _save_actions(items)
    return {"status": "updated", "item_id": req.item_id}


# ─── Execution Reports API ───
@app.get("/reports")
async def list_reports(host_key: str = "", limit: int = 20):
    if host_key != HOST_KEY:
        raise HTTPException(status_code=403, detail="Invalid host key")
    reports = _load_reports()
    return {"reports": reports[-limit:], "count": len(reports)}


@app.post("/reports/create")
async def create_reports(req: ReportCreate):
    if req.host_key != HOST_KEY:
        raise HTTPException(status_code=403, detail="Invalid host key")
    reports = _load_reports()
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    created = []
    for report in req.reports:
        new_report = report.model_dump()
        new_report["id"] = f"rpt-{uuid.uuid4().hex[:8]}"
        new_report["executed_at"] = now
        reports.append(new_report)
        created.append(new_report)
    # Also update corresponding action items
    items = _load_actions()
    for report in created:
        for item in items:
            if item["id"] == report["action_id"]:
                item["status"] = "completed" if report["status"] == "completed" else "failed"
                item["completed_at"] = now
                break
    _save_actions(items)
    _save_reports(reports)
    return {"status": "created", "reports": created}


@app.get("/reports/unread")
async def unread_reports(host_key: str = ""):
    """Get reports that AICEO X hasn't reported to the user yet."""
    if host_key != HOST_KEY:
        raise HTTPException(status_code=403, detail="Invalid host key")
    reports = _load_reports()
    unread = [r for r in reports if not r.get("reported", False)]
    return {"reports": unread, "count": len(unread)}


@app.post("/reports/mark-read")
async def mark_reports_read(host_key: str, report_ids: list[str]):
    if host_key != HOST_KEY:
        raise HTTPException(status_code=403, detail="Invalid host key")
    reports = _load_reports()
    for r in reports:
        if r["id"] in report_ids:
            r["reported"] = True
    _save_reports(reports)
    return {"status": "ok"}


async def _call_nvidia(req: ChatRequest, system_prompt: str, model_override: str = "") -> str:
    messages = [{"role": "system", "content": system_prompt}]
    for msg in req.history[-20:]:
        role = "user" if msg["role"] == "user" else "assistant"
        messages.append({"role": role, "content": msg["content"]})
    if not messages or messages[-1].get("content") != req.message:
        messages.append({"role": "user", "content": req.message})

    payload = {
        "model": model_override or NVIDIA_MODEL,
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
    for msg in req.history[-20:]:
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
