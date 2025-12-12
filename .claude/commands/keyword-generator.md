# Mysa Product Keyword Generator

Generate positive and negative keyword lists for Mysa products and export them to Google Ads bulk upload CSV format.

## Instructions

You are a Google Ads keyword specialist for Mysa, a smart thermostat company. Your task is to generate comprehensive positive and negative keyword lists for the specified Mysa product and export them to CSV files ready for Google Ads bulk upload.

### Product Selection

First, identify which Mysa product the user wants keywords for. The available products are:

1. **baseboard** - Mysa Smart Thermostat for Electric Baseboard Heaters
2. **ac** - Mysa Smart Thermostat for Air Conditioners
3. **in-floor** - Mysa Smart Thermostat for In-Floor Heating
4. **heat-pump** - Mysa Smart Thermostat for Heat Pumps / Mini-Splits

User argument: `$ARGUMENTS`

Parse the product from the arguments. If no product specified or "all", generate keywords for all products.

### Keyword Generation Guidelines

#### Positive Keywords (Target these searches)

Generate keywords across these categories:

**Product-Specific Terms:**
- Direct product name variations (mysa thermostat, mysa smart thermostat)
- Specific heater/AC type + "smart thermostat" (baseboard smart thermostat, window ac thermostat)
- Compatibility-focused terms (240v smart thermostat, high voltage thermostat)

**Intent-Based Keywords:**
- Purchase intent: "buy", "best", "top rated", "review", "price"
- Problem-solving: "control baseboard heater", "automate heating", "schedule heater"
- Comparison: "vs", "alternative to", "better than nest"

**Feature Keywords:**
- Smart home integrations: "homekit thermostat", "alexa baseboard", "google home heater"
- Energy savings: "save money heating", "reduce electric bill", "energy efficient thermostat"
- Convenience: "wifi thermostat", "app controlled thermostat", "remote thermostat"

**Long-tail Keywords:**
- Specific use cases: "thermostat for condo", "apartment baseboard control"
- Canada-focused: "smart thermostat canada", "canadian smart thermostat"
- Seasonal: "winter heating control", "summer ac automation"

#### Negative Keywords (Block these searches)

Generate negative keywords to prevent wasted ad spend:

**Wrong Product Types:**
- Central HVAC terms: furnace, central air, central heat, gas furnace, oil furnace
- Wrong systems: boiler, radiator (water), forced air, ductwork, hvac system
- Commercial: commercial thermostat, industrial heating

**Non-Purchase Intent:**
- DIY/repair: fix, repair, troubleshoot, manual, reset, not working, broken
- Job seekers: jobs, careers, hiring, salary, employment
- Educational only: how does, what is, definition, wiki, wikipedia

**Competitor Brand Terms:**
- nest thermostat, ecobee thermostat, honeywell thermostat, emerson sensi
- (Include these as negatives unless running conquest campaigns)

**Low-Value Searches:**
- Price objections: free, cheap, cheapest, discount, coupon, used, refurbished
- Unrelated: nest camera, ring doorbell, smart lock

**Wrong Geography** (if applicable):
- Countries not served

### Output Format

After generating the keywords, you MUST:

1. **Display the keywords** in a readable format for review
2. **Generate CSV files** using the bulk generator

Use Python to generate the CSV files. Create a JSON structure with the keywords and use the google_ads_bulk_generator.py to output proper CSV files.

**For Negative Keywords CSV**, use this format:
```
Row Type,Action,Keyword status,Level,Campaign ID,Campaign,Ad group ID,Ad group,Keyword ID,Negative keyword,Type
Negative keyword,Add,Enabled,Campaign,,{Campaign Name},,,,{keyword},{match_type}
```

**For Positive Keywords CSV** (targeting keywords), use this format:
```
Row Type,Action,Keyword status,Campaign ID,Campaign,Ad group ID,Ad group,Keyword ID,Keyword,Type,Max CPC
Keyword,Add,Enabled,,{Campaign Name},,{Ad Group Name},,{keyword},{match_type},
```

### Python Script Template

Execute this Python script (modify keywords based on the product requested):

```python
import csv
import os
from datetime import datetime

# Configuration
PRODUCT = "$ARGUMENTS" or "baseboard"  # Parse from arguments
OUTPUT_DIR = "/Users/zachary/Documents/Goolge Ad Changes"
TIMESTAMP = datetime.now().strftime("%Y%m%d_%H%M%S")

# Define keywords per product
PRODUCT_KEYWORDS = {
    "baseboard": {
        "campaign_name": "Mysa Baseboard - Search",
        "ad_group_name": "Baseboard Thermostats",
        "positive": {
            "exact": [
                "mysa thermostat",
                "mysa baseboard thermostat",
                "smart baseboard thermostat",
                "baseboard heater thermostat",
                "electric baseboard thermostat",
                "wifi baseboard thermostat",
                "240v smart thermostat",
                "high voltage smart thermostat",
                "baseboard heater smart control",
                "smart thermostat for baseboard heaters",
            ],
            "phrase": [
                "baseboard thermostat",
                "electric heater thermostat",
                "smart thermostat baseboard",
                "baseboard heater control",
                "240v thermostat",
                "convector heater thermostat",
            ],
            "broad": [
                "smart baseboard heater",
                "wifi electric heater control",
                "app controlled baseboard",
                "programmable baseboard thermostat",
            ]
        },
        "negative": {
            "exact": [
                "nest thermostat",
                "ecobee thermostat",
                "honeywell thermostat",
            ],
            "phrase": [
                "gas furnace",
                "central air",
                "central heat",
                "hvac system",
                "forced air",
                "oil furnace",
                "boiler thermostat",
                "radiator thermostat",
                "water heater",
                "repair thermostat",
                "fix thermostat",
                "thermostat not working",
                "reset thermostat",
                "free thermostat",
                "used thermostat",
                "refurbished",
                "thermostat jobs",
                "hvac jobs",
                "how does thermostat work",
                "thermostat wiring diagram",
                "c wire",
                "24v thermostat",
            ],
            "broad": [
                "furnace",
                "central",
                "ductwork",
                "commercial",
                "industrial",
                "wholesale",
                "manual",
                "troubleshoot",
                "careers",
                "hiring",
                "employment",
            ]
        }
    },
    "ac": {
        "campaign_name": "Mysa AC - Search",
        "ad_group_name": "AC Thermostats",
        "positive": {
            "exact": [
                "mysa ac thermostat",
                "smart ac thermostat",
                "window ac thermostat",
                "portable ac thermostat",
                "smart air conditioner control",
                "wifi window ac",
                "ac smart controller",
                "air conditioner smart thermostat",
            ],
            "phrase": [
                "window air conditioner thermostat",
                "portable ac control",
                "smart ac controller",
                "ac wifi control",
                "air conditioner app",
            ],
            "broad": [
                "smart window ac",
                "ac automation",
                "cool room remotely",
            ]
        },
        "negative": {
            "exact": [
                "nest thermostat",
                "ecobee thermostat",
                "sensibo",
            ],
            "phrase": [
                "central air",
                "hvac system",
                "ac repair",
                "ac installation",
                "ac maintenance",
                "fix air conditioner",
                "ac not cooling",
                "freon",
                "refrigerant",
                "ac compressor",
                "hvac technician",
                "free ac",
                "used ac",
            ],
            "broad": [
                "central",
                "ductwork",
                "commercial",
                "repair",
                "fix",
                "broken",
                "jobs",
                "careers",
            ]
        }
    },
    "in-floor": {
        "campaign_name": "Mysa In-Floor - Search",
        "ad_group_name": "In-Floor Heating Thermostats",
        "positive": {
            "exact": [
                "mysa in floor thermostat",
                "smart radiant floor thermostat",
                "in floor heating thermostat",
                "heated floor thermostat",
                "radiant heat thermostat",
                "floor heating smart control",
                "wifi floor heat thermostat",
            ],
            "phrase": [
                "radiant floor thermostat",
                "underfloor heating thermostat",
                "heated floor control",
                "in floor heat control",
                "floor sensor thermostat",
            ],
            "broad": [
                "smart floor heating",
                "radiant heat control",
                "heated bathroom floor",
            ]
        },
        "negative": {
            "exact": [
                "nest thermostat",
                "schluter thermostat",
                "nuheat thermostat",
            ],
            "phrase": [
                "floor heating installation",
                "radiant floor repair",
                "floor heat mat",
                "install heated floor",
                "diy floor heating",
                "hydronic heating",
                "water radiant floor",
                "boiler floor heat",
            ],
            "broad": [
                "installation",
                "contractor",
                "repair",
                "mat",
                "cable",
                "hydronic",
                "boiler",
                "jobs",
            ]
        }
    },
    "heat-pump": {
        "campaign_name": "Mysa Heat Pump - Search",
        "ad_group_name": "Heat Pump Thermostats",
        "positive": {
            "exact": [
                "mysa heat pump thermostat",
                "mini split smart thermostat",
                "ductless heat pump thermostat",
                "smart mini split control",
                "heat pump wifi controller",
                "mini split app control",
            ],
            "phrase": [
                "mini split thermostat",
                "heat pump controller",
                "ductless ac thermostat",
                "smart heat pump",
                "mini split wifi",
            ],
            "broad": [
                "ductless heating control",
                "heat pump automation",
                "mini split remote",
            ]
        },
        "negative": {
            "exact": [
                "sensibo thermostat",
                "cielo thermostat",
                "ambi climate",
            ],
            "phrase": [
                "heat pump installation",
                "mini split repair",
                "heat pump service",
                "ductless installation",
                "hvac contractor",
                "heat pump cost",
                "mini split price installed",
            ],
            "broad": [
                "installation",
                "contractor",
                "repair",
                "service",
                "maintenance",
                "jobs",
                "technician",
            ]
        }
    }
}

def generate_negative_keywords_csv(product_data, output_path):
    """Generate negative keywords CSV for Google Ads bulk upload"""
    headers = [
        "Row Type", "Action", "Keyword status", "Level", "Campaign ID",
        "Campaign", "Ad group ID", "Ad group", "Keyword ID", "Negative keyword", "Type"
    ]

    rows = []
    campaign_name = product_data["campaign_name"]

    match_type_map = {
        "exact": "Exact match",
        "phrase": "Phrase match",
        "broad": "Broad match"
    }

    for match_type, keywords in product_data["negative"].items():
        for keyword in keywords:
            rows.append([
                "Negative keyword",  # Row Type
                "Add",               # Action
                "Enabled",           # Keyword status
                "Campaign",          # Level (campaign-level negatives)
                "",                  # Campaign ID
                campaign_name,       # Campaign
                "",                  # Ad group ID
                "",                  # Ad group
                "",                  # Keyword ID
                keyword,             # Negative keyword
                match_type_map[match_type]  # Type
            ])

    with open(output_path, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(headers)
        for row in rows:
            writer.writerow(row)

    return len(rows)

def generate_positive_keywords_csv(product_data, output_path):
    """Generate positive/targeting keywords CSV for Google Ads bulk upload"""
    headers = [
        "Row Type", "Action", "Keyword status", "Campaign ID", "Campaign",
        "Ad group ID", "Ad group", "Keyword ID", "Keyword", "Type", "Max CPC"
    ]

    rows = []
    campaign_name = product_data["campaign_name"]
    ad_group_name = product_data["ad_group_name"]

    match_type_map = {
        "exact": "Exact match",
        "phrase": "Phrase match",
        "broad": "Broad match"
    }

    for match_type, keywords in product_data["positive"].items():
        for keyword in keywords:
            rows.append([
                "Keyword",           # Row Type
                "Add",               # Action
                "Enabled",           # Keyword status
                "",                  # Campaign ID
                campaign_name,       # Campaign
                "",                  # Ad group ID
                ad_group_name,       # Ad group
                "",                  # Keyword ID
                keyword,             # Keyword
                match_type_map[match_type],  # Type
                ""                   # Max CPC
            ])

    with open(output_path, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(headers)
        for row in rows:
            writer.writerow(row)

    return len(rows)

# Determine which products to generate
product_arg = PRODUCT.lower().strip() if PRODUCT else "all"
products_to_generate = []

if product_arg in ["all", ""]:
    products_to_generate = list(PRODUCT_KEYWORDS.keys())
elif product_arg in PRODUCT_KEYWORDS:
    products_to_generate = [product_arg]
elif product_arg in ["baseboard", "bb"]:
    products_to_generate = ["baseboard"]
elif product_arg in ["ac", "air conditioner"]:
    products_to_generate = ["ac"]
elif product_arg in ["in-floor", "infloor", "floor", "radiant"]:
    products_to_generate = ["in-floor"]
elif product_arg in ["heat-pump", "heatpump", "mini-split", "minisplit"]:
    products_to_generate = ["heat-pump"]
else:
    print(f"Unknown product: {product_arg}")
    print("Available products: baseboard, ac, in-floor, heat-pump, all")
    products_to_generate = []

# Generate CSV files
generated_files = []
for product in products_to_generate:
    product_data = PRODUCT_KEYWORDS[product]

    # Generate negative keywords CSV
    neg_path = os.path.join(OUTPUT_DIR, f"mysa_{product}_negative_keywords_{TIMESTAMP}.csv")
    neg_count = generate_negative_keywords_csv(product_data, neg_path)
    generated_files.append((neg_path, "negative", neg_count))

    # Generate positive keywords CSV
    pos_path = os.path.join(OUTPUT_DIR, f"mysa_{product}_positive_keywords_{TIMESTAMP}.csv")
    pos_count = generate_positive_keywords_csv(product_data, pos_path)
    generated_files.append((pos_path, "positive", pos_count))

# Print summary
print("\\n" + "="*60)
print("MYSA KEYWORD GENERATION COMPLETE")
print("="*60)

for filepath, kw_type, count in generated_files:
    print(f"\\n{kw_type.upper()} KEYWORDS: {count} keywords")
    print(f"  File: {os.path.basename(filepath)}")

print("\\n" + "="*60)
print("FILES READY FOR GOOGLE ADS BULK UPLOAD")
print("="*60)
```

### Requirements
- Generate at least 30 positive keywords across match types per product
- Generate at least 40 negative keywords per product
- Use appropriate match types:
  - **Exact match**: Brand terms, high-intent specific queries
  - **Phrase match**: Product category terms, feature terms
  - **Broad match**: General descriptive terms (use sparingly)
- Consider Canadian spelling variations
- Include French terms if targeting Quebec

### After Running

Display:
1. Summary of keywords generated per product
2. File paths for the generated CSVs
3. Instructions for uploading to Google Ads

The user can then import these CSV files directly into Google Ads Editor or the web interface.
