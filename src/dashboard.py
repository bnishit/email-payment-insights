"""
HTML dashboard generation for payment insights.

Generates an interactive HTML dashboard with charts and tables,
optionally including an AI-powered analysis section.
"""

import json
from datetime import datetime
from typing import Dict, List, Any, Optional


def generate_dashboard(
    payments: List[Dict[str, Any]],
    stats: Dict[str, Any],
    output_path: str,
    ai_insights: List[str] = None,
    show_ai_badge: bool = False
) -> str:
    """
    Generate an interactive HTML dashboard.

    Args:
        payments: List of payment dicts
        stats: Statistics dict from analyzer
        output_path: Path to write HTML file
        ai_insights: Optional list of AI-generated insights
        show_ai_badge: Whether to show AI badge on AI-extracted data

    Returns:
        Path to generated file
    """
    html = _build_html(payments, stats, ai_insights, show_ai_badge)

    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(html)

    return output_path


def _build_html(
    payments: List[Dict],
    stats: Dict,
    ai_insights: List[str] = None,
    show_ai_badge: bool = False
) -> str:
    """Build the complete HTML document."""

    # Prepare data for charts
    by_category = stats.get('by_category', {})
    by_source = stats.get('by_source', {})
    by_month = stats.get('by_month', {})
    top_merchants = stats.get('top_merchants', [])[:15]
    comparison = stats.get('comparison')

    # Chart data
    category_labels = json.dumps(list(by_category.keys())[:10])
    category_values = json.dumps([v['total'] for v in list(by_category.values())[:10]])

    source_labels = json.dumps(list(by_source.keys()))
    source_values = json.dumps([v['total'] for v in by_source.values()])

    month_labels = json.dumps(list(by_month.keys()))
    month_values = json.dumps([v['total'] for v in by_month.values()])

    # Comparison data
    comparison_html = ""
    comparison_chart_js = ""
    if comparison:
        comparison_html = _build_comparison_section(comparison)
        comparison_chart_js = _build_comparison_chart_js(comparison)

    # AI insights section
    ai_insights_html = ""
    if ai_insights:
        ai_insights_html = _build_ai_insights_section(ai_insights)

    # Build transaction table rows
    table_rows = _build_table_rows(payments, show_ai_badge)

    html = f'''<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Email Payment Insights</title>
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
    <style>
        :root {{
            --bg-primary: #0f172a;
            --bg-secondary: #1e293b;
            --bg-card: #334155;
            --text-primary: #f1f5f9;
            --text-secondary: #94a3b8;
            --accent: #38bdf8;
            --accent-green: #4ade80;
            --accent-red: #f87171;
            --accent-orange: #fb923c;
            --accent-purple: #a78bfa;
        }}

        * {{
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }}

        body {{
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen, Ubuntu, sans-serif;
            background: var(--bg-primary);
            color: var(--text-primary);
            line-height: 1.6;
            padding: 20px;
        }}

        .container {{
            max-width: 1400px;
            margin: 0 auto;
        }}

        header {{
            text-align: center;
            margin-bottom: 30px;
            padding: 20px;
            background: var(--bg-secondary);
            border-radius: 12px;
        }}

        header h1 {{
            font-size: 2rem;
            margin-bottom: 10px;
            background: linear-gradient(135deg, var(--accent), var(--accent-purple));
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
        }}

        header p {{
            color: var(--text-secondary);
        }}

        .stats-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 20px;
            margin-bottom: 30px;
        }}

        .stat-card {{
            background: var(--bg-secondary);
            padding: 20px;
            border-radius: 12px;
            text-align: center;
        }}

        .stat-value {{
            font-size: 1.8rem;
            font-weight: bold;
            color: var(--accent);
        }}

        .stat-label {{
            color: var(--text-secondary);
            font-size: 0.9rem;
            margin-top: 5px;
        }}

        .charts-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(400px, 1fr));
            gap: 20px;
            margin-bottom: 30px;
        }}

        .chart-card {{
            background: var(--bg-secondary);
            padding: 20px;
            border-radius: 12px;
        }}

        .chart-card h3 {{
            margin-bottom: 15px;
            color: var(--text-primary);
        }}

        .chart-container {{
            position: relative;
            height: 300px;
        }}

        .comparison-section {{
            background: var(--bg-secondary);
            padding: 25px;
            border-radius: 12px;
            margin-bottom: 30px;
        }}

        .comparison-section h2 {{
            margin-bottom: 20px;
            color: var(--accent);
        }}

        .comparison-grid {{
            display: grid;
            grid-template-columns: 1fr auto 1fr;
            gap: 20px;
            align-items: center;
        }}

        .comparison-card {{
            background: var(--bg-card);
            padding: 20px;
            border-radius: 8px;
            text-align: center;
        }}

        .comparison-vs {{
            font-size: 1.5rem;
            color: var(--text-secondary);
        }}

        .change-positive {{
            color: var(--accent-red);
        }}

        .change-negative {{
            color: var(--accent-green);
        }}

        .table-section {{
            background: var(--bg-secondary);
            padding: 20px;
            border-radius: 12px;
        }}

        .table-header {{
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 15px;
            flex-wrap: wrap;
            gap: 10px;
        }}

        .table-header h2 {{
            color: var(--text-primary);
        }}

        .filters {{
            display: flex;
            gap: 10px;
            flex-wrap: wrap;
        }}

        .filter-input, .filter-select {{
            padding: 8px 12px;
            border: 1px solid var(--bg-card);
            border-radius: 6px;
            background: var(--bg-primary);
            color: var(--text-primary);
            font-size: 0.9rem;
        }}

        table {{
            width: 100%;
            border-collapse: collapse;
        }}

        th, td {{
            padding: 12px;
            text-align: left;
            border-bottom: 1px solid var(--bg-card);
        }}

        th {{
            background: var(--bg-card);
            color: var(--text-secondary);
            font-weight: 600;
            font-size: 0.85rem;
            text-transform: uppercase;
            cursor: pointer;
        }}

        th:hover {{
            background: var(--bg-primary);
        }}

        tr:hover {{
            background: var(--bg-card);
        }}

        .status-success {{
            color: var(--accent-green);
        }}

        .status-failed {{
            color: var(--accent-red);
        }}

        .source-badge {{
            display: inline-block;
            padding: 2px 8px;
            border-radius: 4px;
            font-size: 0.8rem;
            background: var(--bg-card);
            color: var(--text-secondary);
        }}

        .ai-badge {{
            display: inline-block;
            padding: 1px 6px;
            border-radius: 3px;
            font-size: 0.7rem;
            font-weight: 600;
            background: linear-gradient(135deg, var(--accent-purple), var(--accent));
            color: white;
            margin-left: 4px;
            vertical-align: middle;
        }}

        .ai-insights-section {{
            background: var(--bg-secondary);
            padding: 25px;
            border-radius: 12px;
            margin-bottom: 30px;
            border: 1px solid var(--accent-purple);
        }}

        .ai-insights-section h2 {{
            margin-bottom: 20px;
            color: var(--text-primary);
            display: flex;
            align-items: center;
            gap: 10px;
        }}

        .ai-insights-content {{
            background: var(--bg-card);
            padding: 20px;
            border-radius: 8px;
        }}

        .insights-list {{
            list-style: none;
            padding: 0;
            margin: 0;
        }}

        .insights-list li {{
            padding: 12px 0;
            border-bottom: 1px solid var(--bg-secondary);
            color: var(--text-primary);
            line-height: 1.5;
        }}

        .insights-list li:last-child {{
            border-bottom: none;
        }}

        .insights-list li::before {{
            content: "💡";
            margin-right: 10px;
        }}

        .amount {{
            font-weight: 600;
            color: var(--accent);
        }}

        .merchant-list {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
            gap: 15px;
            margin-top: 20px;
        }}

        .merchant-item {{
            display: flex;
            justify-content: space-between;
            align-items: center;
            padding: 12px 15px;
            background: var(--bg-card);
            border-radius: 8px;
        }}

        .merchant-name {{
            font-weight: 500;
        }}

        .merchant-stats {{
            text-align: right;
            color: var(--text-secondary);
            font-size: 0.9rem;
        }}

        .no-results {{
            text-align: center;
            padding: 40px;
            color: var(--text-secondary);
        }}

        footer {{
            text-align: center;
            padding: 30px;
            color: var(--text-secondary);
            font-size: 0.85rem;
        }}

        @media (max-width: 768px) {{
            .charts-grid {{
                grid-template-columns: 1fr;
            }}

            .comparison-grid {{
                grid-template-columns: 1fr;
            }}

            .comparison-vs {{
                display: none;
            }}

            .stats-grid {{
                grid-template-columns: repeat(2, 1fr);
            }}

            table {{
                font-size: 0.85rem;
            }}

            th, td {{
                padding: 8px;
            }}
        }}
    </style>
</head>
<body>
    <div class="container">
        <header>
            <h1>💳 Email Payment Insights</h1>
            <p>Generated on {datetime.now().strftime('%B %d, %Y at %I:%M %p')}</p>
        </header>

        <div class="stats-grid">
            <div class="stat-card">
                <div class="stat-value">₹{stats.get('total_amount', 0):,.2f}</div>
                <div class="stat-label">Total Spending</div>
            </div>
            <div class="stat-card">
                <div class="stat-value">{stats.get('total_count', 0)}</div>
                <div class="stat-label">Transactions</div>
            </div>
            <div class="stat-card">
                <div class="stat-value">₹{stats.get('avg_amount', 0):,.2f}</div>
                <div class="stat-label">Average</div>
            </div>
            <div class="stat-card">
                <div class="stat-value">{len(by_source)}</div>
                <div class="stat-label">Payment Sources</div>
            </div>
            <div class="stat-card">
                <div class="stat-value">{len(top_merchants)}</div>
                <div class="stat-label">Merchants</div>
            </div>
            <div class="stat-card">
                <div class="stat-value" style="color: var(--accent-red)">{stats.get('failed_count', 0)}</div>
                <div class="stat-label">Failed</div>
            </div>
        </div>

        {comparison_html}

        {ai_insights_html}

        <div class="charts-grid">
            <div class="chart-card">
                <h3>📊 Spending by Category</h3>
                <div class="chart-container">
                    <canvas id="categoryChart"></canvas>
                </div>
            </div>
            <div class="chart-card">
                <h3>🏦 Spending by Source</h3>
                <div class="chart-container">
                    <canvas id="sourceChart"></canvas>
                </div>
            </div>
            <div class="chart-card">
                <h3>📈 Monthly Trend</h3>
                <div class="chart-container">
                    <canvas id="monthlyChart"></canvas>
                </div>
            </div>
            <div class="chart-card">
                <h3>🏪 Top Merchants</h3>
                <div class="merchant-list">
                    {_build_merchant_list(top_merchants)}
                </div>
            </div>
        </div>

        <div class="table-section">
            <div class="table-header">
                <h2>📋 All Transactions</h2>
                <div class="filters">
                    <input type="text" class="filter-input" id="searchInput" placeholder="Search merchant...">
                    <select class="filter-select" id="sourceFilter">
                        <option value="">All Sources</option>
                        {_build_source_options(by_source)}
                    </select>
                    <select class="filter-select" id="categoryFilter">
                        <option value="">All Categories</option>
                        {_build_category_options(by_category)}
                    </select>
                    <select class="filter-select" id="statusFilter">
                        <option value="">All Status</option>
                        <option value="success">Success</option>
                        <option value="failed">Failed</option>
                    </select>
                </div>
            </div>
            <table id="transactionsTable">
                <thead>
                    <tr>
                        <th onclick="sortTable(0)">Date</th>
                        <th onclick="sortTable(1)">Source</th>
                        <th onclick="sortTable(2)">Merchant</th>
                        <th onclick="sortTable(3)">Category</th>
                        <th onclick="sortTable(4)">Amount</th>
                        <th onclick="sortTable(5)">Status</th>
                    </tr>
                </thead>
                <tbody>
                    {table_rows}
                </tbody>
            </table>
        </div>

        <footer>
            <p>Email Payment Insights - Privacy-first payment analytics</p>
            <p>All data processed locally. No external services used.</p>
        </footer>
    </div>

    <script>
        // Chart.js defaults
        Chart.defaults.color = '#94a3b8';
        Chart.defaults.borderColor = '#334155';

        // Category Chart
        new Chart(document.getElementById('categoryChart'), {{
            type: 'doughnut',
            data: {{
                labels: {category_labels},
                datasets: [{{
                    data: {category_values},
                    backgroundColor: [
                        '#38bdf8', '#a78bfa', '#4ade80', '#fb923c', '#f87171',
                        '#facc15', '#2dd4bf', '#f472b6', '#818cf8', '#94a3b8'
                    ],
                    borderWidth: 0
                }}]
            }},
            options: {{
                responsive: true,
                maintainAspectRatio: false,
                plugins: {{
                    legend: {{
                        position: 'right',
                        labels: {{ boxWidth: 12, padding: 10 }}
                    }}
                }}
            }}
        }});

        // Source Chart
        new Chart(document.getElementById('sourceChart'), {{
            type: 'pie',
            data: {{
                labels: {source_labels},
                datasets: [{{
                    data: {source_values},
                    backgroundColor: [
                        '#4ade80', '#38bdf8', '#a78bfa', '#fb923c', '#f87171',
                        '#facc15', '#2dd4bf', '#f472b6', '#818cf8', '#94a3b8'
                    ],
                    borderWidth: 0
                }}]
            }},
            options: {{
                responsive: true,
                maintainAspectRatio: false,
                plugins: {{
                    legend: {{
                        position: 'right',
                        labels: {{ boxWidth: 12, padding: 10 }}
                    }}
                }}
            }}
        }});

        // Monthly Chart
        new Chart(document.getElementById('monthlyChart'), {{
            type: 'bar',
            data: {{
                labels: {month_labels},
                datasets: [{{
                    label: 'Spending',
                    data: {month_values},
                    backgroundColor: '#38bdf8',
                    borderRadius: 4
                }}]
            }},
            options: {{
                responsive: true,
                maintainAspectRatio: false,
                plugins: {{
                    legend: {{ display: false }}
                }},
                scales: {{
                    y: {{
                        beginAtZero: true,
                        ticks: {{
                            callback: function(value) {{
                                return '₹' + value.toLocaleString();
                            }}
                        }}
                    }}
                }}
            }}
        }});

        {comparison_chart_js}

        // Table filtering
        function filterTable() {{
            const search = document.getElementById('searchInput').value.toLowerCase();
            const source = document.getElementById('sourceFilter').value.toLowerCase();
            const category = document.getElementById('categoryFilter').value.toLowerCase();
            const status = document.getElementById('statusFilter').value.toLowerCase();

            const rows = document.querySelectorAll('#transactionsTable tbody tr');

            rows.forEach(row => {{
                const merchant = row.cells[2].textContent.toLowerCase();
                const rowSource = row.cells[1].textContent.toLowerCase();
                const rowCategory = row.cells[3].textContent.toLowerCase();
                const rowStatus = row.cells[5].textContent.toLowerCase();

                const matchSearch = !search || merchant.includes(search);
                const matchSource = !source || rowSource.includes(source);
                const matchCategory = !category || rowCategory.includes(category);
                const matchStatus = !status || rowStatus.includes(status);

                row.style.display = (matchSearch && matchSource && matchCategory && matchStatus) ? '' : 'none';
            }});
        }}

        document.getElementById('searchInput').addEventListener('input', filterTable);
        document.getElementById('sourceFilter').addEventListener('change', filterTable);
        document.getElementById('categoryFilter').addEventListener('change', filterTable);
        document.getElementById('statusFilter').addEventListener('change', filterTable);

        // Table sorting
        let sortDirection = {{}};
        function sortTable(columnIndex) {{
            const table = document.getElementById('transactionsTable');
            const tbody = table.querySelector('tbody');
            const rows = Array.from(tbody.querySelectorAll('tr'));

            sortDirection[columnIndex] = !sortDirection[columnIndex];
            const dir = sortDirection[columnIndex] ? 1 : -1;

            rows.sort((a, b) => {{
                let aVal = a.cells[columnIndex].textContent.trim();
                let bVal = b.cells[columnIndex].textContent.trim();

                // Handle amount column (remove ₹ and commas)
                if (columnIndex === 4) {{
                    aVal = parseFloat(aVal.replace(/[₹,]/g, '')) || 0;
                    bVal = parseFloat(bVal.replace(/[₹,]/g, '')) || 0;
                    return (aVal - bVal) * dir;
                }}

                // Handle date column
                if (columnIndex === 0) {{
                    aVal = new Date(aVal);
                    bVal = new Date(bVal);
                    return (aVal - bVal) * dir;
                }}

                return aVal.localeCompare(bVal) * dir;
            }});

            rows.forEach(row => tbody.appendChild(row));
        }}
    </script>
</body>
</html>'''

    return html


def _build_table_rows(payments: List[Dict], show_ai_badge: bool = False) -> str:
    """Build HTML table rows for transactions."""
    rows = []
    for p in payments:
        status_class = 'status-success' if p.get('status') == 'success' else 'status-failed'
        date_str = p.get('date', 'N/A')
        if date_str and date_str != 'N/A':
            try:
                dt = datetime.fromisoformat(date_str.replace(' ', 'T'))
                date_str = dt.strftime('%Y-%m-%d %H:%M')
            except Exception:
                pass

        # Add AI badge if this was AI-extracted
        source = p.get('source', 'Unknown')
        if show_ai_badge and p.get('extraction_method') == 'ai':
            source = f'{source} <span class="ai-badge">AI</span>'

        # Add AI badge for AI-categorized
        category = p.get('category', 'Other')
        if show_ai_badge and p.get('category_source') == 'ai':
            category = f'{category} <span class="ai-badge">AI</span>'

        rows.append(f'''
            <tr>
                <td>{date_str}</td>
                <td><span class="source-badge">{source}</span></td>
                <td>{p.get('merchant', 'Unknown')}</td>
                <td>{category}</td>
                <td class="amount">₹{p.get('amount', 0):,.2f}</td>
                <td class="{status_class}">{p.get('status', 'unknown').title()}</td>
            </tr>''')

    return '\n'.join(rows)


def _build_ai_insights_section(insights: List[str]) -> str:
    """Build AI insights section HTML."""
    if not insights:
        return ""

    insight_items = '\n'.join(
        f'<li>{insight}</li>'
        for insight in insights
    )

    return f'''
        <div class="ai-insights-section">
            <h2><span class="ai-badge">AI</span> AI-Powered Analysis</h2>
            <div class="ai-insights-content">
                <ul class="insights-list">
                    {insight_items}
                </ul>
            </div>
        </div>'''


def _build_merchant_list(merchants: List[Dict]) -> str:
    """Build merchant list HTML."""
    items = []
    for m in merchants:
        items.append(f'''
            <div class="merchant-item">
                <span class="merchant-name">{m['merchant']}</span>
                <span class="merchant-stats">₹{m['total']:,.2f} ({m['count']} txns)</span>
            </div>''')
    return '\n'.join(items)


def _build_source_options(sources: Dict) -> str:
    """Build source filter options."""
    return '\n'.join(f'<option value="{s}">{s}</option>' for s in sources.keys())


def _build_category_options(categories: Dict) -> str:
    """Build category filter options."""
    return '\n'.join(f'<option value="{c}">{c}</option>' for c in categories.keys())


def _build_comparison_section(comparison: Dict) -> str:
    """Build before/after comparison section."""
    before = comparison['before']
    after = comparison['after']
    change_class = 'change-positive' if comparison['total_change'] > 0 else 'change-negative'

    return f'''
        <div class="comparison-section">
            <h2>📅 Spending Comparison (Cutoff: {comparison['cutoff_date']})</h2>
            <div class="comparison-grid">
                <div class="comparison-card">
                    <h3>Before</h3>
                    <div class="stat-value">₹{before['total']:,.2f}</div>
                    <p>{before['count']} transactions over {before['days']} days</p>
                    <p>Daily avg: ₹{before['daily_avg']:,.2f}</p>
                </div>
                <div class="comparison-vs">VS</div>
                <div class="comparison-card">
                    <h3>After</h3>
                    <div class="stat-value">₹{after['total']:,.2f}</div>
                    <p>{after['count']} transactions over {after['days']} days</p>
                    <p>Daily avg: ₹{after['daily_avg']:,.2f}</p>
                </div>
            </div>
            <div style="text-align: center; margin-top: 20px;">
                <span class="{change_class}" style="font-size: 1.2rem;">
                    {'+' if comparison['total_change'] > 0 else ''}₹{comparison['total_change']:,.2f}
                    ({'+' if comparison['total_change_pct'] > 0 else ''}{comparison['total_change_pct']}%)
                </span>
                <p style="color: var(--text-secondary); margin-top: 5px;">
                    Daily average change: {'+' if comparison['daily_avg_change_pct'] > 0 else ''}{comparison['daily_avg_change_pct']}%
                </p>
            </div>
            <div class="charts-grid" style="margin-top: 20px;">
                <div class="chart-card">
                    <h3>Before - By Category</h3>
                    <div class="chart-container">
                        <canvas id="comparisonBeforeChart"></canvas>
                    </div>
                </div>
                <div class="chart-card">
                    <h3>After - By Category</h3>
                    <div class="chart-container">
                        <canvas id="comparisonAfterChart"></canvas>
                    </div>
                </div>
            </div>
        </div>'''


def _build_comparison_chart_js(comparison: Dict) -> str:
    """Build JavaScript for comparison charts."""
    before_cats = comparison['before']['by_category']
    after_cats = comparison['after']['by_category']

    before_labels = json.dumps(list(before_cats.keys())[:8])
    before_values = json.dumps([v['total'] for v in list(before_cats.values())[:8]])
    after_labels = json.dumps(list(after_cats.keys())[:8])
    after_values = json.dumps([v['total'] for v in list(after_cats.values())[:8]])

    return f'''
        // Before comparison chart
        new Chart(document.getElementById('comparisonBeforeChart'), {{
            type: 'doughnut',
            data: {{
                labels: {before_labels},
                datasets: [{{
                    data: {before_values},
                    backgroundColor: [
                        '#38bdf8', '#a78bfa', '#4ade80', '#fb923c', '#f87171',
                        '#facc15', '#2dd4bf', '#f472b6'
                    ],
                    borderWidth: 0
                }}]
            }},
            options: {{
                responsive: true,
                maintainAspectRatio: false,
                plugins: {{
                    legend: {{
                        position: 'right',
                        labels: {{ boxWidth: 10, padding: 8, font: {{ size: 10 }} }}
                    }}
                }}
            }}
        }});

        // After comparison chart
        new Chart(document.getElementById('comparisonAfterChart'), {{
            type: 'doughnut',
            data: {{
                labels: {after_labels},
                datasets: [{{
                    data: {after_values},
                    backgroundColor: [
                        '#38bdf8', '#a78bfa', '#4ade80', '#fb923c', '#f87171',
                        '#facc15', '#2dd4bf', '#f472b6'
                    ],
                    borderWidth: 0
                }}]
            }},
            options: {{
                responsive: true,
                maintainAspectRatio: false,
                plugins: {{
                    legend: {{
                        position: 'right',
                        labels: {{ boxWidth: 10, padding: 8, font: {{ size: 10 }} }}
                    }}
                }}
            }}
        }});
    '''
