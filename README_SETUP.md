# Deep Research Agent - Setup Guide

A Python-based LinkedIn research automation system with AI-powered lead qualification and enrichment.

## Architecture

The system consists of four main components:

**database.py** - Supabase database operations
- Get search history to avoid duplicates
- Save new search queries
- Check if leads exist
- Save qualified leads

**client.py** - External API clients
- ApifyClient: LinkedIn search and profile scraping
- OpenAIClient: AI operations (question generation, keyword generation, lead qualification, data extraction)

**pipeline.py** - Automated research workflow
- Orchestrates the full research process
- Handles keyword generation, search, qualification, and data extraction
- Implements deduplication logic

**main.py** - FastAPI REST API
- `/research/questions` - Generate clarifying questions
- `/research/start` - Start research pipeline
- `/research/history` - Get search history
- `/leads` - Get saved leads

## Quick Start

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure Environment Variables

Create a `.env` file based on `.env.example`:

```env
SUPABASE_URL=https://lhrcxqrdmiefpzceffcl.supabase.co
SUPABASE_KEY=your_supabase_key
OPENAI_API_KEY=your_openai_key
APIFY_SEARCH_TOKEN=your_apify_search_token
APIFY_PROFILE_TOKEN=your_apify_profile_token
```

### 3. Run the Server

```bash
python main.py
```

The API will be available at `http://localhost:8000`

## API Usage

### Generate Clarifying Questions

```bash
curl -X POST http://localhost:8000/research/questions \
  -H "Content-Type: application/json" \
  -d '{"query": "Find capital allocators in family offices"}'
```

Response:
```json
{
  "status": "success",
  "query": "Find capital allocators in family offices",
  "questions": [
    "What geographic region are you targeting?",
    "What minimum AUM are you looking for?",
    "What specific expertise or background?"
  ]
}
```

### Start Research

```bash
curl -X POST http://localhost:8000/research/start \
  -H "Content-Type: application/json" \
  -d '{
    "query": "Find capital allocators in family offices",
    "clarifying_answers": {
      "What geographic region?": "United States and Canada",
      "What minimum AUM?": "$100M+",
      "What expertise?": "Alternative investments"
    }
  }'
```

Response:
```json
{
  "status": "success",
  "summary": {
    "keywords_generated": 5,
    "leads_found": 35,
    "leads_qualified": 12,
    "leads_saved": 12
  },
  "keywords": [...]
}
```

### Get Saved Leads

```bash
curl http://localhost:8000/leads?limit=10
```

### Check Health

```bash
curl http://localhost:8000/health
```

## Workflow

The pipeline follows this automated workflow:

1. **Question Generation** - AI generates clarifying questions
2. **Query Enhancement** - User answers refine the search
3. **History Check** - Retrieve previous searches to avoid duplicates
4. **Keyword Generation** - AI generates 5 unique search queries with country codes
5. **Save Queries** - Store queries in history for future deduplication
6. **LinkedIn Search** - Search for up to 10 leads per keyword via Apify
7. **Profile Scraping** - Get full profile details for each lead
8. **Duplicate Check** - Skip leads already in database
9. **Lead Qualification** - AI scores leads (0 or 1) based on criteria
10. **Data Extraction** - Extract structured data from qualified leads
11. **Save to Database** - Store qualified leads with enrichment

## Database Schema

### Table: Deep research memorey
- Query (text)
- Country code (text)
- id (uuid, auto)
- created_at (timestamp, auto)

### Table: Deep research
- Name (text)
- Company (text)
- Title (text)
- Email (text, nullable)
- LinkedIn URL (text, unique)
- Quality Score (text: High/Medium/Low)
- Justification (text)
- Personalization Notes (text)
- id (uuid, auto)
- created_at (timestamp, auto)
- updated_at (timestamp, auto)

## Lead Qualification Criteria

### Negative Filters (Automatic 0)
- Retail-focused roles
- Junior/entry-level positions
- General consultants without allocation focus

### Positive Criteria (1 point each, max 5)
1. Job Title & Seniority (CIO, Director Investments, PM)
2. Firm Type (Family Office, PE/VC, Endowment)
3. Core Keywords (Capital allocation, Asset allocation)
4. Secondary Keywords (Fund selection, Due diligence)
5. Affiliations & Size (Tiger 21, CFA, AUM $100M+)

**Scoring Logic:**
- Negative filter match → 0
- Score 0-2 points → 0
- Score 3-5 points → 1 (qualified)

## Design Principles

**KISS (Keep It Simple, Stupid)**
- Straightforward API design
- Clear separation of concerns
- Minimal abstractions

**YAGNI (You Aren't Gonna Need It)**
- Only implemented features from the workflow diagram
- No speculative features
- Direct database operations without ORM complexity

## Notes

- The system uses synchronous operations for simplicity
- API tokens are configured via environment variables
- All AI operations use GPT-4 for quality
- Deduplication happens at both query and lead levels
- Failed API calls are logged but don't stop the pipeline
