#!/usr/bin/env python
# -*- coding: utf-8 -*-

'''
@File    :   aihubmix_embedding.py
@Time    :   2025/01/27 10:00:00
@Author  :   codemilestones
@Version :   1.0
@Desc    :   AIHubMix Embedding implementation for LangChain
'''

from typing import List, Optional
from langchain_core.embeddings import Embeddings
from openai import OpenAI
import logging
import os

from dotenv import load_dotenv, find_dotenv

load_dotenv(find_dotenv())

logger = logging.getLogger(__name__)


class AIHubMixEmbedding(Embeddings):
    """
    OpenAI 兼容接口的 Embedding 实现, 可通过环境变量配置任意服务商
    """
    
    def __init__(
        self,
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
        model: Optional[str] = None,
        max_retries: int = 3,
        timeout: Optional[float] = None,
        **kwargs
    ):
        """
        Initialize Embedding client

        Args:
            api_key: Embedding 服务的 API key, 默认读 EMBEDDING_API_KEY / OPENAI_API_KEY
            base_url: 服务地址, 默认读 EMBEDDING_BASE_URL
            model: Embedding 模型名, 默认读 EMBEDDING_MODEL
            max_retries: Maximum number of retries for failed requests
            timeout: Request timeout in seconds
            **kwargs: Additional parameters
        """
        super().__init__(**kwargs)
        self.api_key = api_key or os.getenv("EMBEDDING_API_KEY") or os.getenv("OPENAI_API_KEY")
        self.base_url = base_url or os.getenv("EMBEDDING_BASE_URL") or "https://api.openai.com/v1"
        self.model = model or os.getenv("EMBEDDING_MODEL") or "text-embedding-3-small"
        self.max_retries = max_retries
        self.timeout = timeout

        if not self.api_key:
            raise RuntimeError("未找到 Embedding API Key，请先设置环境变量 EMBEDDING_API_KEY")

        # Initialize OpenAI client with the configured endpoint
        self.client = OpenAI(
            api_key=self.api_key,
            base_url=self.base_url,
            max_retries=self.max_retries,
            timeout=self.timeout
        )
    
    def embed_documents(self, texts: List[str]) -> List[List[float]]:
        """
        Embed a list of documents
        
        Args:
            texts: List of texts to embed
            
        Returns:
            List of embedding vectors
        """
        try:
            # Clean texts by replacing newlines with spaces
            cleaned_texts = [text.replace("\n", " ") for text in texts]
            
            # Call AIHubMix embedding API
            response = self.client.embeddings.create(
                input=cleaned_texts,
                model=self.model
            )
            
            # Extract embeddings from response
            embeddings = [data.embedding for data in response.data]
            
            logger.info(f"Successfully embedded {len(texts)} documents")
            return embeddings
            
        except Exception as e:
            logger.error(f"Failed to embed documents: {str(e)}")
            raise RuntimeError(f"Failed to embed documents: {str(e)}")
    
    def embed_query(self, text: str) -> List[float]:
        """
        Embed a single query text
        
        Args:
            text: Text to embed
            
        Returns:
            Embedding vector
        """
        try:
            # Clean text by replacing newlines with spaces
            cleaned_text = text.replace("\n", " ")
            
            # Call AIHubMix embedding API
            response = self.client.embeddings.create(
                input=[cleaned_text],
                model=self.model
            )
            
            # Extract embedding from response
            embedding = response.data[0].embedding
            
            logger.debug(f"Successfully embedded query: {text[:50]}...")
            return embedding
            
        except Exception as e:
            logger.error(f"Failed to embed query: {str(e)}")
            raise RuntimeError(f"Failed to embed query: {str(e)}")
    
    async def aembed_documents(self, texts: List[str]) -> List[List[float]]:
        """
        Async version of embed_documents
        
        Args:
            texts: List of texts to embed
            
        Returns:
            List of embedding vectors
        """
        # For now, use sync version. Could implement true async later
        return self.embed_documents(texts)
    
    async def aembed_query(self, text: str) -> List[float]:
        """
        Async version of embed_query
        
        Args:
            text: Text to embed
            
        Returns:
            Embedding vector
        """
        # For now, use sync version. Could implement true async later
        return self.embed_query(text)
    
    @property
    def dimension(self) -> int:
        """
        Get the dimension of the embedding vectors

        Returns:
            Dimension of embedding vectors
        """
        env_dim = os.getenv("EMBEDDING_DIM")
        if env_dim:
            return int(env_dim)
        model = self.model.lower()
        if "3-large" in model:
            return 3072
        if "bge-m3" in model or "bge-large" in model:
            return 1024
        # text-embedding-3-small / ada-002 等默认 1536 维
        return 1536