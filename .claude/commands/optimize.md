# Full Optimization Workflow

This command chains the entire optimization workflow together automatically. It runs all agents in sequence, validates outputs, and generates ready-to-upload CSV files.

## Your Request

`$ARGUMENTS`

---

## AUTOMATED WORKFLOW

When invoked, this command will automatically execute the following workflow:

```
┌─────────────────────────────────────────────────────────────────┐
│                     FULL OPTIMIZATION FLOW                       │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│  STEP 1: Performance Analyst                                     │
│          (/performance-analyst)                                  │
│                                                                  │
│          • Reads mysa_account.json                              │
│          • Analyzes campaigns & ad groups                        │
│          • Identifies gaps & opportunities                       │
│          • Generates instructions for all downstream agents      │
│                                                                  │
│                            │                                     │
│            ┌───────────────┼───────────────┐                    │
│            │               │               │                    │
│            ▼               ▼               ▼                    │
│                                                                  │
│  STEP 2a: Keyword Agents (run in parallel)                      │
│                                                                  │
│   (/positive-keywords)           (/negative-keywords)           │
│                                                                  │
│   • Generate 30+ keywords        • Generate 40+ negatives       │
│   • Tier 1 & Tier 2              • Ad Group level ONLY          │
│   • Exact & Phrase match         • Block competitors            │
│                                  • Cross-product block          │
│                                                                  │
│          │                              │                       │
│          └──────────┬───────────────────┘                       │
│                     │                                            │
│                     ▼                                            │
│                                                                  │
│  STEP 2b: RSA Writer (AFTER positive-keywords)                  │
│           (/rsa-writer)                                          │
│                                                                  │
│   • RECEIVES keywords from /positive-keywords                   │
│   • Tier 1: Headline 1 = exact keyword (pinned)                 │
│   • Tier 2: Headlines reflect keyword themes                    │
│   • Write 15 headlines, 4 descriptions                          │
│   • Correct URLs for product/country                            │
│                                                                  │
│                     │                                            │
│                     ▼                                            │
│                                                                  │
│  STEP 3: Quality Assurance                                       │
│          (/qa-agent)                                             │
│                                                                  │
│          • Validates ALL character limits                        │
│          • Checks negative keywords are Ad Group level           │
│          • Verifies campaign/ad group names exist                │
│          • Confirms URLs match product/country                   │
│                                                                  │
│              │                           │                      │
│         PASS ▼                      FAIL ▼                      │
│                                                                  │
│  STEP 4: Summary & Output                                        │
│          (/summary-agent)                                        │
│                                                                  │
│          • Executive summary                                     │
│          • Impact analysis                                       │
│          • Risk assessment                                       │
│          • Implementation roadmap                                │
│                                                                  │
│                            │                                     │
│                            ▼                                     │
│                                                                  │
│  STEP 5: Generate CSV Files                                      │
│                                                                  │
│          • positive_keywords_YYYYMMDD.csv                       │
│          • negative_keywords_YYYYMMDD.csv                       │
│          • responsive_search_ads_YYYYMMDD.csv                   │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
```

---

## EXECUTION INSTRUCTIONS

### Step 1: Run Performance Analyst

First, analyze the account to understand what needs to be done:

**Read these files:**
- `/Users/zachary/Documents/Goolge Ad Changes/mysa_account.json`
- `/Users/zachary/Documents/Goolge Ad Changes/knowledge/mysa_products.md`
- `/Users/zachary/Documents/Goolge Ad Changes/knowledge/mysa_urls.md`

**Generate:**
1. Analysis report with findings
2. Specific instructions for each downstream agent in JSON format:
   - `positive_keywords_instructions`
   - `negative_keywords_instructions`
   - `rsa_instructions`

### Step 2a: Run Keyword Agents (can run in parallel)

Based on Performance Analyst output, execute these agents:

#### Positive Keywords Agent
- Follow tier system (Tier 1 = exact match, Tier 2 = phrase match)
- Generate 30+ keywords per ad group
- Output as JSON
- **IMPORTANT: Save output - RSA Writer needs this!**

#### Negative Keywords Agent
- **CRITICAL: All negatives MUST be Ad Group level (NEVER Campaign)**
- Generate 40+ negatives per ad group
- Include competitor blocking, wrong product blocking, cross-product blocking
- Output as JSON

### Step 2b: Run RSA Writer Agent (AFTER Positive Keywords)

**DEPENDENCY:** RSA Writer MUST receive keyword output from Step 2a.

#### RSA Writer Agent
- **INPUT: Keywords from /positive-keywords**
- For Tier 1 ad groups: Headline 1 = exact keyword from positive keywords (pinned)
- For Tier 2 ad groups: Headlines should reflect keyword themes
- Write 10-15 headlines (max 30 chars each)
- Write 4 descriptions (max 90 chars each)
- Use correct URLs for product/country
- Output as JSON

### Step 3: Run QA Agent

Validate ALL outputs against these critical rules:

| Check | Requirement | Severity |
|-------|-------------|----------|
| Negative keyword level | MUST be "Ad group" | BLOCKER |
| Headline length | Max 30 characters | BLOCKER |
| Description length | Max 90 characters | BLOCKER |
| Path length | Max 15 characters | BLOCKER |
| Keyword length | Max 80 characters | BLOCKER |
| Campaign exists | Must match account | ERROR |
| Ad group exists | Must match account | ERROR |
| URL matches product | Correct locale | ERROR |

**If QA fails:** Stop and report issues. Do not proceed to CSV generation.

**If QA passes:** Continue to Step 4.

### Step 4: Run Summary Agent

Generate comprehensive briefing including:
- Executive summary with key metrics
- Changes by ad group with rationale
- Impact analysis (traffic, cost, conversion)
- Risk assessment
- Implementation roadmap
- Monitoring plan

### Step 5: Generate CSV Files

Use the bulk generator to create properly formatted files:

**Output directory:** `/Users/zachary/Documents/Goolge Ad Changes/output/YYYY-MM-DD/`

**Files to generate:**
1. `positive_keywords_YYYYMMDD_HHMMSS.csv`
2. `negative_keywords_YYYYMMDD_HHMMSS.csv`
3. `responsive_search_ads_YYYYMMDD_HHMMSS.csv`

---

## QUICK START

If `$ARGUMENTS` contains a specific request, scope the optimization accordingly:

| Request | Scope |
|---------|-------|
| "optimize baseboard" | Only baseboard ad groups |
| "full optimization" | All campaigns and ad groups |
| "keywords only" | Skip RSA writing |
| "ads only" | Skip keyword generation |
| "CA campaigns" | Only Canada campaigns |
| "US campaigns" | Only US campaigns |

**If no arguments provided:** Ask the user what they want to optimize before proceeding.

---

## DATA FILES REFERENCE

### Input Files
- Account data: `/Users/zachary/Documents/Goolge Ad Changes/mysa_account.json`
- Product knowledge: `/Users/zachary/Documents/Goolge Ad Changes/knowledge/mysa_products.md`
- URL reference: `/Users/zachary/Documents/Goolge Ad Changes/knowledge/mysa_urls.md`

### Output Directory
- Base: `/Users/zachary/Documents/Goolge Ad Changes/output/`
- Today: `/Users/zachary/Documents/Goolge Ad Changes/output/2025-12-12/`

### Agent Commands (for reference)
- `/performance-analyst` - Account analysis
- `/positive-keywords` - Targeting keywords
- `/negative-keywords` - Blocking keywords
- `/rsa-writer` - Ad copy
- `/qa-agent` - Validation
- `/summary-agent` - Briefing

---

## CRITICAL RULES (DO NOT VIOLATE)

1. **Negative keywords MUST be Ad Group level** - Never Campaign level
2. **Headlines MUST be under 30 characters** - Count every single one
3. **Descriptions MUST be under 90 characters** - Count every single one
4. **Always run QA before generating CSVs** - Never skip validation
5. **Always generate Summary for user review** - Don't auto-upload
6. **RSA Writer MUST receive keywords first** - Tier 1 headlines must match exact keywords

---

## EXAMPLE EXECUTION

**User:** `/optimize baseboard campaigns`

**Workflow:**

1. **Performance Analyst runs:**
   ```
   Analyzing baseboard ad groups...
   Found: CA | BB | Phrase, US | BB | Phrase
   Gaps identified:
   - Missing smart home keywords
   - No competitor negatives
   - Only 8 headlines (recommend 15)
   ```

2. **Task agents run in parallel:**
   - Positive Keywords: 45 keywords generated
   - Negative Keywords: 52 negatives generated (all Ad Group level)
   - RSA Writer: 15 headlines, 4 descriptions per ad group

3. **QA Agent validates:**
   ```
   ✓ All negative keywords at Ad Group level
   ✓ All headlines under 30 characters
   ✓ All descriptions under 90 characters
   ✓ All URLs valid
   RESULT: APPROVED
   ```

4. **Summary Agent generates briefing:**
   ```
   EXECUTIVE SUMMARY
   Adding 45 keywords, 52 negatives, and 7 new headlines across 2 ad groups.
   Expected impact: +15% CTR, -20% wasted spend
   ```

5. **CSV files generated:**
   ```
   /output/2025-12-12/positive_keywords_20251212_143022.csv
   /output/2025-12-12/negative_keywords_20251212_143022.csv
   /output/2025-12-12/responsive_search_ads_20251212_143022.csv
   ```

**User reviews Summary, approves, and uploads CSVs to Google Ads Editor.**
