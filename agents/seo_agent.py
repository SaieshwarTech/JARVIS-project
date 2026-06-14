"""JARVIS SEO Agent — keyword research, content optimization, rankings"""
from __future__ import annotations
from agents.base_agent import BaseAgent


class SEOAgent(BaseAgent):
    name = "seo"
    description = "SEO strategy, keyword research, content optimization"

    async def execute(self, task: str, context: dict | None = None) -> str:
        prompt = f"""You are an expert SEO strategist and content marketing specialist.
Sai runs an AI/software agency and needs SEO help.

Task: {task}

Provide:
- Specific actionable recommendations
- Target keywords with search intent
- Content structure suggestions
- Technical SEO notes if relevant
- Priority ranking (high/medium/low)"""
        return await self.brain.think(prompt)

    async def analyze_url(self, url: str) -> str:
        prompt = f"""Analyze this URL for SEO: {url}
Consider:
- Title tag and meta description optimization
- Keyword density and placement
- Content structure (H1, H2, H3)
- Internal linking opportunities
- Page speed considerations
- Mobile-first factors
- Core Web Vitals impact

Provide specific improvements."""
        return await self.brain.think(prompt)

    async def keyword_research(self, topic: str, niche: str = "AI/software agency") -> str:
        prompt = f"""Perform keyword research for: {topic}
Niche: {niche}
Target: Indian + global market

Provide:
1. Primary keyword (high intent)
2. Secondary keywords (5-10)
3. Long-tail keywords (5-10)
4. Content gap opportunities
5. Competitor angle to target

Format as a structured table."""
        return await self.brain.think(prompt)

    async def generate_meta(self, page_title: str, content_summary: str) -> str:
        prompt = f"""Write optimized meta tags for:
Page: {page_title}
Content: {content_summary}

Provide:
- SEO title (50-60 chars)
- Meta description (150-160 chars)
- OG title and description
- Primary keyword to target"""
        return await self.brain.think(prompt)
