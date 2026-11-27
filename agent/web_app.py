#!/usr/bin/env python
# -*- coding: utf-8 -*-

'''
@File    :   web_app.py
@Time    :   2025/06/24 10:00:00
@Author  :   codemilestones
@Version :   1.0
@Desc    :   TinyCodeAgent 轻量 Web 界面
'''

import json
import os
import threading
import time
import uuid

import uvicorn
from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse, StreamingResponse
from pydantic import BaseModel

from agent import Agent

app = FastAPI(title="TinyCodeAgent")
agent = Agent()

DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
STORE_PATH = os.path.join(DATA_DIR, "conversations.json")
store_lock = threading.Lock()


def load_store() -> dict:
    if not os.path.exists(STORE_PATH):
        return {}
    try:
        with open(STORE_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def save_store(store: dict) -> None:
    os.makedirs(DATA_DIR, exist_ok=True)
    tmp_path = STORE_PATH + ".tmp"
    with open(tmp_path, "w", encoding="utf-8") as f:
        json.dump(store, f, ensure_ascii=False, indent=2)
    os.replace(tmp_path, STORE_PATH)


class ChatRequest(BaseModel):
    question: str
    conversation_id: str | None = None


class ChatResponse(BaseModel):
    answer: str


@app.get("/", response_class=HTMLResponse)
def index() -> str:
    return INDEX_HTML


@app.post("/api/chat", response_model=ChatResponse)
def chat(req: ChatRequest) -> ChatResponse:
    question = req.question.strip()
    if not question:
        raise HTTPException(status_code=400, detail="问题不能为空")

    try:
        answer, _ = agent.text_completion(question)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

    return ChatResponse(answer=answer)


@app.get("/api/conversations")
def list_conversations():
    with store_lock:
        store = load_store()
    items = [
        {
            "id": conv["id"],
            "title": conv.get("title") or "新对话",
            "updated_at": conv.get("updated_at", 0),
        }
        for conv in store.values()
    ]
    items.sort(key=lambda item: item["updated_at"], reverse=True)
    return items


@app.post("/api/conversations")
def create_conversation():
    conv = {
        "id": uuid.uuid4().hex,
        "title": "新对话",
        "updated_at": time.time(),
        "messages": [],
    }
    with store_lock:
        store = load_store()
        store[conv["id"]] = conv
        save_store(store)
    return conv


@app.get("/api/conversations/{conversation_id}")
def get_conversation(conversation_id: str):
    with store_lock:
        store = load_store()
    conv = store.get(conversation_id)
    if not conv:
        raise HTTPException(status_code=404, detail="对话不存在")
    return conv


@app.delete("/api/conversations/{conversation_id}")
def delete_conversation(conversation_id: str):
    with store_lock:
        store = load_store()
        if conversation_id not in store:
            raise HTTPException(status_code=404, detail="对话不存在")
        del store[conversation_id]
        save_store(store)
    return {"ok": True}


@app.post("/api/chat/stream")
def chat_stream(req: ChatRequest):
    question = req.question.strip()
    if not question:
        raise HTTPException(status_code=400, detail="问题不能为空")

    with store_lock:
        store = load_store()
        conversation_id = req.conversation_id
        if not conversation_id or conversation_id not in store:
            conversation_id = uuid.uuid4().hex
            store[conversation_id] = {
                "id": conversation_id,
                "title": question[:20],
                "updated_at": time.time(),
                "messages": [],
            }
        conv = store[conversation_id]
        if not conv["messages"]:
            conv["title"] = question[:20]
        history = [
            {"role": msg["role"], "content": msg["content"]}
            for msg in conv["messages"]
        ]
        conv["messages"].append({"role": "user", "content": question})
        conv["updated_at"] = time.time()
        save_store(store)

    def event_stream():
        collected = []
        try:
            for chunk in agent.text_completion_stream(question, history):
                if chunk:
                    collected.append(chunk)
                    yield chunk
        except Exception as e:
            message = f"\n\n[错误] {e}"
            collected.append(message)
            yield message
        finally:
            answer = "".join(collected).strip()
            if answer:
                with store_lock:
                    store = load_store()
                    conv = store.get(conversation_id)
                    if conv is not None:
                        conv["messages"].append({"role": "assistant", "content": answer})
                        conv["updated_at"] = time.time()
                        save_store(store)

    return StreamingResponse(
        event_stream(),
        media_type="text/plain; charset=utf-8",
        headers={"X-Conversation-Id": conversation_id},
    )


INDEX_HTML = r"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>TinyCodeAgent</title>
<style>
  :root {
    --bg: #f5f7fb;
    --panel: #ffffff;
    --border: #e4e8f0;
    --text: #1f2937;
    --muted: #6b7280;
    --primary: #2563eb;
    --primary-hover: #1d4ed8;
  }
  * { box-sizing: border-box; }
  html, body { height: 100%; margin: 0; }
  body {
    background: linear-gradient(180deg, #eef3fb 0%, var(--bg) 100%);
    color: var(--text);
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "PingFang SC", "Microsoft YaHei", sans-serif;
    display: flex;
    justify-content: center;
    padding: 24px 16px;
  }
  .app {
    width: 100%;
    max-width: 1080px;
    height: calc(100vh - 48px);
    background: var(--panel);
    border: 1px solid var(--border);
    border-radius: 16px;
    box-shadow: 0 12px 32px rgba(15, 23, 42, 0.08);
    display: flex;
    overflow: hidden;
  }
  .sidebar {
    width: 240px;
    flex: none;
    border-right: 1px solid var(--border);
    background: #fbfcfe;
    display: flex;
    flex-direction: column;
  }
  .sidebar-head {
    padding: 16px;
    border-bottom: 1px solid var(--border);
    display: flex;
    align-items: center;
    justify-content: space-between;
    font-size: 14px;
    font-weight: 600;
  }
  .sidebar .new-btn {
    height: 30px;
    padding: 0 10px;
    font-size: 13px;
    border-radius: 8px;
  }
  .conv-list {
    flex: 1;
    overflow-y: auto;
    padding: 8px;
    display: flex;
    flex-direction: column;
    gap: 4px;
  }
  .conv-item {
    padding: 10px 12px;
    border-radius: 8px;
    font-size: 13px;
    color: var(--text);
    cursor: pointer;
    display: flex;
    align-items: center;
    gap: 6px;
  }
  .conv-title {
    flex: 1;
    min-width: 0;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }
  .conv-del {
    flex: none;
    width: 20px;
    height: 20px;
    padding: 0;
    border-radius: 6px;
    background: transparent;
    color: var(--muted);
    font-size: 15px;
    line-height: 1;
    opacity: 0;
    transition: opacity 0.15s, background 0.15s;
  }
  .conv-item:hover .conv-del,
  .conv-item.active .conv-del { opacity: 1; }
  .conv-del:hover:not(:disabled) { background: #fee2e2; color: #b91c1c; }
  .conv-item:hover { background: #eef2f8; }
  .conv-item.active {
    background: #e0e7ff;
    color: #3730a3;
    font-weight: 600;
  }
  .conv-empty {
    padding: 16px 12px;
    color: var(--muted);
    font-size: 13px;
    text-align: center;
  }
  .main {
    flex: 1;
    min-width: 0;
    display: flex;
    flex-direction: column;
  }
  header {
    padding: 18px 24px;
    border-bottom: 1px solid var(--border);
  }
  header h1 { margin: 0; font-size: 18px; }
  header p { margin: 4px 0 0; color: var(--muted); font-size: 13px; }
  .messages {
    flex: 1;
    overflow-y: auto;
    padding: 20px 24px;
    display: flex;
    flex-direction: column;
    gap: 14px;
  }
  .hint {
    margin: auto;
    text-align: center;
    color: var(--muted);
    font-size: 14px;
    line-height: 1.8;
    max-width: 520px;
  }
  .message { display: flex; }
  .message.user { justify-content: flex-end; }
  .message.assistant { align-items: flex-start; gap: 10px; }
  .avatar {
    width: 32px;
    height: 32px;
    border-radius: 50%;
    background: #e0e7ff;
    color: #3730a3;
    font-size: 12px;
    font-weight: 700;
    display: flex;
    align-items: center;
    justify-content: center;
    flex: none;
    margin-top: 2px;
  }
  .bubble {
    max-width: 82%;
    padding: 12px 16px;
    border-radius: 14px;
    font-size: 14px;
    line-height: 1.7;
    white-space: pre-wrap;
    word-break: break-word;
  }
  .message.user .bubble {
    background: var(--primary);
    color: #fff;
    border-bottom-right-radius: 4px;
  }
  .message.assistant .bubble {
    background: #f8fafc;
    border: 1px solid var(--border);
    border-bottom-left-radius: 4px;
  }
  .code-block {
    margin: 4px 0;
    padding: 10px 12px;
    background: #eceff3;
    border: 1px solid #d9dee6;
    border-radius: 10px;
    overflow-x: auto;
    white-space: pre;
    font-family: ui-monospace, SFMono-Regular, Consolas, "Courier New", monospace;
    font-size: 13px;
    line-height: 1.6;
    color: #111827;
  }
  .code-block code { font: inherit; }
  .inline-code {
    background: #eceff3;
    border: 1px solid #d9dee6;
    border-radius: 6px;
    padding: 1px 5px;
    margin: 0 2px;
    font-family: ui-monospace, SFMono-Regular, Consolas, "Courier New", monospace;
    font-size: 0.92em;
    color: #111827;
    white-space: pre-wrap;
    word-break: break-word;
  }
  .bubble.streaming::after {
    content: "▌";
    color: var(--primary);
    animation: blink 1s steps(1) infinite;
  }
  @keyframes blink {
    50% { opacity: 0; }
  }
  .bubble.error { background: #fef2f2; color: #b91c1c; }
  .composer {
    border-top: 1px solid var(--border);
    padding: 16px 24px;
    display: flex;
    gap: 12px;
    align-items: flex-end;
  }
  textarea {
    flex: 1;
    resize: none;
    min-height: 52px;
    max-height: 160px;
    padding: 12px 14px;
    border: 1px solid var(--border);
    border-radius: 12px;
    font: inherit;
    font-size: 14px;
    line-height: 1.5;
    outline: none;
    background: #fbfcfe;
  }
  textarea:focus { border-color: var(--primary); background: #fff; }
  button {
    border: none;
    background: var(--primary);
    color: #fff;
    font: inherit;
    font-size: 14px;
    font-weight: 600;
    padding: 0 22px;
    height: 52px;
    border-radius: 12px;
    cursor: pointer;
    transition: background 0.15s;
  }
  button:hover:not(:disabled) { background: var(--primary-hover); }
  button:disabled { opacity: 0.55; cursor: not-allowed; }
  @media (max-width: 600px) {
    body { padding: 0; }
    .app { height: 100vh; border-radius: 0; border: none; }
    .sidebar { display: none; }
    header, .messages, .composer { padding-left: 16px; padding-right: 16px; }
  }
</style>
</head>
<body>
<div class="app">
  <aside class="sidebar">
    <div class="sidebar-head">
      <span>对话记录</span>
      <button class="new-btn" id="newConv" type="button">+ 新建</button>
    </div>
    <div class="conv-list" id="convList"></div>
  </aside>
  <div class="main">
    <header>
      <h1>TinyCodeAgent</h1>
      <p>ReAct Agent · 支持代码检查工具</p>
    </header>
    <main class="messages" id="messages">
      <div class="hint" id="hint">
        输入问题开始对话。<br>
        例如：检查这段 Python 代码并给出修复建议：<br>
        def hello():::::<br>
        &nbsp;&nbsp;&nbsp;&nbsp;print("hi")
      </div>
    </main>
    <form class="composer" id="form">
      <textarea id="input" rows="1" placeholder="输入你的问题...（Enter 发送，Shift+Enter 换行）"></textarea>
      <button type="submit" id="send">发送</button>
    </form>
  </div>
</div>
<script>
  const form = document.getElementById('form');
  const input = document.getElementById('input');
  const sendBtn = document.getElementById('send');
  const messages = document.getElementById('messages');
  const convList = document.getElementById('convList');
  const newConvBtn = document.getElementById('newConv');
  const EMPTY_HINT = '<div class="hint">输入问题开始对话。<br>例如：检查这段 Python 代码并给出修复建议：<br>def hello():::::<br>&nbsp;&nbsp;&nbsp;&nbsp;print("hi")</div>';
  let busy = false;
  let currentId = null;

  input.addEventListener('keydown', (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      form.requestSubmit();
    }
  });

  input.addEventListener('input', () => {
    input.style.height = 'auto';
    input.style.height = Math.min(input.scrollHeight, 160) + 'px';
  });

  function appendText(parent, text) {
    if (text) parent.appendChild(document.createTextNode(text));
  }

  function appendInline(parent, code) {
    const el = document.createElement('code');
    el.className = 'inline-code';
    el.textContent = code;
    parent.appendChild(el);
  }

  // 普通文本中的单反引号行内代码
  function appendRichText(parent, text) {
    if (!text) return;
    const pattern = /`([^`\n]+)`/g;
    let last = 0;
    let match;
    while ((match = pattern.exec(text)) !== null) {
      appendText(parent, text.slice(last, match.index));
      appendInline(parent, match[1]);
      last = pattern.lastIndex;
    }
    appendText(parent, text.slice(last));
  }

  function appendCode(parent, code) {
    const pre = document.createElement('pre');
    pre.className = 'code-block';
    const codeEl = document.createElement('code');
    codeEl.textContent = code.replace(/\n$/, '');
    pre.appendChild(codeEl);
    parent.appendChild(pre);
  }

  // 把 ``` 代码块渲染成浅灰气泡, 而不是显示三引号
  function renderContent(bubble, text) {
    bubble.textContent = '';
    const pattern = /```[^\n]*\n([\s\S]*?)(```|$)/g;
    let last = 0;
    let match;
    let hasCode = false;
    while ((match = pattern.exec(text)) !== null) {
      let before = text.slice(last, match.index);
      if (hasCode) before = before.replace(/^\n+/, '');
      before = before.replace(/\n+$/, '');
      appendRichText(bubble, before);
      appendCode(bubble, match[1]);
      hasCode = true;
      last = pattern.lastIndex;
      if (!match[2]) break;
    }
    let after = text.slice(last);
    if (hasCode) after = after.replace(/^\n+/, '');
    appendRichText(bubble, after);
  }

  function addMessage(role, text) {
    const hintEl = messages.querySelector('.hint');
    if (hintEl) hintEl.remove();
    const wrap = document.createElement('div');
    wrap.className = 'message ' + role;
    if (role === 'assistant') {
      const avatar = document.createElement('div');
      avatar.className = 'avatar';
      avatar.textContent = 'AI';
      wrap.appendChild(avatar);
    }
    const bubble = document.createElement('div');
    bubble.className = 'bubble';
    bubble.textContent = text;
    wrap.appendChild(bubble);
    messages.appendChild(wrap);
    messages.scrollTop = messages.scrollHeight;
    return bubble;
  }

  function renderConversations(items) {
    convList.innerHTML = '';
    if (!items.length) {
      const empty = document.createElement('div');
      empty.className = 'conv-empty';
      empty.textContent = '暂无对话';
      convList.appendChild(empty);
      return;
    }
    items.forEach((item) => {
      const el = document.createElement('div');
      el.className = 'conv-item' + (item.id === currentId ? ' active' : '');
      el.title = item.title || '新对话';

      const title = document.createElement('span');
      title.className = 'conv-title';
      title.textContent = item.title || '新对话';
      el.appendChild(title);

      const delBtn = document.createElement('button');
      delBtn.type = 'button';
      delBtn.className = 'conv-del';
      delBtn.textContent = '×';
      delBtn.title = '删除对话';
      delBtn.addEventListener('click', (e) => {
        e.stopPropagation();
        deleteConversation(item.id);
      });
      el.appendChild(delBtn);

      el.addEventListener('click', () => selectConversation(item.id));
      convList.appendChild(el);
    });
  }

  async function refreshConversations() {
    try {
      const res = await fetch('/api/conversations');
      if (res.ok) renderConversations(await res.json());
    } catch (_) {}
  }

  async function createConversation() {
    const res = await fetch('/api/conversations', { method: 'POST' });
    if (!res.ok) throw new Error('创建对话失败');
    const conv = await res.json();
    currentId = conv.id;
    messages.innerHTML = EMPTY_HINT;
    await refreshConversations();
    return conv;
  }

  async function selectConversation(id) {
    if (busy) return;
    try {
      const res = await fetch('/api/conversations/' + encodeURIComponent(id));
      if (!res.ok) return;
      const conv = await res.json();
      currentId = conv.id;
      messages.innerHTML = '';
      conv.messages.forEach((msg) => {
        if (msg.role === 'user') {
          addMessage('user', msg.content);
        } else {
          const bubble = addMessage('assistant', '');
          renderContent(bubble, msg.content);
        }
      });
      if (!conv.messages.length) messages.innerHTML = EMPTY_HINT;
      await refreshConversations();
      messages.scrollTop = messages.scrollHeight;
    } catch (_) {}
  }

  async function deleteConversation(id) {
    if (busy) return;
    if (!confirm('确定删除该对话记录吗？')) return;
    try {
      const res = await fetch('/api/conversations/' + encodeURIComponent(id), { method: 'DELETE' });
      if (!res.ok) return;
      if (id === currentId) {
        currentId = null;
        messages.innerHTML = EMPTY_HINT;
        const listRes = await fetch('/api/conversations');
        const items = listRes.ok ? await listRes.json() : [];
        if (items.length) {
          await selectConversation(items[0].id);
        } else {
          await createConversation();
        }
      } else {
        await refreshConversations();
      }
    } catch (_) {}
  }

  newConvBtn.addEventListener('click', async () => {
    if (busy) return;
    try {
      await createConversation();
      input.focus();
    } catch (err) {
      console.error(err);
    }
  });

  async function init() {
    let items = [];
    try {
      const res = await fetch('/api/conversations');
      items = res.ok ? await res.json() : [];
    } catch (_) {}
    if (items.length) {
      await selectConversation(items[0].id);
    } else {
      try {
        await createConversation();
      } catch (_) {
        messages.innerHTML = EMPTY_HINT;
      }
    }
  }

  init();

  form.addEventListener('submit', async (e) => {
    e.preventDefault();
    const question = input.value.trim();
    if (!question || busy) return;

    busy = true;
    sendBtn.disabled = true;
    input.value = '';
    input.style.height = 'auto';

    if (!currentId) {
      try { await createConversation(); } catch (_) {}
    }

    addMessage('user', question);
    const reply = addMessage('assistant', '思考中...');
    reply.classList.add('streaming');

    try {
      const res = await fetch('/api/chat/stream', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ question, conversation_id: currentId })
      });
      if (!res.ok) {
        let detail = '请求失败';
        try {
          const data = await res.json();
          detail = data.detail || detail;
        } catch (_) {}
        throw new Error(detail);
      }
      if (!res.body) {
        throw new Error('当前浏览器不支持流式响应');
      }

      const convId = res.headers.get('X-Conversation-Id');
      if (convId) currentId = convId;

      const reader = res.body.getReader();
      const decoder = new TextDecoder('utf-8');
      let answer = '';
      let started = false;

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        const chunk = decoder.decode(value, { stream: true });
        if (!chunk) continue;
        if (!started) {
          reply.textContent = '';
          started = true;
        }
        answer += chunk;
        renderContent(reply, answer);
        messages.scrollTop = messages.scrollHeight;
      }

      const tail = decoder.decode();
      if (tail) {
        answer += tail;
        renderContent(reply, answer);
      }
      if (!started) {
        reply.textContent = '（没有返回内容）';
      }
    } catch (err) {
      reply.textContent = '出错了：' + err.message;
      reply.classList.add('error');
    } finally {
      reply.classList.remove('streaming');
      busy = false;
      sendBtn.disabled = false;
      input.focus();
      messages.scrollTop = messages.scrollHeight;
      refreshConversations();
    }
  });
</script>
</body>
</html>
"""


if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8000)
