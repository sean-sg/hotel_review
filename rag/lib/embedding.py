"""
Embedding 客户端封装
使用 DashScope 原生 SDK（TextEmbedding），性能优于 OpenAI 兼容接口
模型：config.EMBED_MODEL（默认 Qwen/Qwen3-Embedding-8B）
"""
import dashscope
from dashscope import TextEmbedding
from . import config


class EmbeddingClient:
    """文本向量化客户端（DashScope 原生 SDK）"""

    def __init__(
        self,
        api_key: str | None = None,
        model:   str = config.EMBED_MODEL,
    ):
        self.api_key = api_key or config.DASHSCOPE_API_KEY
        self.model   = model

        if not self.api_key:
            raise EnvironmentError(
                "缺少环境变量 DASHSCOPE_API_KEY。\n"
                "请在 hotel-review/.env.local 中添加：\n"
                "  DASHSCOPE_API_KEY=<your_key>"
            )

        dashscope.api_key = self.api_key

    def embed_batch(self, texts: list[str]) -> list[list[float]]:
        """批量生成 embedding，texts 长度不得超过 config.EMBED_BATCH"""
        if not texts:
            return []

        response = TextEmbedding.call(
            model=self.model,
            input=texts,
            dimension=config.EMBED_DIM,
        )

        if response.status_code != 200:
            raise RuntimeError(f"Embedding 调用失败: {response.message}")

        # 按 text_index 排序，确保顺序与输入一致
        embeddings = sorted(
            response.output["embeddings"],
            key=lambda x: x["text_index"],
        )
        return [e["embedding"] for e in embeddings]

    def embed_single(self, text: str) -> list[float]:
        """单条文本的 embedding 便捷方法"""
        return self.embed_batch([text])[0]

    def embed_all(
        self,
        texts:      list[str],
        batch_size: int = config.EMBED_BATCH,
    ) -> list[list[float]]:
        """自动分批处理任意长度的文本列表"""
        results = []
        for i in range(0, len(texts), batch_size):
            results.extend(self.embed_batch(texts[i : i + batch_size]))
        return results
