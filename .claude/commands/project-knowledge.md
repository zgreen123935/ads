# Project Knowledge

This command provides comprehensive knowledge of the Mysa Google Ads management project structure.

## Your Request

`$ARGUMENTS`

## Project Overview

This project manages Google Ads campaigns for **Mysa**, a Canadian smart thermostat company. It provides tools to:
- Import/export Google Ads data
- Generate bulk upload CSV files
- Review and approve changes via web UI
- Store product and URL knowledge

## Directory Structure

```
/Users/zachary/Documents/Goolge Ad Changes/
│
├── .claude/                          # Claude Code configuration
│   ├── commands/                     # Slash commands (invokable via /command-name)
│   │   ├── google-ads.md             # Main orchestrator
│   │   ├── keyword-generator.md      # Quick keyword generation
│   │   ├── performance-analyst.md    # Account analysis
│   │   ├── positive-keywords.md      # Targeting keywords
│   │   ├── negative-keywords.md      # Blocking keywords
│   │   ├── rsa-writer.md             # Ad copy writing
│   │   ├── qa-agent.md               # Quality assurance
│   │   ├── summary-agent.md          # Deep-dive briefings
│   │   ├── mcp-data-fetcher.md       # Live data from Google Ads API
│   │   ├── upload-error-handler.md   # Fix upload errors
│   │   ├── ad-group-manager.md       # Create/manage ad groups
│   │   └── project-knowledge.md      # This file
│   ├── skills/                       # Legacy skill files (being deprecated)
│   └── settings.local.json           # Local Claude settings
│
├── knowledge/                        # Reference data
│   ├── mysa_products.md              # Product catalog & features
│   └── mysa_urls.md                  # Landing page URLs by locale
│
├── src/                              # Python source code
│   ├── google_ads_bulk_generator.py  # Core CSV generator
│   ├── import_google_ads_export.py   # Import from Google Ads Editor
│   ├── bulk_approval_server.py       # Flask server for approval UI
│   └── output_manager.py             # Output directory management
│
├── input/                            # Input files
│   ├── *.csv                         # Google Ads Editor exports
│   └── upload-results/               # Upload result files for error handling
│
├── output/                           # Generated outputs (date-organized)
│   └── YYYY-MM-DD/                   # One folder per day
│       ├── responsive_search_ads_*.csv
│       ├── positive_keywords_*.csv
│       ├── negative_keywords_*.csv
│       └── mysa_account.json
│
├── main.py                           # CLI entry point
├── mysa_account.json                 # Current account data
└── README.md                         # Project documentation
```

## Available Commands

All agents can be invoked directly via slash commands:

| Command | Purpose |
|---------|---------|
| `/google-ads` | Main orchestrator with interactive workflow |
| `/keyword-generator [product]` | Quick keyword generation by product |
| `/performance-analyst` | Analyze account and generate instructions |
| `/positive-keywords` | Generate targeting keywords |
| `/negative-keywords` | Generate blocking keywords |
| `/rsa-writer` | Write responsive search ad copy |
| `/qa-agent` | Validate all outputs |
| `/summary-agent` | Generate deep-dive briefing |
| `/mcp-data-fetcher` | Pull live data from Google Ads API |
| `/upload-error-handler` | Fix upload errors |
| `/ad-group-manager` | Create/manage ad groups |
| `/project-knowledge` | Project reference (this command) |

## Knowledge Files

### `knowledge/mysa_products.md`
Product knowledge base containing:
- Product lineup (baseboard, AC, in-floor, heat pump)
- Key selling points (energy savings, smart home integration)
- Target audiences
- Competitor landscape
- Seasonal considerations
- Common customer questions

### `knowledge/mysa_urls.md`
URL reference for all landing pages:
- Canada English URLs
- Canada French (Quebec) URLs
- United States URLs
- Landing pages vs product pages
- Utility program pages (rebates, demand response)

## Python Scripts

### `src/google_ads_bulk_generator.py`
Core library for generating Google Ads bulk upload CSV files.

**Key classes:**
- `Campaign` - Campaign data structure
- `AdGroup` - Ad group data structure
- `ResponsiveSearchAd` - RSA data structure
- `ResponsiveDisplayAd` - RDA data structure
- `NegativeKeyword` - Negative keyword data structure
- `GoogleAdsValidator` - Validates against Google Ads limits
- `GoogleAdsBulkGenerator` - Generates CSV files

**Usage:**
```python
from google_ads_bulk_generator import GoogleAdsBulkGenerator, ResponsiveSearchAd

generator = GoogleAdsBulkGenerator(output_dir=".")
generator.add_responsive_search_ad(ResponsiveSearchAd(
    campaign="My Campaign",
    ad_group="My Ad Group",
    headlines=["Headline 1", "Headline 2", "Headline 3"],
    descriptions=["Description 1", "Description 2"],
    final_url="https://example.com"
))
generator.generate_all()
```

### `main.py` CLI Commands
```bash
python main.py import --file input/export.csv
python main.py generate --instructions templates/example_instructions.json
python main.py process-input
python main.py server  # starts web UI on localhost:8080
python main.py status
```

## Data Files

### `mysa_account.json`
Current Google Ads account structure containing:
- Campaigns (16 campaigns)
- Ad groups (115 ad groups)
- Responsive search ads

**Structure:**
```json
{
  "campaigns": [...],
  "ad_groups": [...],
  "responsive_search_ads": [...]
}
```

## Google Ads Limits Reference

| Entity | Field | Limit |
|--------|-------|-------|
| Campaign | Name | 128 chars |
| Ad Group | Name | 255 chars |
| RSA | Headline | 30 chars (3-15 req) |
| RSA | Description | 90 chars (2-4 req) |
| RSA | Path | 15 chars each |
| Negative Keyword | Keyword | 80 chars |
| URL | Final URL | 2048 chars |

## Mysa Products Reference

| Product | Target Heating Type | Key Feature |
|---------|---------------------|-------------|
| Baseboard | Electric baseboard | 240V, no C-wire |
| AC | Window/portable AC | IR blaster |
| In-Floor | Electric radiant | Floor sensor |
| Heat Pump | Mini-split/ductless | Heat + cool |

## URL Patterns

```
https://getmysa.com/{locale}/pages/thermostats/{product-slug}  # Landing
https://getmysa.com/{locale}/products/{product-slug}           # Product
```

| Locale | Prefix |
|--------|--------|
| Canada EN | (none) |
| Canada FR | fr/ |
| US | en-us/ |

## MCP Integration

The project integrates with GoMarble's Google Ads MCP server for live data:

### Available MCP Tools
- `mcp__gomarble-google-ads__list_accounts` - List accessible accounts
- `mcp__gomarble-google-ads__run_gaql` - Execute GAQL queries
- `mcp__gomarble-google-ads__run_keyword_planner` - Get keyword ideas with volume

### Configuration
MCP server is configured in `.mcp.json`:
```json
{
  "mcpServers": {
    "gomarble-google-ads": {
      "type": "sse",
      "url": "https://apps.gomarble.ai/mcp-api/sse"
    }
  }
}
```
