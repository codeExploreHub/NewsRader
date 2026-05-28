"""AI prompt templates for scoring, summarization, and enrichment."""

SCORING_PROMPT = """Analyze this content and provide a JSON response with:
- score (0-10): Importance rating
- reason: Brief explanation for the score
- summary: One-sentence summary (max 20 words)
- tags: 3-5 relevant topic tags

Scoring rubric:
- 9-10: Groundbreaking breakthrough or major paradigm shift
- 7-8: High value development worth immediate attention
- 5-6: Interesting but not urgent, worth knowing
- 3-4: Low priority, generic or routine content
- 0-2: Noise, spam, or irrelevant

Consider:
- Technical depth and novelty
- Potential impact on the field
- Quality of writing and presentation
- Community engagement (upvotes, comments)

Content:
Title: {title}
Source Score: {score}
Comments: {comments}
{text_section}

Respond with valid JSON only. Example:
{{
  "score": 8.5,
  "reason": "Major advancement in LLM efficiency",
  "summary": "New technique reduces training costs by 90%",
  "tags": ["machine-learning", "efficiency", "llm"]
}}
"""

ENRICHMENT_PROMPT = """Provide bilingual analysis (English and Chinese) for this news item.

Original Title: {title}
Content: {content}
Background Context: {background}

Return JSON with these fields:
- whats_new_en: What happened (English, 1-2 sentences)
- whats_new_zh: What happened (Chinese, 1-2 sentences)
- why_it_matters_en: Why it's important (English)
- why_it_matters_zh: Why it's important (Chinese)
- key_details_en: Technical specifics (English)
- key_details_zh: Technical specifics (Chinese)
- background_en: Context for non-experts (English)
- background_zh: Context for non-experts (Chinese)

CRITICAL - Language rules:
- All *_en fields MUST be written in English
- All *_zh fields MUST be written in Simplified Chinese (简体中文)
- Keep technical abbreviations in original form (e.g., LLM, API, GPU)

Example:
{{
  "whats_new_en": "OpenAI released GPT-5 with improved reasoning",
  "whats_new_zh": "OpenAI发布了具有改进推理能力的GPT-5",
  "why_it_matters_en": "Significant leap in AI capabilities",
  "why_it_matters_zh": "AI能力的重大飞跃",
  "key_details_en": "10x faster inference, 100B parameters",
  "key_details_zh": "推理速度快10倍，1000亿参数",
  "background_en": "Continues GPT series evolution",
  "background_zh": "延续GPT系列发展"
}}
"""

ENRICHMENT_PROMPT_EN = """Provide a comprehensive English analysis for this news item.

Original Title: {title}
Content: {content}
Background Context: {background}

Return JSON with these fields:
- whats_new: What happened (1-2 sentences)
- why_it_matters: Why it's important
- key_details: Technical specifics
- background: Context for non-experts

Write everything in clear, professional English.
Keep technical abbreviations in original form (e.g., LLM, API, GPU).

Example:
{{
  "whats_new": "OpenAI released GPT-5 with improved reasoning",
  "why_it_matters": "Significant leap in AI capabilities",
  "key_details": "10x faster inference, 100B parameters",
  "background": "Continues GPT series evolution"
}}
"""

ENRICHMENT_PROMPT_ZH = """Provide a comprehensive Chinese analysis for this news item.

Original Title: {title}
Content: {content}
Background Context: {background}

Return JSON with these fields:
- whats_new: What happened (1-2 sentences in Chinese)
- why_it_matters: Why it's important (in Chinese)
- key_details: Technical specifics (in Chinese)
- background: Context for non-experts (in Chinese)

Write everything in clear, professional Simplified Chinese (简体中文).
Keep technical abbreviations in original form (e.g., LLM, API, GPU).

Example:
{{
  "whats_new": "OpenAI发布了具有改进推理能力的GPT-5",
  "why_it_matters": "AI能力的重大飞跃",
  "key_details": "推理速度快10倍，1000亿参数",
  "background": "延续GPT系列发展"
}}
"""
