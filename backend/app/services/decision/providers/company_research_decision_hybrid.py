# -*- coding: utf-8 -*-
"""
公司研究 → (覆盖全文/可选百分比分块) 证据要点 → 原文片段 → DeepAnalysis(JSON, 含 forward_hypotheses 预测依据链)
→ 情感融合 → 8维打分 → 决策 + 行动建议（三段式：Market 段落 / Competitor 段落 / Actions 要点）
Python 3.9 兼容
"""

import json
import argparse
import requests
import pandas as pd
import os
import re
from typing import Tuple, Dict, Any, List, Optional

# 可选：DOCX 支持
try:
    from docx import Document  # pip install python-docx
except Exception:
    Document = None

# 可选：Gemini SDK
try:
    import google.generativeai as genai  # pip install google-generativeai
    from google.generativeai.errors import APIError
except Exception:
    genai = None
    APIError = Exception


# =============================
# ---------- I/O 层 -----------
# =============================

def load_research_text(file_path: Optional[str]) -> Optional[str]:
    if not file_path or not os.path.exists(file_path):
        print("警告：研究文本路径 {} 无效或未提供。".format(file_path)); return None
    fp = file_path.lower()
    try:
        if fp.endswith('.docx'):
            if not Document:
                print("警告：未安装 python-docx，无法读取 DOCX。"); return None
            doc = Document(file_path)
            text = '\n'.join([p.text for p in doc.paragraphs])
            print("成功加载 DOCX: {} ({} 字符)".format(file_path, len(text))); return text
        elif fp.endswith(('.txt', '.text', '.md')):
            with open(file_path, 'r', encoding='utf-8') as f:
                text = f.read()
            print("成功加载文本: {} ({} 字符)".format(file_path, len(text))); return text
        else:
            print("错误：不支持的研究文本类型 {}。".format(file_path)); return None
    except Exception as e:
        print("读取研究文本失败: {}".format(e)); return None


def load_sentiment_data(file_path: Optional[str],
                        sentiment_col: Optional[str]) -> Optional[pd.DataFrame]:
    if not file_path or not os.path.exists(file_path):
        print("提示：未提供情感数据文件，User Voice 将使用默认分值。"); return None
    try:
        if file_path.lower().endswith('.xlsx'):
            df = pd.read_excel(file_path)
        elif file_path.lower().endswith('.csv'):
            df = pd.read_csv(file_path)
        else:
            print("错误：不支持的情感文件类型 {}。".format(file_path)); return None
    except Exception as e:
        print("读取情感文件失败: {}".format(e)); return None

    if sentiment_col and sentiment_col in df.columns:
        df.attrs['sentiment_col'] = sentiment_col
        print("成功加载情感文件，使用指定列: {}".format(sentiment_col)); return df

    candidates = [c for c in df.columns
                  if ('sentiment' in c.lower()) or ('score' in c.lower()) or ('情感' in c) or ('分数' in c)]
    if candidates:
        auto_col = candidates[0]; df.attrs['sentiment_col'] = auto_col
        print("成功加载情感文件，自动识别列: {}".format(auto_col)); return df
    print("警告：无法识别情感分数列，将使用默认分值。"); return None


# =============================
# ------- 切块策略 -------------
# =============================

def chunk_text_full(text: str) -> List[Dict[str, Any]]:
    """覆盖全文：整篇作为 1 个块。"""
    return [{"chunk_id": 0, "start": 0, "end": len(text), "text": text}]

def auto_chunk_params_by_percent(text_len: int,
                                 window_pct: float = 0.18,
                                 overlap_pct: float = 0.15,
                                 min_window: int = 2000,
                                 max_window: int = 12000) -> Tuple[int, int]:
    window = int(max(min_window, min(max_window, text_len * window_pct)))
    stride = max(1, int(window * (1.0 - overlap_pct)))
    if window >= text_len:
        window = text_len; stride = text_len
    return window, stride

def chunk_text_percent(text: str,
                       window_pct: float = 0.18,
                       overlap_pct: float = 0.15,
                       min_window: int = 2000,
                       max_window: int = 12000,
                       max_chunks: int = 30) -> List[Dict[str, Any]]:
    n = len(text)
    window, stride = auto_chunk_params_by_percent(
        n, window_pct=window_pct, overlap_pct=overlap_pct,
        min_window=min_window, max_window=max_window
    )
    chunks, i, cid = [], 0, 0
    while i < n and len(chunks) < max_chunks:
        start = i
        end = min(i + window, n)
        chunks.append({"chunk_id": cid, "start": start, "end": end, "text": text[start:end]})
        cid += 1
        if end == n: break
        i += stride
    if not chunks:
        chunks = [{"chunk_id": 0, "start": 0, "end": n, "text": text}]
    return chunks


# =============================
# --------- LLM 调用 ----------
# =============================

def llm_generate_ollama(ollama_url: str, model: str, prompt: str,
                        temperature: float = 0.2, top_p: float = 0.9,
                        num_predict: int = 1024, timeout: int = 180,
                        expect_json: bool = False) -> str:
    payload = {
        "model": model, "prompt": prompt, "stream": False,
        "options": {"temperature": float(temperature),
                    "top_p": float(top_p),
                    "num_predict": int(num_predict)}
    }
    if expect_json:
        payload["format"] = "json"
    r = requests.post(ollama_url.rstrip('/') + "/api/generate", json=payload, timeout=timeout)
    r.raise_for_status()
    return (r.json() or {}).get("response", "").strip()

def llm_generate_gemini(model_name: str, prompt: str,
                        temperature: float = 0.2, top_p: float = 0.9,
                        max_tokens: int = 1024, timeout: int = 180,
                        expect_json: bool = False) -> str:
    if not genai:
        raise RuntimeError("未安装 google-generativeai。")
    model = genai.GenerativeModel(model_name)
    cfg = genai.types.GenerationConfig(temperature=float(temperature),
                                       top_p=float(top_p),
                                       max_output_tokens=int(max_tokens))
    resp = model.generate_content(prompt, generation_config=cfg)
    return (resp.text or "").strip()


# =============================
# --- 证据要点 & 原文片段 -----
# =============================

def extract_bullets_via_llm(chunks: List[Dict[str, Any]], company: str,
                            mode: str, ollama_url: str, llm_model: str,
                            gemini_model: str,
                            bullet_tokens: int = 700) -> List[Dict[str, Any]]:
    """
    返回: [{"bullet":"...", "chunk_id": 3, "keywords": ["词1","词2"]}, ...]
    """
    bullets: List[Dict[str, Any]] = []
    for c in chunks:
        prompt = (
            "你是研究助理。请从下面材料中提取与 {company} 相关的“可核验要点”，"
            "每条<=25字，保留关键名词/数值/对手/时间/地区。严格输出 JSON 数组，"
            "元素形如 {{\"bullet\":\"...\", \"chunk_id\": %d, \"keywords\":[\"词1\",\"词2\"]}}。\n\n"
            "【材料片段#{cid}】\n{txt}"
        ).format(company=company, cid=c["chunk_id"], txt=c["text"])
        try:
            if mode == "local":
                raw = llm_generate_ollama(ollama_url, llm_model, prompt,
                                          temperature=0.15, num_predict=bullet_tokens)
            else:
                raw = llm_generate_gemini(gemini_model, prompt,
                                          temperature=0.15, max_tokens=bullet_tokens)
            arr = json.loads(raw)
            for item in arr:
                if isinstance(item, dict) and "bullet" in item:
                    item.setdefault("chunk_id", c["chunk_id"])
                    item.setdefault("keywords", [])
                    bullets.append(item)
        except Exception:
            pass

    # 去重
    out, seen = [], set()
    for b in bullets:
        k = (b.get("bullet", ""), b.get("chunk_id", -1))
        if k not in seen:
            out.append(b); seen.add(k)
    return out

def expand_bullet_to_snippet(bullet: Dict[str, Any], chunk: Dict[str, Any],
                             radius: int = 420) -> Dict[str, Any]:
    text = chunk["text"]
    pos = -1
    keys = bullet.get("keywords") or []
    for kw in keys:
        if not kw: continue
        idx = text.find(str(kw))
        if idx >= 0:
            pos = idx; break
    if pos < 0:
        pattern = bullet["bullet"][:4] if len(bullet["bullet"]) >= 4 else bullet["bullet"]
        pos = text.find(pattern)
    if pos < 0:
        pos = len(text) // 2

    start = max(0, pos - radius)
    end = min(len(text), pos + radius)
    snippet = text[start:end]
    return {
        "evidence_id": "C{cid}-{s}-{e}".format(cid=chunk["chunk_id"], s=chunk["start"] + start, e=chunk["start"] + end),
        "chunk_id": chunk["chunk_id"],
        "offset_in_chunk": [start, end],
        "global_offset": [chunk["start"] + start, chunk["start"] + end],
        "snippet": snippet.strip(),
        "bullet": bullet.get("bullet", "")
    }

def build_evidence_index(text: str, bullets: List[Dict[str, Any]], chunks: List[Dict[str, Any]],
                         snippet_radius: int = 420, max_evidence: int = 240) -> List[Dict[str, Any]]:
    cmap = {c["chunk_id"]: c for c in chunks}
    evidences: List[Dict[str, Any]] = []
    for b in bullets[:max_evidence]:
        ch = cmap.get(b.get("chunk_id"))
        if not ch: continue
        evidences.append(expand_bullet_to_snippet(b, ch, radius=snippet_radius))
    return evidences


# =============================
# -------- Deep Analysis -------
# =============================

def build_deep_prompt_from_evidence(company: str, research_preview: str,
                                    bullets: List[Dict[str, Any]],
                                    evidences: List[Dict[str, Any]],
                                    json_schema: Dict[str, Any]) -> str:
    rules = """
【输出规则（务必遵守）】
- 只输出一个 JSON 对象，键必须与 JSON Schema 完全一致。
- 结论必须来自下列“证据要点”和“原文片段”；严禁编造。
- 对于“回溯性事实字段”，若找不到支撑，请写 "N/A"（用于抗幻觉）。
- 对于“前瞻性判断/建议”，不得写 "N/A"；必须写入 forward_hypotheses 数组：
  - 写明 hypothesis（判断/建议的陈述）；
  - 写明 basis_of_prediction（可验证依据链：历史类比/领先指标/政策节律/技术成熟度/试点等）；
  - 写明 assumptions（成立前提）；
  - 写明 validation_plan（metrics+measurement_spec+pilot+stopping_rule）；
  - 写明 confidence（0~1）；
  - 尽量填写 evidence_ids（来自下方原文片段 evidences 的 evidence_id）；若无直接证据，需在 basis_of_prediction 中明确“需补采的数据与口径”，不得留空。
- competitive_insights / market_trends / tech_progress：有证据则必须提取；无证据可写 "N/A"。
- 请在 JSON 的 "citations" 字段中，为关键回溯性字段提供 evidence_id 列表映射。
- 禁止使用 Markdown 语法与占位符以外的无信息短语。
"""
    return (
        rules +
        "\n【公司】" + company +
        "\n\n【证据要点（精简）】\n" + json.dumps(bullets, ensure_ascii=False, indent=2) +
        "\n\n【原文片段（可追溯）】\n" + json.dumps(
            [{"evidence_id": e["evidence_id"], "snippet": e["snippet"]} for e in evidences],
            ensure_ascii=False, indent=2
        ) +
        "\n\n【研究摘要预览】\n" + research_preview[:5000] +
        "\n\n【JSON Schema】\n" + json.dumps(json_schema, ensure_ascii=False, indent=2)
    )

def _extract_json_block(text: str) -> Dict[str, Any]:
    m = re.search(r"```json\s*(\{.*\})\s*```", text or "", re.DOTALL)
    json_str = m.group(1) if m else (text or "")
    return json.loads(json_str)

def validate_and_backfill(deep: Dict[str, Any]) -> Dict[str, Any]:
    # 必填回溯性字段：允许 N/A 作为抗幻觉占位
    required_top = [
        "impact_scope","user_pain_level","impact_frequency","urgency_score",
        "estimated_timeline","business_value","competitive_advantage",
        "strategic_alignment","requirement_priority","core_problem_area",
        "major_financial_trend","key_strategic_recommendation"
    ]
    for k in required_top:
        if k not in deep or deep[k] in (None, "", []):
            deep[k] = "N/A" if k != "urgency_score" else 0.5

    # 结构块默认
    for block in ["competitive_insights","market_trends","tech_progress"]:
        if block not in deep or not isinstance(deep.get(block), dict):
            deep[block] = {}
    deep["competitive_insights"].setdefault("top_rivals", [])
    deep["competitive_insights"].setdefault("our_differentiation", [])
    deep["competitive_insights"].setdefault("pressure_level", "medium")
    deep["market_trends"].setdefault("current_state", "N/A")
    deep["market_trends"].setdefault("next_6_12_months", "N/A")
    deep["market_trends"].setdefault("leading_indicators", [])
    deep["tech_progress"].setdefault("recent_breakthroughs", "N/A")
    deep["tech_progress"].setdefault("readiness_level", "pilot")
    deep["tech_progress"].setdefault("implications", "N/A")

    # forward_hypotheses：前瞻性判断不得用 N/A，占位为空数组
    if "forward_hypotheses" not in deep or not isinstance(deep.get("forward_hypotheses"), list):
        deep["forward_hypotheses"] = []

    # 其他
    if "additional_findings" not in deep or not deep.get("additional_findings"):
        deep["additional_findings"] = ["N/A"]

    if "citations" not in deep or not isinstance(deep.get("citations"), dict):
        deep["citations"] = {}
    return deep

def deep_analysis_from_evidence(company: str, research_text: str,
                                bullets: List[Dict[str, Any]], evidences: List[Dict[str, Any]],
                                mode: str, ollama_url: str, llm_model: str, gemini_model: str,
                                tokens: int = 1800) -> Dict[str, Any]:

    json_schema = {
        "impact_scope": "company|product|ecosystem",
        "user_pain_level": "minor_inconvenience|major_friction|critical_existential",
        "impact_frequency": "one_off|occasional|always",
        "urgency_score": "0.0-1.0",
        "estimated_timeline": "immediate|weeks|months|quarters",
        "business_value": "cost_saving|compliance|revenue|competitive_edge",
        "competitive_advantage": "parity|differentiator|disruptor",
        "strategic_alignment": "core|supportive|peripheral",
        "requirement_priority": "must_have|should_have|nice_to_have",
        "core_problem_area": "20字内",
        "major_financial_trend": "20字内",
        "key_strategic_recommendation": "50字内",
        "competitive_insights": {
            "top_rivals": "列表，每项含 name/positioning/price_band/strengths/weaknesses/recent_moves",
            "our_differentiation": "3-5条",
            "pressure_level": "low|medium|high"
        },
        "market_trends": {
            "current_state": "行业现状",
            "next_6_12_months": "未来6-12个月趋势",
            "leading_indicators": "3-5个先行指标"
        },
        "tech_progress": {
            "recent_breakthroughs": "最近可用进展",
            "readiness_level": "research|pilot|production",
            "implications": "对本公司的落地与投入产出判断"
        },
        "forward_hypotheses": [
            {
                "hypothesis": "面向未来的判断或建议（不得写 N/A）",
                "basis_of_prediction": ["历史类比/领先指标/政策节律/技术成熟度/试点/对标基线等，缺口处需写清需要补采的指标与口径"],
                "assumptions": ["成立所依赖的外生/内生前提"],
                "evidence_ids": ["C0-123-456"],
                "confidence": 0.6,
                "validation_plan": {
                    "metrics": ["指标A","指标B"],
                    "measurement_spec": "口径与采样频率说明",
                    "pilot": "试点范围/样本量/里程碑",
                    "stopping_rule": "熔断/回滚的规则"
                },
                "scenario_bounds": {"best_case":"...", "base_case":"...", "downside":"..."}
            }
        ],
        "additional_findings": ["3-8条其他重要洞察（财务/渠道/组织/合规/供应链等）"],
        "citations": "键到 evidence_id 列表的映射"
    }

    prompt = build_deep_prompt_from_evidence(
        company, research_text[:5000], bullets, evidences, json_schema
    )

    try:
        if mode == "local":
            text = llm_generate_ollama(ollama_url, llm_model, prompt,
                                       temperature=0.18, num_predict=tokens, expect_json=True)
        else:
            text = llm_generate_gemini(gemini_model, prompt,
                                       temperature=0.18, max_tokens=tokens)
        data = _extract_json_block(text)
        print("LLM 结构化分析成功。")
    except Exception as e:
        print("Deep Analysis 生成失败：{}，回退 Mock（含 forward_hypotheses 示例）。".format(e))
        data = {
            "impact_scope": "ecosystem",
            "user_pain_level": "major_friction",
            "impact_frequency": "occasional",
            "urgency_score": 0.7,
            "estimated_timeline": "months",
            "business_value": "competitive_edge",
            "competitive_advantage": "differentiator",
            "strategic_alignment": "core",
            "requirement_priority": "must_have",
            "core_problem_area": "全球化拓展与技术融合落地",
            "major_financial_trend": "毛利承压与费用优化并行",
            "key_strategic_recommendation": "以北美重点渠道推进旗舰型号+方案包，并与关键供应链共研降本模块。",
            "competitive_insights": {
                "top_rivals": [], "our_differentiation": ["渠道深耕","整机+方案"], "pressure_level": "medium"
            },
            "market_trends": {
                "current_state": "价格带分层、渠道分化、促销常态化",
                "next_6_12_months": "北美补库、欧盟能效标准提升、服务与订阅兴起",
                "leading_indicators": ["同品类零售份额","渠道库存周转","客单价","返修率","广告转化率"]
            },
            "tech_progress": {
                "recent_breakthroughs": "多模态导航、低成本高性能传感、轻量大模型本地推理",
                "readiness_level": "pilot",
                "implications": "以模块化方式先行导入高性价比传感并做A/B，逐步上线边缘多模态。"
            },
            "forward_hypotheses": [
                {
                    "hypothesis": "北美高端价位带在Q4存在结构性修复机会",
                    "basis_of_prediction": [
                        "历史：近两年Q4补库周期在黑五/圣诞前后集中",
                        "领先指标：站外搜索与类目点击回升",
                        "需补采：≥499美元价位带的周度份额与渠道库存口径"
                    ],
                    "assumptions": ["美元利率不显著上行","竞品不发动极端价格战"],
                    "evidence_ids": [],
                    "confidence": 0.62,
                    "validation_plan": {
                        "metrics": ["同品类周度零售份额","客单价","库存周转天数"],
                        "measurement_spec": "北美Top3渠道；≥499美元；周度",
                        "pilot": "渠道A/B做促销强度+10%的A/B，样本≥N",
                        "stopping_rule": "连续2周不达阈值即回滚"
                    },
                    "scenario_bounds": {"best_case":"份额+1.8pp","base_case":"份额+0.8pp","downside":"份额不变"}
                }
            ],
            "additional_findings": ["N/A"],
            "citations": {}
        }

    return validate_and_backfill(data)


# =============================
# --------- 打分 & 权重 --------
# =============================

def map_llm_output_to_numeric_score(deep: Dict[str, Any]) -> Dict[str, float]:
    mapping = {
        "impact_scope": {"company": 60, "product": 80, "ecosystem": 100},
        "user_pain_level": {"minor_inconvenience": 40, "major_friction": 70, "critical_existential": 100},
        "impact_frequency": {"one_off": 30, "occasional": 70, "always": 100},
        "business_value": {"cost_saving": 60, "compliance": 70, "revenue": 80, "competitive_edge": 100},
        "competitive_advantage": {"parity": 50, "differentiator": 80, "disruptor": 100},
        "strategic_alignment": {"peripheral": 40, "supportive": 70, "core": 100},
        "requirement_priority": {"nice_to_have": 40, "should_have": 70, "must_have": 100},
    }
    scores: Dict[str, float] = {}
    impact_raw = (
        mapping['impact_scope'].get(deep.get('impact_scope', 'company'), 60) +
        mapping['user_pain_level'].get(deep.get('user_pain_level', 'major_friction'), 70) +
        mapping['impact_frequency'].get(deep.get('impact_frequency', 'always'), 100)
    ) / 3.0
    scores['Impact'] = impact_raw * 1.2

    urgency_raw = float(deep.get('urgency_score', 0.5)) * 100.0
    scores['Urgency'] = urgency_raw * 1.5

    value_raw = (
        mapping['business_value'].get(deep.get('business_value', 'revenue'), 80) +
        mapping['competitive_advantage'].get(deep.get('competitive_advantage', 'differentiator'), 80)
    ) / 2.0
    scores['Business Value'] = value_raw * 1.2

    strategic_raw = (
        mapping['strategic_alignment'].get(deep.get('strategic_alignment', 'core'), 100) +
        mapping['requirement_priority'].get(deep.get('requirement_priority', 'must_have'), 100)
    ) / 2.0
    scores['Strategic'] = strategic_raw

    pressure = ((deep.get("competitive_insights", {}) or {}).get("pressure_level", "medium"))
    scores['Competitive Pressure'] = {"low": 40, "medium": 70, "high": 95}.get(pressure, 70)

    readiness = ((deep.get("tech_progress", {}) or {}).get("readiness_level", "pilot"))
    scores['Tech Velocity'] = {"research": 60, "pilot": 75, "production": 90}.get(readiness, 75)

    # 可选：把 forward_hypotheses 的平均 confidence 映射到 Strategic 或 Business Value 的轻微加权（这里先不改变原分）
    # fh = deep.get("forward_hypotheses", []) or []
    # if fh:
    #     avg_conf = sum([float(x.get("confidence",0) or 0) for x in fh]) / max(1,len(fh))
    #     scores['Strategic'] = min(100.0, scores['Strategic'] + avg_conf*5)

    scores['User Voice'] = 50.0
    scores['Effort'] = 25.0

    for k in list(scores.keys()):
        v = float(scores[k]); scores[k] = min(100.0, max(0.0, v))
    return scores

def dynamic_weight_adjustment(deep: Dict[str, Any]) -> Tuple[Dict[str, float], str]:
    core_problem = deep.get("core_problem_area","") or ""
    major_finance = deep.get("major_financial_trend","") or ""
    pressure = ((deep.get("competitive_insights",{}) or {}).get("pressure_level","medium")) or "medium"

    weights: Dict[str, float] = {
        "Impact":0.22,"Urgency":0.18,"Business Value":0.22,"Strategic":0.12,
        "Competitive Pressure":0.10,"Tech Velocity":0.08,"User Voice":0.04,"Effort":0.04
    }
    strategy_note = "平衡发展（Balanced Growth）：稳健推动收入与差异化，同时关注技术可行与成本。"

    if (("现金流爆发" in major_finance or "增长" in major_finance or "高增" in major_finance) and
        ("追赶" in core_problem or "融合" in core_problem or "赛道" in core_problem)):
        weights.update({"Impact":0.26,"Business Value":0.26,"Tech Velocity":0.10,"Effort":0.03})
        strategy_note = "扩张增长（High-Risk/High-Reward）：以可扩展产品为核心，重押差异化与技术速度。"

    elif ("安全漏洞" in core_problem or "合规" in core_problem or "诉讼" in core_problem or
          "下滑" in major_finance or "亏损" in major_finance or "负增长" in major_finance):
        weights.update({"Urgency":0.30,"Strategic":0.18,"Business Value":0.16})
        strategy_note = "风险管理（Crisis/Compliance First）：先止血与合规，管控成本，稳住现金流。"

    if pressure == "high":
        weights["Competitive Pressure"] = max(weights.get("Competitive Pressure",0.10), 0.16)

    total = sum(weights.values())
    weights = dict((k, v/total) for k, v in weights.items())
    return weights, strategy_note

def calculate_scores(initial: Dict[str,float], weights: Dict[str,float],
                     sentiment_df: Optional[pd.DataFrame]=None
                     ) -> Tuple[Dict[str,float], List[str], Dict[str,Any]]:
    final_scores = dict(initial)
    if sentiment_df is not None:
        try:
            col = sentiment_df.attrs.get('sentiment_col', None)
            if col and (col in sentiment_df.columns):
                series = pd.to_numeric(sentiment_df[col], errors='coerce').dropna()
                if len(series)>0:
                    avg = float(series.mean()); 
                    if avg<=1.0: avg*=100.0
                    final_scores['User Voice'] = min(100.0, max(0.0, avg*1.2))
        except Exception: pass

    weighted = {d: final_scores.get(d,0.0)*weights.get(d,0.0) for d in weights}
    overall = sum(weighted.values())
    top = sorted(weighted.items(), key=lambda x:x[1], reverse=True)
    top_drivers = ["{} 贡献 {:.1f}分".format(k,v) for k,v in top if v>0]

    if overall>=85: tier,reco="P0","立即启动：纳入当季计划，配置核心团队与里程碑"
    elif overall>=70: tier,reco="P1","高优先级：下季度重点推进，资源提前锁定"
    else: tier,reco="P2+","常规优先：进入观察清单，等待触发指标"

    decision = {"overall_priority_score": round(overall,1),
                "priority_tier": tier, "recommendation": reco}
    return final_scores, top_drivers, decision


# =============================
# ------ 行动建议 (LLM) --------
# =============================

def build_actions_prompt(company: str, deep: Dict[str,Any], scores: Dict[str,Any],
                         top_drivers: List[str], research_preview: str,
                         strategy_note: str, target_words: int = 1600) -> str:
    """
    输出结构（严格遵守）：
    ① Market Analysis：段落（1–2段，合计≥{mmin}字），不得使用任何列表或 Markdown。
       包含：具体事实（数字/价位带/地区/渠道/时间/政策）→ 影响含义 → 可观测领先指标（指标+口径+频率）。
    ② Competitor Analysis：段落（1–2段，合计≥{cmin}字），不得使用任何列表或 Markdown。
       点名关键对手与型号/价格/渠道/近期动作；解释对我方的价格带/份额/毛利/渠道影响与度量方式。
    ③ Actions for {company}：简洁要点（非 Markdown 列表，使用换行分条即可），每条必须包含：
       动作名 → KPI（基线/目标/截止）→ 负责人画像（部门/角色）→ 时间线/预算带 → 主要风险与对冲（1句）。
       **必须引用 forward_hypotheses 中至少2条假设**（用“假设#1/#2”标注），并嵌入验证计划（metrics/measurement_spec/pilot/stopping_rule）。
    禁止事项：全篇禁止 Markdown（**、#、-/*、``` 等）；禁止输出 “N/A” 或占位符。
    若证据不足，请用自然语言说明“信息不足 + 需补采的数据指标/口径”，但不要写占位符。
    """
    td_text = "；".join(top_drivers) if top_drivers else "无"
    return (
        "你是产业与战略顾问。基于“结构化评分”“Top Drivers”“Deep JSON（含 forward_hypotheses）”生成实用的决策建议。"
        "请严格按“三段式”写作：先 Market 段落、再 Competitor 段落、最后 Actions 简洁要点。"
        "Market 与 Competitor 必须为段落输出（1–2段），禁止任何列表/Markdown；"
        "Actions 允许用换行分条，但同样禁止 Markdown 格式且不得出现 N/A；"
        "Actions 中至少引用 forward_hypotheses 的两条，并按“假设#序号”明确指代，同时写清对应的验证计划与熔断规则。\n\n"
        "【公司】{company}\n【策略模式】{strategy}\n【Top Drivers】{td}\n【结构化评分】{sc}\n"
        "【Deep JSON（可参考；不得逐条照抄；不得写 N/A）】```json\n{dj}\n```\n"
        "段落与要点需包含可验证要素（数字/价位带/地区/渠道/时间/指标口径），避免空话与重复。"
    ).format(
        mmin=max(500, int(target_words*0.38)),
        cmin=max(400, int(target_words*0.30)),
        company=company,
        strategy=strategy_note,
        td=td_text,
        sc=json.dumps(scores, ensure_ascii=False),
        dj=json.dumps(deep, ensure_ascii=False, indent=2)
    )

def actions_generate(mode: str, ollama_url: str, llm_model: str, gemini_model: str,
                     company: str, deep: Dict[str,Any], scores: Dict[str,Any],
                     top_drivers: List[str], research_preview: str,
                     strategy_note: str, action_tokens: int=3400, action_words: int=2200) -> str:
    prompt = build_actions_prompt(company, deep, scores, top_drivers, research_preview, strategy_note, action_words)
    if mode == "local":
        return llm_generate_ollama(ollama_url, llm_model, prompt,
                                   temperature=0.25, num_predict=action_tokens)
    else:
        return llm_generate_gemini(gemini_model, prompt,
                                   temperature=0.25, max_tokens=action_tokens)
def build_product_improve_prompt(company: str,
                                 product_name: str,
                                 deep: Dict[str, Any],
                                 research_preview: str,
                                 target_count: int = 6) -> str:
    """
    面向最新产品的可落地改进建议。
    输出：换行分条（禁止 Markdown 列表符号），每条包含：
    改进项 → 现状/痛点（证据/数据） → 方案 → 预期收益（指标+量纲）
    → 可行性/成本（人周/预算带） → 验证实验（A/B 指标+停止规则）
    按 P0/P1/P2 优先级排序，至少 target_count 条。
    """
    return (
        "你是资深产品经理，请基于公司深度研究以及客户情感分析结论为 {company} 的最新产品「{pn}」提出结构化的改进建议。\n"
        "必须换行分条（不要用 -, * 等 Markdown 前缀），每条包含：改进项 → 现状/痛点（证据或数据） → 方案 → 预期收益（指标+量纲） → "
        "可行性/成本（人周或预算带） → 验证实验（A/B 指标与停止规则）。\n"
        "与对手公司最新产品比较的优点以及劣势。\n"
        "优先关注：续航/充电效率、噪音、吸力与清洁效果、毛发缠绕、地图与导航、多楼层/基站能力、耗材成本、App 交互与隐私、售后与订阅。\n"
        "要求按 P0/P1/P2 优先级排序，至少 {n} 条。\n\n"
        "【Deep JSON（仅供参考，勿逐条照抄）】```json\n{dj}\n```\n"
        "【研究摘要预览】\n{rp}\n"
    ).format(
        company=company,
        pn=product_name,
        n=target_count,
        dj=json.dumps(deep, ensure_ascii=False, indent=2),
        rp=research_preview[:1200]
    )

def product_improvement_generate(
    mode: str, ollama_url: str, llm_model: str, gemini_model: str,
    company: str, deep: Dict[str, Any], scores: Dict[str, Any],
    strategy_note: str, product_name: Optional[str] = None,
    tokens: int = 900, words: int = 600
) -> str:
    # 防御：产品名兜底
    if not product_name:
        product_name = "最新产品"

    prompt = (
        "你是产品总监。基于公司的 Deep JSON 与当前策略，为“{company}”的“{product}”"
        "给出面向未来一个周期（12–24周）的**具体改进建议**。"
        "必须包含：目标用户细分/关键价值点/数据驱动的优化项/技术实现要点/验证计划(KPI+口径+频率+试点+熔断)/风险与对冲。"
        "禁止 Markdown 列表；用自然段落描述；不少于{words}字。\n\n"
        "【策略模式】{strategy}\n"
        "【结构化评分】{scores}\n"
        "【Deep JSON】```json\n{deep}\n```"
    ).format(
        company=company, product=product_name, words=words,
        strategy=strategy_note,
        scores=json.dumps(scores, ensure_ascii=False),
        deep=json.dumps(deep, ensure_ascii=False)
    )

    if mode == "local":
        return llm_generate_ollama(ollama_url, llm_model, prompt,
                                   temperature=0.25, num_predict=tokens)
    else:
        return llm_generate_gemini(gemini_model, prompt,
                                   temperature=0.25, max_tokens=tokens)

# =============================
# ------------ 主程 -----------
# =============================

def run_pipeline(company: str,
                 mode: str = "local",
                 mock_text: Optional[str] = None,
                 sentiment: Optional[str] = None,
                 sentiment_col: Optional[str] = None,
                 # 模式切换：默认覆盖全文
                 full_read: bool = True,
                 # （备用）百分比分块参数
                 window_pct: float = 0.18,
                 overlap_pct: float = 0.15,
                 min_window: int = 2000,
                 max_window: int = 12000,
                 max_chunks: int = 30,
                 # LLM
                 ollama_url: str = "http://127.0.0.1:11434",
                 llm_model: str = "qwen2.5:7b-instruct-q4_K_M",
                 gemini_model: str = "gemini-1.5-flash",
                 # 令牌预算（覆盖全文默认更大）
                 bullet_tokens: int = 700,
                 deep_tokens: int = 1800,
                 action_tokens: int = 3400,
                 action_words: int = 2200,
                 product_name: Optional[str] = None,
                 product_tokens: int = 1400) -> Dict[str, Any]:

    research_text = load_research_text(mock_text)
    sentiment_df = load_sentiment_data(sentiment, sentiment_col)
    if not research_text:
        raise SystemExit("致命错误：未加载到研究文本。")

    # 1) 切块（默认整篇全文）
    if full_read:
        chunks = chunk_text_full(research_text)
        chunking_info = {"mode": "full_read", "chunks_generated": 1}
    else:
        chunks = chunk_text_percent(research_text, window_pct=window_pct, overlap_pct=overlap_pct,
                                    min_window=min_window, max_window=max_window, max_chunks=max_chunks)
        chunking_info = {"mode": "percent", "window_pct": window_pct, "overlap_pct": overlap_pct,
                         "min_window": min_window, "max_window": max_window,
                         "max_chunks": max_chunks, "chunks_generated": len(chunks)}

    # 2) 抽“要点证据表”
    print("\n--- [1/4] 抽取证据要点（{}） ---".format("覆盖全文" if full_read else "按百分比切块"))
    bullets = extract_bullets_via_llm(chunks, company, mode, ollama_url, llm_model, gemini_model,
                                      bullet_tokens=bullet_tokens)

    # 2.5) 回原文取片段（可追溯）
    evidences = build_evidence_index(research_text, bullets, chunks,
                                     snippet_radius=420, max_evidence=240)

    # 3) 基于要点+片段生成 Deep Analysis(JSON)
    print("\n--- [2/4] 生成结构化 Deep Analysis（含 forward_hypotheses） ---")
    deep = deep_analysis_from_evidence(company, research_text, bullets, evidences,
                                       mode, ollama_url, llm_model, gemini_model,
                                       tokens=deep_tokens)

    # 4) 打分 & 权重
    print("\n--- [3/4] 映射与打分 ---")
    initial = map_llm_output_to_numeric_score(deep)
    weights, strategy = dynamic_weight_adjustment(deep)
    final_scores, top_drivers, decision = calculate_scores(initial, weights, sentiment_df)

    # 5) 行动建议
    print("\n--- [4/4] 生成行动建议 ---")
    action_text = actions_generate(mode, ollama_url, llm_model, gemini_model,
                                   company, deep, final_scores, top_drivers,
                                   research_text[:1200], strategy,
                                   action_tokens=action_tokens, action_words=action_words)
    # 6) 面向最新产品的改进建议
    product_name = os.environ.get("LATEST_PRODUCT_NAME") or "最新产品"
    try:
        product_improve_text = product_improvement_generate(
        mode, ollama_url, llm_model, gemini_model,
        company=company,
        deep=deep,
        scores=final_scores,
        strategy_note=strategy,
        product_name=product_name,
        tokens=900,
        words=600,
    )
    except Exception as e:
        print(f"[WARN] 产品改进建议生成失败：{e}")
        product_improve_text = ""  # 不中断主流程
    # === 新增：把“人读版”正文拼出来（文本 & 简单 HTML） ===
    def _polish_actions(text: str) -> str:
        # 把偶尔出现的 Markdown 标题换成中文编号，并去掉列表前缀
        t = re.sub(r'^\s*#{1,6}\s*Market\s*$', '一、市场分析', text, flags=re.I|re.M)
        t = re.sub(r'^\s*#{1,6}\s*Competitor\s*$', '二、竞争态势', t, flags=re.I|re.M)
        t = re.sub(r'^\s*#{1,6}\s*Actions\s*$', '三、行动建议', t, flags=re.I|re.M)
        t = re.sub(r'^[\-\*]\s+', '', t, flags=re.M)  # 去掉 "- "、"* " 列表前缀
        return t.strip()

    header = (
        f"公司决策报告 —— {company}\n"
        f"优先级分数：{decision['overall_priority_score']}（{decision['priority_tier']}）\n"
        f"战略模式：{strategy}\n"
        f"{'─'*40}\n"
    )

    report_text = header + _polish_actions(action_text)
    if product_improve_text:
        report_text += "\n\n四、最新产品改进建议\n" + _polish_actions(product_improve_text)


    def _paragraphs_to_html(text: str) -> str:
        parts = [s.strip() for s in re.split(r"\n{1,}", text or "") if s.strip()]
        html_parts = []
        for p in parts:
            p_html = p.replace("\n", "<br/>")
            html_parts.append(f"<p>{p_html}</p>")
        return "".join(html_parts)
    
    report_html = _paragraphs_to_html(report_text)
    # === 新增结束 ===
    output: Dict[str, Any] = {
        "company": company, "mode": mode,
        "llm_used": {"deep_analysis": ("Ollama" if mode=="local" else "Gemini"),
                     "actions": ("Ollama" if mode=="local" else "Gemini")},
        "chunking": chunking_info,
        "bullets_count": len(bullets),
        "evidences_count": len(evidences),
        "deep_analysis": deep,
        "eight_dimension_scores": final_scores,
        "dynamic_weights_used": weights,
        "strategic_mode": strategy,
        "decision_summary": decision,
        "top_drivers": top_drivers,
        "lm_decision": {"actions_paragraph": action_text},
        "product_improvement": {
        "product_name": product_name,
        "text": product_improve_text},
        "report_text": report_text,
        "report_html": report_html,
    }

    print("\n==============================================")
    print("公司决策报告 - {}".format(company))
    print("==============================================")
    print("优先级分数: {} ({})".format(decision['overall_priority_score'], decision['priority_tier']))
    print("策略模式: {}".format(strategy))
    print("-"*50); print("【LLM 行动建议（Market 段落 / Competitor 段落 / Actions 要点）】"); print(action_text)
    print("-"*50); print("【完整 JSON 结果】"); print(json.dumps(output, ensure_ascii=False, indent=2))
    return output


def main():
    parser = argparse.ArgumentParser(description="公司研究（覆盖全文/可选百分比分块）→ 要点证据 → 结构化(含 forward_hypotheses) → 打分 → 行动建议（Ollama/Gemini）")
    parser.add_argument("company", type=str, help="公司名称")
    parser.add_argument("--mode", choices=["local","live"], default="local")
    parser.add_argument("--mock-text", type=str, default=None, help="研究文本 DOCX/TXT/MD 路径")
    parser.add_argument("--sentiment", type=str, default=None, help="情感文件 (xlsx/csv)")
    parser.add_argument("--sentiment-col", type=str, default=None, help="情感列名")
    # 切块模式
    parser.add_argument("--full-read", action="store_true", default=True, help="覆盖全文模式（默认开启）")
    # （备用）百分比分块参数：只有在 --no-full-read 时才生效
    parser.add_argument("--window-pct", type=float, default=0.18, help="窗口占全文比例 (0~1)")
    parser.add_argument("--overlap-pct", type=float, default=0.15, help="重叠比例 (0~1)")
    parser.add_argument("--min-window", type=int, default=2000, help="窗口下限")
    parser.add_argument("--max-window", type=int, default=12000, help="窗口上限")
    parser.add_argument("--max-chunks", type=int, default=30, help="最大切块数")
    # LLM配置
    parser.add_argument("--llm-model", type=str, default="qwen2.5:7b-instruct-q4_K_M")
    parser.add_argument("--ollama-url", type=str, default="http://127.0.0.1:11434")
    parser.add_argument("--gemini-model", type=str, default="gemini-1.5-flash")
    # 令牌预算
    parser.add_argument("--bullet-tokens", type=int, default=700)
    parser.add_argument("--deep-tokens", type=int, default=1800)
    parser.add_argument("--action-tokens", type=int, default=3400)
    parser.add_argument("--action-words", type=int, default=2200)
    # 关闭 full-read 的开关（可选）
    parser.add_argument("--no-full-read", action="store_true", help="关闭覆盖全文，改用百分比分块")
    args = parser.parse_args()

    full_read_flag = args.full_read and (not args.no_full_read)

    run_pipeline(
        company=args.company, mode=args.mode, mock_text=args.mock_text,
        sentiment=args.sentiment, sentiment_col=args.sentiment_col,
        full_read=full_read_flag,
        window_pct=args.window_pct, overlap_pct=args.overlap_pct,
        min_window=args.min_window, max_window=args.max_window, max_chunks=args.max_chunks,
        ollama_url=args.ollama_url, llm_model=args.llm_model, gemini_model=args.gemini_model,
        bullet_tokens=args.bullet_tokens, deep_tokens=args.deep_tokens,
        action_tokens=args.action_tokens, action_words=args.action_words
    )

if __name__ == "__main__":
    main()
