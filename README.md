# Email Payment Insights

Visualize your spending from payment notification emails. Supports multiple banks, UPI apps, and e-commerce platforms.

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

## Dashboard Features

- **Overview Stats**: Total spending, transaction count, averages
- **Spending by Category**: Food, Shopping, Transport, Bills, etc.
- **Spending by Source**: Bank vs UPI vs Payment gateway breakdown
- **Monthly Trend**: Visualize spending patterns over time
- **Top Merchants**: See where you spend the most
- **Date Comparison**: Compare before/after a cutoff date
- **Transaction Table**: Searchable, filterable, sortable list
- **Filter by Source/Category/Status**: Drill down into specific transactions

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
- **No External Calls**: No data sent anywhere
- **No Dependencies**: Core functionality uses only Python standard library
- **Gitignored Output**: Dashboard files are excluded from git

## Project Structure

```
email-payment-insights/
├── run.py              # CLI entry point
├── src/
│   ├── parser.py       # Generic rule-based email parser
│   ├── rules.py        # Built-in rules for 15+ providers
│   ├── extractors.py   # Amount/merchant extraction
│   ├── categorizer.py  # Merchant → Category mapping
│   ├── analyzer.py     # Statistics computation
│   └── dashboard.py    # HTML generation
├── config/
│   └── custom_rules.yaml   # Example custom rules
├── output/             # Generated dashboards
├── requirements.txt    # Optional: pyyaml for custom rules
└── README.md
```

## Requirements

- Python 3.7+
- No required dependencies (standard library only)
- Optional: `pyyaml` for custom rules support

## License

MIT
