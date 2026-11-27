#!/usr/bin/env python
# -*- coding: utf-8 -*-

'''
@File    :   agent_llm.py
@Time    :   2025/06/24 10:00:00
@Author  :   codemilestones
@Version :   1.0
@Desc    :   Agent LLM (DeepSeek)
'''

import os

from dotenv import load_dotenv, find_dotenv

load_dotenv(find_dotenv())

DEEPSEEK_BASE_URL = os.getenv("DEEPSEEK_BASE_URL") or "https://api.deepseek.com"
DEEPSEEK_MODEL = os.getenv("DEEPSEEK_MODEL") or "deepseek-chat"


class AgentLLM:
    def __init__(self, path: str = '', model: str = None) -> None:
        self.model = model or DEEPSEEK_MODEL

    def chat(self, prompt: str, history: list[dict], meta_instruction: str) -> tuple[str, list[dict]]:
        ai_response = "".join(self.chat_stream(prompt, history, meta_instruction))

        new_history = history.copy()
        new_history.append({"role": "user", "content": prompt})
        new_history.append({"role": "assistant", "content": ai_response})

        return ai_response, new_history

    def chat_stream(self, prompt: str, history: list[dict], meta_instruction: str):
        from openai import OpenAI

        api_key = os.getenv("DEEPSEEK_API_KEY") or os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise RuntimeError("未找到 DeepSeek API Key，请先设置环境变量 DEEPSEEK_API_KEY")

        client = OpenAI(
            api_key=api_key,
            base_url=DEEPSEEK_BASE_URL
        )

        messages = []
        if meta_instruction:
            messages.append({"role": "system", "content": meta_instruction})
        for entry in history:
            messages.append(entry)
        messages.append({"role": "user", "content": prompt})

        response = client.chat.completions.create(
            model=self.model,
            messages=messages,
            temperature=0.1,
            stream=True
        )

        for chunk in response:
            if chunk.choices and chunk.choices[0].delta.content:
                yield chunk.choices[0].delta.content
