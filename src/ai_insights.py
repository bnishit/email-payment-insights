"""
AI-powered insight generation for payment analysis.

Provides enhanced insights using AI to analyze spending patterns
and generate natural language recommendations.
"""

from typing import Dict, List, Any, Optional


def generate_ai_insights(
    payments: List[Dict],
    stats: Dict[str, Any],
    ai_client,
    max_insights: int = 8
) -> List[str]:
    """
    Generate AI-powered insights from payment data.

    This function uses the AI client to generate rich, contextual insights
    about spending patterns. Falls back to basic insights if AI fails.

    Args:
        payments: List of payment dicts
        stats: Statistics dict from analyzer
        ai_client: Configured OpenRouterClient instance
        max_insights: Maximum number of insights to return

    Returns:
        List of insight strings
    """
    if not ai_client or not ai_client.is_available():
        return []

    try:
        insights = ai_client.generate_insights(payments, stats)
        return insights[:max_insights]
    except Exception:
        return []


def format_categories_for_prompt(by_category: Dict[str, Dict]) -> str:
    """Format category data for AI prompt."""
    lines = []
    for cat, data in list(by_category.items())[:10]:
        lines.append(f"  - {cat}: ₹{data['total']:,.2f} ({data['count']} transactions)")
    return '\n'.join(lines)


def format_merchants_for_prompt(merchants: List[Dict]) -> str:
    """Format merchant data for AI prompt."""
    lines = []
    for m in merchants[:10]:
        lines.append(f"  - {m['merchant']}: ₹{m['total']:,.2f} ({m['count']} transactions)")
    return '\n'.join(lines)


def format_monthly_for_prompt(by_month: Dict[str, Dict]) -> str:
    """Format monthly data for AI prompt."""
    lines = []
    for month, data in by_month.items():
        lines.append(f"  - {month}: ₹{data['total']:,.2f}")
    return '\n'.join(lines)


def enhance_insights_with_ai(
    basic_insights: List[str],
    stats: Dict[str, Any],
    ai_client
) -> List[str]:
    """
    Enhance existing basic insights with AI-generated additions.

    Takes the basic rule-based insights and supplements them with
    AI-generated insights for a richer analysis.

    Args:
        basic_insights: List of basic insight strings
        stats: Statistics dict from analyzer
        ai_client: Configured OpenRouterClient instance

    Returns:
        Combined list of basic and AI insights
    """
    # Start with basic insights
    all_insights = list(basic_insights)

    # Try to get AI insights
    if ai_client and ai_client.is_available():
        try:
            ai_insights = ai_client.generate_insights([], stats)
            # Add AI insights that don't duplicate basic ones
            for insight in ai_insights:
                # Simple deduplication - check if key terms overlap
                is_duplicate = False
                insight_lower = insight.lower()
                for existing in all_insights:
                    existing_lower = existing.lower()
                    # Check for significant overlap
                    common_words = set(insight_lower.split()) & set(existing_lower.split())
                    if len(common_words) > 5:
                        is_duplicate = True
                        break
                if not is_duplicate:
                    all_insights.append(insight)
        except Exception:
            pass

    return all_insights


def get_spending_analysis_prompt(stats: Dict[str, Any]) -> str:
    """
    Build a detailed prompt for spending analysis.

    Args:
        stats: Statistics dict from analyzer

    Returns:
        Formatted prompt string
    """
    total = stats.get('total_amount', 0)
    count = stats.get('total_count', 0)
    by_category = stats.get('by_category', {})
    by_month = stats.get('by_month', {})
    top_merchants = stats.get('top_merchants', [])[:10]
    comparison = stats.get('comparison')

    prompt = f"""Analyze this spending data and provide detailed insights.

OVERVIEW:
- Total spending: ₹{total:,.2f}
- Transaction count: {count}
- Average transaction: ₹{stats.get('avg_amount', 0):,.2f}
- Largest transaction: ₹{stats.get('max_amount', 0):,.2f}
- Smallest transaction: ₹{stats.get('min_amount', 0):,.2f}

CATEGORY BREAKDOWN:
{format_categories_for_prompt(by_category)}

TOP MERCHANTS:
{format_merchants_for_prompt(top_merchants)}

MONTHLY SPENDING:
{format_monthly_for_prompt(by_month)}
"""

    if comparison:
        before = comparison['before']
        after = comparison['after']
        prompt += f"""
PERIOD COMPARISON (Cutoff: {comparison['cutoff_date']}):
Before:
  - Total: ₹{before['total']:,.2f}
  - Transactions: {before['count']}
  - Daily average: ₹{before['daily_avg']:,.2f}

After:
  - Total: ₹{after['total']:,.2f}
  - Transactions: {after['count']}
  - Daily average: ₹{after['daily_avg']:,.2f}

Change: {comparison['daily_avg_change_pct']:+.1f}% in daily spending
"""

    return prompt


class InsightGenerator:
    """
    Class for generating insights with AI enhancement.

    Provides methods for various types of spending analysis.
    """

    def __init__(self, ai_client=None):
        """
        Initialize insight generator.

        Args:
            ai_client: Optional OpenRouterClient for AI insights
        """
        self.ai_client = ai_client

    def generate_category_insight(self, category: str, data: Dict, total: float) -> Optional[str]:
        """Generate insight for a specific category."""
        if not self.ai_client:
            return None

        percentage = (data['total'] / total * 100) if total > 0 else 0

        prompt = f"""The user spent ₹{data['total']:,.2f} on {category} ({percentage:.1f}% of total, {data['count']} transactions).

Provide one brief, actionable insight about this spending. Consider:
- Whether this percentage seems high or normal
- Specific tips to optimize spending in this category
- Patterns that might indicate waste

Keep it under 30 words. Be specific and helpful."""

        try:
            response = self.ai_client._make_request(
                [{"role": "user", "content": prompt}],
                max_tokens=100
            )
            if response:
                return response.strip()
        except Exception:
            pass

        return None

    def generate_trend_insight(self, by_month: Dict[str, Dict]) -> Optional[str]:
        """Generate insight about spending trends over time."""
        if not self.ai_client or len(by_month) < 2:
            return None

        months = list(by_month.items())
        trend_data = '\n'.join(f"  {m}: ₹{d['total']:,.2f}" for m, d in months[-6:])

        prompt = f"""Analyze this monthly spending trend:
{trend_data}

Provide one brief insight about the trend. Note any significant changes,
patterns, or concerning directions. Keep it under 30 words."""

        try:
            response = self.ai_client._make_request(
                [{"role": "user", "content": prompt}],
                max_tokens=100
            )
            if response:
                return response.strip()
        except Exception:
            pass

        return None

    def generate_merchant_insight(self, merchants: List[Dict], total: float) -> Optional[str]:
        """Generate insight about merchant concentration."""
        if not self.ai_client or not merchants:
            return None

        top_3_total = sum(m['total'] for m in merchants[:3])
        top_3_pct = (top_3_total / total * 100) if total > 0 else 0

        merchant_list = ', '.join(m['merchant'] for m in merchants[:3])

        prompt = f"""The user's top 3 merchants ({merchant_list}) account for {top_3_pct:.1f}% of spending (₹{top_3_total:,.2f}).

Provide one brief insight about this merchant concentration. Is it healthy?
Any suggestions? Keep it under 30 words."""

        try:
            response = self.ai_client._make_request(
                [{"role": "user", "content": prompt}],
                max_tokens=100
            )
            if response:
                return response.strip()
        except Exception:
            pass

        return None

    def generate_all_insights(
        self,
        payments: List[Dict],
        stats: Dict[str, Any]
    ) -> List[str]:
        """
        Generate comprehensive insights using AI.

        Args:
            payments: List of payment dicts
            stats: Statistics dict

        Returns:
            List of insight strings
        """
        if not self.ai_client or not self.ai_client.is_available():
            return []

        return generate_ai_insights(payments, stats, self.ai_client)
