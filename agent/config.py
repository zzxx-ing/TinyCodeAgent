from dataclasses import dataclass
from typing import Dict, Any, Optional
import os

from dotenv import load_dotenv, find_dotenv

load_dotenv(find_dotenv())

@dataclass
class AgentConfig:
    """Agent主配置"""
    # LLM配置
    model_name: str = "deepseek-chat"
    temperature: float = 0.1
    max_tokens: int = 4000000
    
    # API配置
    openai_api_key: Optional[str] = None
    openai_base_url: Optional[str] = None
    
    # 系统配置
    max_iterations: int = 10
    timeout: int = 300
    enable_logging: bool = True
    log_level: str = "INFO"
    
    def __post_init__(self):
        """初始化后处理"""
        # 从环境变量加载API密钥
        if not self.openai_api_key:
            self.openai_api_key = os.getenv("DEEPSEEK_API_KEY") or os.getenv("OPENAI_API_KEY") or None
        
        if self.openai_base_url is None:
            self.openai_base_url = os.getenv("DEEPSEEK_BASE_URL") or "https://api.deepseek.com"