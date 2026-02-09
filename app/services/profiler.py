import google.generativeai as genai
from typing import List, Dict, Any
from app.core.config import get_settings
import logging

logger = logging.getLogger(__name__)
settings = get_settings()

# Configure Gemini
genai.configure(api_key=settings.gemini_api_key)


class ProfilerService:
    """Service for generating user profiles using Gemini LLM."""

    def __init__(self):
        self.model = genai.GenerativeModel('gemini-pro')

    def _format_content_for_analysis(self, items: List[Dict[str, Any]]) -> str:
        """Format Reddit items into a readable text for LLM analysis."""
        formatted = []

        for item in items[:50]:  # Limit to top 50 for token efficiency
            data = item.get("data", {})
            kind = item.get("kind", "")

            if kind == "t1":  # Comment
                subreddit = data.get("subreddit", "")
                body = data.get("body", "")
                score = data.get("score", 0)
                formatted.append(
                    f"[Comment in r/{subreddit}, score: {score}]\n{body}\n")

            elif kind == "t3":  # Submission
                subreddit = data.get("subreddit", "")
                title = data.get("title", "")
                selftext = data.get("selftext", "")
                score = data.get("score", 0)
                formatted.append(
                    f"[Post in r/{subreddit}, score: {score}]\nTitle: {title}\n{selftext}\n")

        return "\n---\n".join(formatted)

    async def generate_profile_summary(self, items: List[Dict[str, Any]], username: str) -> str:
        """Generate a psychometric profile summary using Gemini."""
        if not items:
            return "No content available for analysis."

        content = self._format_content_for_analysis(items)

        prompt = f"""You are an expert psychologist analyzing social media behavior. Based on the following Reddit posts and comments from user '{username}', provide a comprehensive psychological profile.

Focus on:
1. Communication style and tone
2. Primary interests and topics of engagement
3. Personality indicators (Big Five traits if evident)
4. Values and beliefs reflected in their interactions
5. Social interaction patterns

Be specific and evidence-based. Reference concrete examples from their content.

USER CONTENT:
{content}

PROFILE SUMMARY:"""

        try:
            logger.info(f"Generating profile for {username} using Gemini")
            response = self.model.generate_content(prompt)
            summary = response.text
            logger.info(f"Profile generated successfully for {username}")
            return summary

        except Exception as e:
            logger.error(f"Error generating profile: {e}")
            raise

    async def extract_interests(self, items: List[Dict[str, Any]]) -> List[Dict[str, float]]:
        """Extract key interests and topics from user content."""
        if not items:
            return []

        # Collect subreddits with frequency
        subreddit_counts = {}
        for item in items:
            data = item.get("data", {})
            subreddit = data.get("subreddit", "")
            if subreddit:
                subreddit_counts[subreddit] = subreddit_counts.get(
                    subreddit, 0) + 1

        # Convert to weighted list
        total = sum(subreddit_counts.values())
        interests = [
            {"topic": sub, "weight": count / total}
            for sub, count in sorted(subreddit_counts.items(), key=lambda x: x[1], reverse=True)[:20]
        ]

        return interests


profiler_service = ProfilerService()
