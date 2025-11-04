from __future__ import annotations
import os
from typing import Optional, Dict, Any

# 引用你的原脚本入口；脚本本身不用改
from app.services.decision.providers.company_research_decision_hybrid import run_pipeline

def _default_example_paths() -> tuple[str, str]:
    """默认示例文件路径，可用环境变量覆盖。"""
    docx = os.environ.get("HYBRID_DEMO_DOCX", os.path.join("examples", "科沃斯公司深度分析报告.docx"))
    xlsx = os.environ.get("HYBRID_DEMO_XLSX", os.path.join("examples", "Amazon_US_评论_情感结果_5cls.xlsx"))
    return docx, xlsx

class HybridOfflineProvider:
    """把单文件离线管线封成可调用的 Provider。"""
    slug = "hybrid_offline"

    def run(
        self,
        company: str,
        research_path: Optional[str] = None,
        sentiment_path: Optional[str] = None,
        sentiment_col: Optional[str] = None,
        tokens: Optional[Dict[str, int]] = None,
    ) -> Dict[str, Any]:
        # 未传文件时，使用 examples 的默认示例
        if not research_path or not os.path.exists(research_path):
            research_path, _ = _default_example_paths()
        if not sentiment_path or not os.path.exists(sentiment_path):
            _, sentiment_path = _default_example_paths()

        kw = dict(
            company=company,
            mode="local",             # 强制离线模式
            mock_text=research_path,  # 研究文档路径
            sentiment=sentiment_path, # 情感结果路径
            sentiment_col=sentiment_col,
            full_read=True,
        )
        # 可选透传 token/字数预算（如果你的脚本支持）
        if tokens:
            if "bullet" in tokens:       kw["bullet_tokens"]  = int(tokens["bullet"])
            if "deep" in tokens:         kw["deep_tokens"]    = int(tokens["deep"])
            if "action" in tokens:       kw["action_tokens"]  = int(tokens["action"])
            if "action_words" in tokens: kw["action_words"]   = int(tokens["action_words"])

        return run_pipeline(**kw)
