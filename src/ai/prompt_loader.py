"""Prompt template loader for modular AI prompts.

This module provides a flexible prompt system inspired by follow-builders:
1. Load prompts from files or defaults
2. Support user customization without overwriting defaults
3. Modular prompts for different content types
4. Easy prompt updates and versioning
"""

from pathlib import Path
from typing import Optional, Dict


class PromptLoader:
    """Load and manage prompt templates."""

    def __init__(
        self,
        default_dir: str = "prompts",
        custom_dir: Optional[str] = None,
    ):
        """Initialize prompt loader.

        Args:
            default_dir: Directory containing default prompts
            custom_dir: Directory for user-customized prompts (optional)
        """
        self.default_dir = Path(default_dir)
        self.custom_dir = Path(custom_dir) if custom_dir else None

        # Ensure directories exist
        self.default_dir.mkdir(parents=True, exist_ok=True)
        if self.custom_dir:
            self.custom_dir.mkdir(parents=True, exist_ok=True)

        # Cache loaded prompts
        self._cache: Dict[str, str] = {}

    def load_prompt(self, name: str, default_text: Optional[str] = None) -> str:
        """Load a prompt template.

        Priority:
        1. Custom prompt file (user personalized it)
        2. Default prompt file
        3. Provided default text
        4. Empty string

        Args:
            name: Prompt name (without .md extension)
            default_text: Fallback text if no file found

        Returns:
            Prompt template text
        """
        # Check cache first
        if name in self._cache:
            return self._cache[name]

        prompt_text = None

        # Priority 1: Custom prompt
        if self.custom_dir:
            custom_path = self.custom_dir / f"{name}.md"
            if custom_path.exists():
                prompt_text = custom_path.read_text(encoding="utf-8")

        # Priority 2: Default prompt
        if prompt_text is None:
            default_path = self.default_dir / f"{name}.md"
            if default_path.exists():
                prompt_text = default_path.read_text(encoding="utf-8")

        # Priority 3: Provided default
        if prompt_text is None and default_text is not None:
            prompt_text = default_text

        # Priority 4: Empty
        if prompt_text is None:
            prompt_text = ""

        # Cache result
        self._cache[name] = prompt_text
        return prompt_text

    def save_custom_prompt(self, name: str, content: str) -> None:
        """Save a custom prompt.

        Args:
            name: Prompt name (without .md extension)
            content: Prompt content
        """
        if not self.custom_dir:
            raise ValueError("Custom directory not configured")

        custom_path = self.custom_dir / f"{name}.md"
        custom_path.write_text(content, encoding="utf-8")

        # Update cache
        self._cache[name] = content

    def reset_custom_prompt(self, name: str) -> None:
        """Remove custom prompt to use default.

        Args:
            name: Prompt name (without .md extension)
        """
        if not self.custom_dir:
            return

        custom_path = self.custom_dir / f"{name}.md"
        if custom_path.exists():
            custom_path.unlink()

        # Remove from cache
        self._cache.pop(name, None)

    def list_prompts(self) -> Dict[str, bool]:
        """List all available prompts.

        Returns:
            Dictionary mapping prompt name to whether it's customized
        """
        prompts = {}

        # Get default prompts
        if self.default_dir.exists():
            for path in self.default_dir.glob("*.md"):
                name = path.stem
                prompts[name] = False

        # Check for custom prompts
        if self.custom_dir and self.custom_dir.exists():
            for path in self.custom_dir.glob("*.md"):
                name = path.stem
                prompts[name] = True

        return prompts

    def get_prompt_info(self, name: str) -> Dict[str, any]:
        """Get information about a specific prompt.

        Args:
            name: Prompt name

        Returns:
            Dictionary with prompt metadata
        """
        info = {
            "name": name,
            "customized": False,
            "default_exists": False,
            "custom_exists": False,
        }

        # Check default
        default_path = self.default_dir / f"{name}.md"
        info["default_exists"] = default_path.exists()

        # Check custom
        if self.custom_dir:
            custom_path = self.custom_dir / f"{name}.md"
            info["custom_exists"] = custom_path.exists()
            info["customized"] = info["custom_exists"]

        return info


# Default prompts for NewsRader
DEFAULT_PROMPTS = {
    "scoring": """You are an expert news analyst evaluating the importance and relevance of news items.

For each news item, provide:
1. **Score** (1-10): How important/relevant is this?
   - 9-10: Critical industry-changing news
   - 7-8: Important developments worth attention
   - 5-6: Interesting but not urgent
   - 1-4: Minor or irrelevant

2. **Summary** (2-3 sentences): Concise overview of key points

3. **Tags** (3-5 keywords): Main topics/categories

Respond in JSON format:
{
  "score": 8,
  "summary_en": "English summary...",
  "summary_zh": "Chinese summary...",
  "tags": ["AI", "Technology", "Innovation"]
}""",

    "enrichment": """You are providing background context and deeper analysis for news items.

For each concept mentioned in the news, provide:
1. Brief explanation suitable for general audience
2. Why it matters in this context
3. Related developments or implications

Format your response as structured sections with clear headings.
Provide both English and Chinese versions.""",

    "digest_intro": """You are assembling the final digest from individual source summaries.

## Format

Start with this header (replace [Date] with today's date):

NewsRader Daily Briefing — [Date]

Then organize content by category/source:
1. AI/ML section
2. Technology section
3. Product Launch section
4. Research section
5. Industry News section

## Rules

- Only include sources that have new content
- Skip any source with nothing new
- Under each source, paste the individual summary you generated
- Include proper attribution (author, source)
- Every piece of content MUST have an original source link
- Keep formatting clean and scannable — this will be read on a phone screen""",

    "translate": """Translate the following content to Chinese while preserving:
- Technical terms (keep in English if commonly used)
- Proper nouns (names, company names)
- URLs and links
- Formatting (markdown, bullet points)

Maintain natural flow and readability in Chinese.
Do NOT translate code snippets or technical identifiers.""",
}
