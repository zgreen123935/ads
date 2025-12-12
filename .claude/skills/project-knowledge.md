# Project Knowledge - Google Ads Management System

This skill provides comprehensive knowledge of the Mysa Google Ads management project structure.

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
│   ├── commands/                     # Slash commands
│   │   └── keyword-generator.md      # /keyword-generator command
│   ├── skills/                       # Agent skills (this directory)
│   │   ├── google-ads-orchestrator.md
│   │   ├── performance-analyst.md
│   │   ├── positive-keywords.md
│   │   ├── negative-keywords.md
│   │   ├── rsa-writer.md
│   │   └── project-knowledge.md
│   └── settings.local.json           # Local Claude settings
│
├── knowledge/                        # Reference data
│   ├── mysa_products.md              # Product catalog & features
│   └── mysa_urls.md                  # Landing page URLs by locale
│
├── google_ads_bulk_generator.py      # Core CSV generator
├── import_google_ads_export.py       # Import from Google Ads Editor
├── bulk_approval_server.py           # Flask server for approval UI
├── bulk_approval_ui.html             # Web interface for reviewing changes
├── mysa_account.json                 # Current account data
│
├── *_template.csv                    # Google Ads bulk upload templates
│   ├── campaign_template.csv
│   ├── ad_group_template.csv
│   ├── responsive_search_ad_template.csv
│   ├── responsive_display_ad_template.csv
│   └── ad_group_negative_keyword_template.csv
│
├── example_instructions.json         # Example bulk generator input
│
└── Mysa++*.csv                       # Raw Google Ads exports
```

## File Descriptions

### Configuration Files

#### `.claude/commands/keyword-generator.md`
A slash command that generates positive and negative keywords for Mysa products.
- Usage: `/keyword-generator [product]`
- Products: baseboard, ac, in-floor, heat-pump, all
- Outputs: CSV files for Google Ads bulk upload

#### `.claude/skills/*.md`
Agent skill definitions for specialized Google Ads tasks:
- `google-ads-orchestrator.md` - Main coordinator for all agents
- `performance-analyst.md` - Analyzes campaign performance
- `positive-keywords.md` - Generates targeting keywords
- `negative-keywords.md` - Generates blocking keywords
- `rsa-writer.md` - Writes responsive search ad copy

### Knowledge Files

#### `knowledge/mysa_products.md`
Product knowledge base containing:
- Product lineup (baseboard, AC, in-floor, heat pump)
- Key selling points (energy savings, smart home integration)
- Target audiences
- Competitor landscape
- Seasonal considerations
- Common customer questions

#### `knowledge/mysa_urls.md`
URL reference for all landing pages:
- Canada English URLs
- Canada French (Quebec) URLs
- United States URLs
- Landing pages vs product pages
- Utility program pages (rebates, demand response)

### Python Scripts

#### `google_ads_bulk_generator.py`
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

**CLI usage:**
```bash
python google_ads_bulk_generator.py -i instructions.json -o ./output
python google_ads_bulk_generator.py --example  # Generate example
python google_ads_bulk_generator.py -i input.json --validate-only
```

#### `import_google_ads_export.py`
Imports CSV/TSV exports from Google Ads Editor.

**Key class:**
- `GoogleAdsImporter` - Parses exports and converts to JSON

**Usage:**
```bash
python import_google_ads_export.py --file export.csv -o mysa_account.json
```

#### `bulk_approval_server.py`
Flask server that serves the approval web UI.

**Endpoints:**
- `/` - Serves the HTML UI
- `/api/load` - Load JSON data
- `/api/save` - Save approved changes

**Usage:**
```bash
python bulk_approval_server.py
# Opens http://localhost:5000
```

### Data Files

#### `mysa_account.json`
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

#### `example_instructions.json`
Example input file for the bulk generator showing the expected format.

#### `Mysa++*.csv`
Raw export from Google Ads Editor containing all account data.

### Template Files

CSV templates showing the exact column structure for Google Ads bulk uploads:

- `campaign_template.csv` - Campaign columns
- `ad_group_template.csv` - Ad group columns
- `responsive_search_ad_template.csv` - RSA columns (15 headlines, 4 descriptions)
- `responsive_display_ad_template.csv` - RDA columns
- `ad_group_negative_keyword_template.csv` - Negative keyword columns

## Common Workflows

### 1. Analyze Current Account
```
1. Read mysa_account.json
2. Use performance-analyst skill to analyze
3. Generate recommendations report
```

### 2. Update Keywords for an Ad Group
```
1. Identify target campaign/ad group in mysa_account.json
2. Read product knowledge from knowledge/mysa_products.md
3. Use positive-keywords skill to generate targeting keywords
4. Use negative-keywords skill to generate blocking keywords
5. Generate CSV files using google_ads_bulk_generator.py
```

### 3. Create New RSAs
```
1. Read product knowledge and URLs
2. Use rsa-writer skill to create ad copy
3. Validate against Google Ads limits
4. Generate CSV using google_ads_bulk_generator.py
```

### 4. Review Changes
```
1. Start bulk_approval_server.py
2. Load generated JSON in web UI
3. Review and approve changes
4. Export approved changes to CSV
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
