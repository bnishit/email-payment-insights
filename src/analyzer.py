"""
Analytics and aggregation for payment data.

Provides statistical analysis and insight generation,
with optional AI-powered insights for richer analysis.
"""

from datetime import datetime
from typing import Dict, List, Any, Optional
from collections import defaultdict


def compute_stats(
    payments: List[Dict[str, Any]],
    cutoff_date: Optional[str] = None
) -> Dict[str, Any]:
    """
    Compute comprehensive statistics from payment data.

    Args:
        payments: List of payment dicts
        cutoff_date: Optional date string (YYYY-MM-DD) to split before/after

    Returns:
        Dict with computed statistics
    """
    if not payments:
        return {
            'total_amount': 0,
            'total_count': 0,
            'avg_amount': 0,
            'max_amount': 0,
            'min_amount': 0,
            'success_count': 0,
            'failed_count': 0,
            'by_source': {},
            'by_category': {},
            'by_merchant': {},
            'by_month': {},
            'top_merchants': [],
            'comparison': None,
        }

    # Filter successful payments for amount calculations
    successful = [p for p in payments if p.get('status') == 'success']
    amounts = [p['amount'] for p in successful]

    stats = {
        'total_amount': sum(amounts),
        'total_count': len(payments),
        'avg_amount': sum(amounts) / len(amounts) if amounts else 0,
        'max_amount': max(amounts) if amounts else 0,
        'min_amount': min(amounts) if amounts else 0,
        'success_count': len(successful),
        'failed_count': len([p for p in payments if p.get('status') == 'failed']),
    }

    # Aggregate by source
    stats['by_source'] = _aggregate_by_field(successful, 'source')

    # Aggregate by category
    stats['by_category'] = _aggregate_by_field(successful, 'category')

    # Aggregate by merchant
    stats['by_merchant'] = _aggregate_by_field(successful, 'merchant')

    # Aggregate by month
    stats['by_month'] = _aggregate_by_month(successful)

    # Top merchants by total spending
    merchant_totals = [
        {'merchant': k, 'total': v['total'], 'count': v['count']}
        for k, v in stats['by_merchant'].items()
    ]
    merchant_totals.sort(key=lambda x: x['total'], reverse=True)
    stats['top_merchants'] = merchant_totals[:20]

    # Date comparison if cutoff provided
    if cutoff_date:
        stats['comparison'] = compute_comparison(successful, cutoff_date)

    return stats


def _aggregate_by_field(payments: List[Dict], field: str) -> Dict[str, Dict]:
    """Aggregate payments by a specific field."""
    aggregated = defaultdict(lambda: {'total': 0, 'count': 0, 'amounts': []})

    for payment in payments:
        key = payment.get(field, 'Unknown')
        amount = payment.get('amount', 0)
        aggregated[key]['total'] += amount
        aggregated[key]['count'] += 1
        aggregated[key]['amounts'].append(amount)

    # Calculate averages and remove amounts list
    result = {}
    for key, data in aggregated.items():
        result[key] = {
            'total': round(data['total'], 2),
            'count': data['count'],
            'average': round(data['total'] / data['count'], 2) if data['count'] else 0,
        }

    return dict(sorted(result.items(), key=lambda x: x[1]['total'], reverse=True))


def _aggregate_by_month(payments: List[Dict]) -> Dict[str, Dict]:
    """Aggregate payments by month."""
    aggregated = defaultdict(lambda: {'total': 0, 'count': 0})

    for payment in payments:
        date_str = payment.get('date')
        if date_str:
            try:
                dt = datetime.fromisoformat(date_str.replace(' ', 'T'))
                month_key = dt.strftime('%Y-%m')
                aggregated[month_key]['total'] += payment.get('amount', 0)
                aggregated[month_key]['count'] += 1
            except (ValueError, AttributeError):
                pass

    # Sort by month
    return dict(sorted(aggregated.items()))


def compute_comparison(
    payments: List[Dict],
    cutoff_date: str
) -> Dict[str, Any]:
    """
    Compare spending before and after a cutoff date.

    Args:
        payments: List of successful payment dicts
        cutoff_date: Date string in YYYY-MM-DD format

    Returns:
        Dict with before/after comparison
    """
    try:
        cutoff = datetime.strptime(cutoff_date, '%Y-%m-%d')
    except ValueError:
        return None

    before = []
    after = []

    for payment in payments:
        date_str = payment.get('date')
        if date_str:
            try:
                dt = datetime.fromisoformat(date_str.replace(' ', 'T'))
                if dt.date() < cutoff.date():
                    before.append(payment)
                else:
                    after.append(payment)
            except (ValueError, AttributeError):
                pass

    before_total = sum(p.get('amount', 0) for p in before)
    after_total = sum(p.get('amount', 0) for p in after)

    # Calculate days in each period for daily average
    if before:
        before_dates = [
            datetime.fromisoformat(p['date'].replace(' ', 'T')).date()
            for p in before if p.get('date')
        ]
        before_days = (max(before_dates) - min(before_dates)).days + 1 if before_dates else 1
    else:
        before_days = 1

    if after:
        after_dates = [
            datetime.fromisoformat(p['date'].replace(' ', 'T')).date()
            for p in after if p.get('date')
        ]
        after_days = (max(after_dates) - min(after_dates)).days + 1 if after_dates else 1
    else:
        after_days = 1

    before_daily_avg = before_total / before_days if before_days else 0
    after_daily_avg = after_total / after_days if after_days else 0

    change_pct = 0
    if before_total > 0:
        change_pct = ((after_total - before_total) / before_total) * 100

    daily_change_pct = 0
    if before_daily_avg > 0:
        daily_change_pct = ((after_daily_avg - before_daily_avg) / before_daily_avg) * 100

    return {
        'cutoff_date': cutoff_date,
        'before': {
            'total': round(before_total, 2),
            'count': len(before),
            'days': before_days,
            'daily_avg': round(before_daily_avg, 2),
            'by_category': _aggregate_by_field(before, 'category'),
        },
        'after': {
            'total': round(after_total, 2),
            'count': len(after),
            'days': after_days,
            'daily_avg': round(after_daily_avg, 2),
            'by_category': _aggregate_by_field(after, 'category'),
        },
        'total_change': round(after_total - before_total, 2),
        'total_change_pct': round(change_pct, 1),
        'daily_avg_change_pct': round(daily_change_pct, 1),
    }


def get_date_range(payments: List[Dict]) -> Dict[str, str]:
    """Get the date range of payments."""
    dates = []
    for payment in payments:
        date_str = payment.get('date')
        if date_str:
            try:
                dt = datetime.fromisoformat(date_str.replace(' ', 'T'))
                dates.append(dt)
            except (ValueError, AttributeError):
                pass

    if not dates:
        return {'start': 'N/A', 'end': 'N/A'}

    return {
        'start': min(dates).strftime('%Y-%m-%d'),
        'end': max(dates).strftime('%Y-%m-%d'),
    }


def generate_insights(
    stats: Dict[str, Any],
    ai_client=None,
    payments: List[Dict] = None
) -> List[str]:
    """
    Generate human-readable insights from statistics.

    If AI client is provided, generates enhanced AI-powered insights
    in addition to the basic rule-based insights.

    Args:
        stats: Statistics dict from compute_stats
        ai_client: Optional OpenRouterClient for AI insights
        payments: Optional list of payments for AI analysis

    Returns:
        List of insight strings
    """
    insights = []

    # Total spending insight
    total = stats.get('total_amount', 0)
    count = stats.get('total_count', 0)
    if total > 0:
        insights.append(
            f"Total spending: ₹{total:,.2f} across {count} transactions"
        )

    # Top category
    by_category = stats.get('by_category', {})
    if by_category:
        top_cat = list(by_category.keys())[0]
        top_cat_data = by_category[top_cat]
        pct = (top_cat_data['total'] / total * 100) if total else 0
        insights.append(
            f"Top category: {top_cat} (₹{top_cat_data['total']:,.2f}, {pct:.1f}%)"
        )

    # Top merchant
    top_merchants = stats.get('top_merchants', [])
    if top_merchants:
        top = top_merchants[0]
        insights.append(
            f"Top merchant: {top['merchant']} (₹{top['total']:,.2f}, {top['count']} transactions)"
        )

    # Average transaction
    avg = stats.get('avg_amount', 0)
    if avg > 0:
        insights.append(f"Average transaction: ₹{avg:,.2f}")

    # Failed transactions
    failed = stats.get('failed_count', 0)
    if failed > 0:
        insights.append(f"Failed transactions: {failed}")

    # Date comparison insights
    comparison = stats.get('comparison')
    if comparison:
        change_pct = comparison.get('daily_avg_change_pct', 0)
        if change_pct > 10:
            insights.append(
                f"📈 Daily spending increased by {change_pct:.1f}% after {comparison['cutoff_date']}"
            )
        elif change_pct < -10:
            insights.append(
                f"📉 Daily spending decreased by {abs(change_pct):.1f}% after {comparison['cutoff_date']}"
            )

    return insights


def generate_ai_insights(
    payments: List[Dict],
    stats: Dict[str, Any],
    ai_client
) -> List[str]:
    """
    Generate AI-powered insights from payment data.

    Args:
        payments: List of payment dicts
        stats: Statistics dict from compute_stats
        ai_client: OpenRouterClient for AI generation

    Returns:
        List of AI-generated insight strings
    """
    if not ai_client:
        return []

    try:
        from .ai_insights import generate_ai_insights as _generate
        return _generate(payments, stats, ai_client)
    except ImportError:
        # Fallback if ai_insights module not available
        try:
            return ai_client.generate_insights(payments, stats)
        except Exception:
            return []
