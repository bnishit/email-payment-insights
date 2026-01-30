# CLAUDE.md

This file provides context for Claude Code when working on this project.

## Project Overview

Email Payment Insights is a Python CLI tool that extracts payment information from email notifications (mbox files from Gmail Takeout) and generates an interactive HTML dashboard. It supports both regex-based parsing and optional AI-powered extraction via OpenRouter.

## Architecture

```
run.py                    # CLI entry point, argument parsing, orchestration
├── src/parser.py         # PaymentParser class, mbox processing, AI/regex extraction
├── src/rules.py          # PAYMENT_RULES dict with 16 built-in providers
├── src/extractors.py     # Amount, merchant, status, date extraction utilities
├── src/categorizer.py    # Merchant → Category mapping (15 categories)
├── src/analyzer.py       # Statistics computation, insights generation
├── src/dashboard.py      # HTML dashboard generation with Chart.js
├── src/ai_client.py      # OpenRouterClient for AI features
├── src/ai_insights.py    # AI insight generation helpers
└── src/rule_builder.py   # Interactive CLI for custom rule creation
```

## Key Design Decisions

1. **No required dependencies**: Core functionality uses only Python standard library
2. **Optional AI**: AI features are opt-in, disabled by default
3. **Fallback pattern**: AI extraction falls back to regex if it fails
4. **Rule-based architecture**: All providers defined as configurable rule dicts
5. **Privacy-first**: All processing is local, no data sent externally (except optional AI)

## Common Tasks

### Adding a New Payment Provider

1. Add a new entry to `PAYMENT_RULES` in `src/rules.py`:
```python
'new_provider': {
    'name': 'Display Name',
    'sender_patterns': ['domain.com'],
    'subject_patterns': [r'regex.*₹([\d,]+)'],
    'amount_patterns': [r'₹\s*([\d,]+(?:\.\d{2})?)'],
    'amount_source': 'subject',  # or 'body', 'html'
    'merchant_from': 'body',     # or 'subject', 'sender', 'fixed'
    'merchant_patterns': [r'(?:to|at)\s+([A-Za-z]+)'],
    'status': 'success',
    'priority': 2
}
```

### Adding a New Category

1. Add patterns to `CATEGORY_PATTERNS` in `src/categorizer.py`:
```python
'New Category': [
    r'pattern1', r'pattern2', r'keyword'
]
```

### Modifying the Dashboard

The dashboard is generated in `src/dashboard.py` using f-string templates. Key sections:
- `_build_html()`: Main template with CSS and JS
- `_build_table_rows()`: Transaction table generation
- `_build_ai_insights_section()`: AI insights display
- Chart.js for visualizations (category, source, monthly charts)

### Working with AI Features

The AI client (`src/ai_client.py`) provides:
- `extract_payment()`: Extract amount/merchant from email
- `categorize_merchant()`: Categorize a single merchant
- `categorize_merchants_batch()`: Batch categorization
- `generate_insights()`: Generate spending insights
- `suggest_rule()`: Generate parsing rule from samples

## Testing

```bash
# Run all tests
python -m unittest tests.test_ai_features -v

# Run specific test class
python -m unittest tests.test_ai_features.TestParserWithAI -v
```

## Code Style

- Use type hints for function signatures
- Docstrings for all public functions
- Keep functions focused and small
- Prefer explicit over implicit
- Handle errors gracefully with fallbacks

## File Locations

- **Settings**: `config/settings.yaml`
- **Custom rules**: `config/custom_rules.yaml` or `config/<name>_rule.yaml`
- **Output**: `output/dashboard_<timestamp>.html`
- **Tests**: `tests/test_ai_features.py`

## Environment Variables

- `OPENROUTER_API_KEY`: API key for AI features

## Common Commands

```bash
# Basic run
python run.py path/to/mail.mbox

# With AI
python run.py mail.mbox --ai-enabled --ai-key sk-or-xxx

# Interactive rule builder
python run.py --build-rule

# Run tests
python -m unittest tests.test_ai_features -v

# Check syntax
python -m py_compile run.py src/*.py
```
