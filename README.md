# Email Payment Insights

Visualize your spending from payment notification emails. Supports multiple banks, UPI apps, and e-commerce platforms. Now with optional AI-powered extraction and insights.

## Features

- **Rule-based Parsing**: 16 built-in providers with regex extraction
- **AI-Enhanced Mode**: Optional OpenRouter integration for smarter extraction
- **Interactive Dashboard**: Charts, filters, and transaction tables
- **Custom Rules**: Add your own providers via YAML or interactive builder
- **Privacy-First**: All processing happens locally on your machine

## Supported Sources

| Category | Providers |
|----------|-----------|
| **Banks** | HDFC, ICICI, SBI, Axis, Kotak |
| **Payment Gateways** | Razorpay |
| **UPI Apps** | PhonePe, Paytm, Google Pay |
| **E-commerce** | Amazon, Flipkart, Swiggy, Zomato |
| **Transport** | Uber, Ola |
| **Generic** | Any email with ₹/Rs./INR amounts |

## Quick Start

1. **Export Gmail via Google Takeout**
   - Go to [takeout.google.com](https://takeout.google.com)
   - Select only "Mail"
   - Export and download the mbox file

2. **Run the tool**
   ```bash
   python run.py path/to/All\ mail\ Including\ Spam\ and\ Trash.mbox
   ```

3. **Open the dashboard**
   ```bash
   open output/dashboard.html
   ```

## Usage

```bash
# Basic usage - auto-detect all providers
python run.py your.mbox

# Filter by specific providers
python run.py your.mbox --providers razorpay,hdfc,icici

# Compare spending before/after a date
python run.py your.mbox --cutoff-date 2024-01-01

# Custom output directory
python run.py your.mbox --output ./my-reports

# Use custom parsing rules
python run.py your.mbox --rules config/my_rules.yaml

# Export as JSON (for further analysis)
python run.py your.mbox --json

# Verbose output
python run.py your.mbox -v
```

## AI-Enhanced Mode

Enable AI-powered features for smarter extraction, categorization, and insights using OpenRouter.

### Setup

1. Get an API key from [openrouter.ai](https://openrouter.ai)
2. Run with AI enabled:

```bash
# Via command line
python run.py your.mbox --ai-enabled --ai-key sk-or-v1-xxx

# Via environment variable
export OPENROUTER_API_KEY=sk-or-v1-xxx
python run.py your.mbox --ai-enabled

# Via settings file
python run.py your.mbox --settings config/settings.yaml
```

### AI Features

| Feature | Description |
|---------|-------------|
| **Extraction** | AI extracts amounts and merchants from emails that regex might miss |
| **Categorization** | Better categorization of new/unusual merchants |
| **Insights** | Natural language spending analysis and recommendations |

```bash
# Enable all AI features (default)
python run.py your.mbox --ai-enabled

# Enable only specific features
python run.py your.mbox --ai-enabled --ai-features insights
python run.py your.mbox --ai-enabled --ai-features extraction,categorization

# Use a different model
python run.py your.mbox --ai-enabled --ai-model anthropic/claude-3.5-sonnet
```

### Configuration File

Create `config/settings.yaml`:

```yaml
ai:
  enabled: true
  api_key: "sk-or-v1-xxx"  # Or use OPENROUTER_API_KEY env var
  model: anthropic/claude-3-haiku

  features:
    extraction: true
    categorization: true
    insights: true

  fallback_to_regex: true  # Use regex if AI fails

display:
  show_ai_badge: true  # Show AI badge on AI-extracted data
```

## Interactive Rule Builder

Create custom rules without writing regex:

```bash
# Launch interactive builder
python run.py --build-rule

# With AI assistance (generates patterns from samples)
python run.py --build-rule --ai-enabled --ai-key sk-or-v1-xxx
```

The builder will:
1. Ask for provider name and sender domains
2. Collect sample email subjects
3. Generate regex patterns (with AI if enabled)
4. Save to a YAML file

## Dashboard Features

- **Overview Stats**: Total spending, transaction count, averages
- **AI Analysis**: AI-generated spending insights (when enabled)
- **Spending by Category**: Food, Shopping, Transport, Bills, etc.
- **Spending by Source**: Bank vs UPI vs Payment gateway breakdown
- **Monthly Trend**: Visualize spending patterns over time
- **Top Merchants**: See where you spend the most
- **Date Comparison**: Compare before/after a cutoff date
- **Transaction Table**: Searchable, filterable, sortable list
- **AI Badges**: Visual indicators for AI-extracted data

## Custom Rules

Add your own payment providers by creating a YAML file:

```yaml
# config/my_rules.yaml
my_bank:
  name: "My Custom Bank"
  sender_patterns:
    - "mybank.com"
  subject_patterns:
    - "Transaction Alert.*₹([\\d,]+)"
  amount_patterns:
    - "₹\\s*([\\d,]+(?:\\.\\d{2})?)"
  amount_source: subject
  merchant_from: body
  merchant_patterns:
    - "(?:to|at)\\s+([A-Za-z0-9][A-Za-z0-9\\s&\\-\\.]+)"
  status: success
  priority: 2
```

Then use it:
```bash
python run.py your.mbox --rules config/my_rules.yaml
```

## Privacy

- **100% Local**: All processing happens on your machine
- **Optional AI**: AI features are opt-in and disabled by default
- **No Data Storage**: AI requests don't store your data (per OpenRouter policy)
- **Gitignored Output**: Dashboard files are excluded from git

## Project Structure

```
email-payment-insights/
├── run.py              # CLI entry point
├── src/
│   ├── parser.py       # Rule-based email parser (+ AI extraction)
│   ├── rules.py        # Built-in rules for 16 providers
│   ├── extractors.py   # Amount/merchant extraction
│   ├── categorizer.py  # Merchant → Category mapping (+ AI)
│   ├── analyzer.py     # Statistics computation
│   ├── dashboard.py    # HTML generation (+ AI insights section)
│   ├── ai_client.py    # OpenRouter API client
│   ├── ai_insights.py  # AI insight generation
│   └── rule_builder.py # Interactive rule creation
├── config/
│   ├── settings.yaml   # AI and display configuration
│   └── custom_rules.yaml
├── tests/
│   └── test_ai_features.py
├── output/             # Generated dashboards
├── requirements.txt
└── README.md
```

## Requirements

- Python 3.7+
- No required dependencies (standard library only)

Optional dependencies:
```bash
pip install pyyaml    # For custom rules and settings
pip install requests  # For AI features
```

## Running Tests

```bash
python -m unittest tests.test_ai_features -v
```

## License

MIT
