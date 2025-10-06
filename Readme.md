# Deep Research Agent

AI-powered LinkedIn research automation with PostgreSQL database and beautiful web interface.

## Features

- **Interactive Web Interface** - Beautiful form-based UI for research queries
- **AI-Powered Questions** - Automatically generates clarifying questions to refine your search
- **LinkedIn Integration** - Searches and scrapes LinkedIn profiles via Apify
- **Smart Lead Qualification** - AI evaluates and scores leads based on custom criteria
- **PostgreSQL Database** - Direct connection to Supabase PostgreSQL for data storage
- **Deduplication** - Prevents duplicate searches and lead entries
- **RESTful API** - Full FastAPI backend with automatic documentation

## Architecture

```
┌─────────────────┐
│  Web Interface  │  (HTML/CSS/JS)
└────────┬────────┘
         │
    ┌────▼────┐
    │ FastAPI │  (main.py)
    └────┬────┘
         │
    ┌────▼────────┐
    │  Pipeline   │  (pipeline.py)
    └─┬─────────┬─┘
      │         │
┌─────▼──┐  ┌──▼────────┐
│ Client │  │ Database  │
│ APIs   │  │ Manager   │
└────────┘  └───────────┘
```

## Quick Start

### 1. Setup Virtual Environment

```bash
# Create virtual environment
python -m venv venv

# Activate (Windows PowerShell)
.\venv\Scripts\Activate.ps1

# Activate (Windows CMD)
.\venv\Scripts\activate.bat

# Activate (Linux/Mac)
source venv/bin/activate
```

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure Environment

Your `.env` file should contain:

```env
DATABASE_URL=postgres://postgres:password@host:port/database
OPENAI_API_KEY=sk-...
APIFY_SEARCH_TOKEN=apify_api_...
APIFY_PROFILE_TOKEN=apify_api_...
```

### 4. Start the Server

```bash
python main.py
```

The server will start at `http://localhost:8000`

## Using the Web Interface

1. **Open your browser** to `http://localhost:8000`
2. **Enter your research query** (e.g., "Find capital allocators in family offices")
3. **Answer the 3 clarifying questions** that are generated
4. **Click "Start Research"** and wait for results
5. **View the summary** showing leads found, qualified, and saved

## API Endpoints

### Web Interface
- `GET /` - Main web interface

### Research Operations
- `POST /research/questions` - Generate clarifying questions
- `POST /research/start` - Start research pipeline
- `GET /research/history` - Get search history

### Data Access
- `GET /leads?limit=50` - Get saved leads
- `GET /health` - Check system health
- `GET /docs` - Interactive API documentation

## API Usage Examples

### Generate Questions

```bash
curl -X POST http://localhost:8000/research/questions \
  -H "Content-Type: application/json" \
  -d '{"query": "Find capital allocators in family offices"}'
```

### Start Research

```bash
curl -X POST http://localhost:8000/research/start \
  -H "Content-Type: application/json" \
  -d '{
    "query": "Find capital allocators in family offices",
    "clarifying_answers": {
      "What geographic region?": "United States",
      "What minimum AUM?": "$100M+",
      "What expertise?": "Alternative investments"
    }
  }'
```

### Get Leads

```bash
curl http://localhost:8000/leads?limit=10
```

## Database Schema

### Table: `Deep research memorey`
Stores search history to prevent duplicates
- `Query` (text) - Search keyword
- `Country code` (text) - Geographic filter
- `id` (uuid) - Auto-generated
- `created_at` (timestamp) - Auto-generated

### Table: `Deep research`
Stores qualified leads
- `Name` (text) - Full name
- `Company` (text) - Current employer
- `Title` (text) - Job title
- `Email` (text, nullable) - Contact email
- `LinkedIn URL` (text, unique) - Profile URL
- `Quality Score` (text) - High/Medium/Low
- `Justification` (text) - Qualification reasoning
- `Personalization Notes` (text) - Outreach hooks
- `id` (uuid) - Auto-generated
- `created_at` (timestamp) - Auto-generated
- `updated_at` (timestamp) - Auto-generated

## Lead Qualification Criteria

### Negative Filters (Automatic Rejection)
- Retail-focused roles
- Junior/entry-level positions
- General consultants without allocation focus

### Positive Criteria (1 point each, max 5)
1. **Job Title & Seniority** - CIO, Director Investments, PM
2. **Firm Type** - Family Office, PE/VC, Endowment
3. **Core Keywords** - Capital allocation, Asset allocation
4. **Secondary Keywords** - Fund selection, Due diligence
5. **Affiliations & Size** - Tiger 21, CFA, AUM $100M+

**Scoring:**
- Negative filter match → Rejected
- Score 0-2 points → Rejected
- Score 3-5 points → Qualified ✅

## Workflow

1. **User Input** → Initial research query via web form
2. **AI Questions** → Generate 3 clarifying questions
3. **User Answers** → Refine search parameters
4. **History Check** → Retrieve previous searches
5. **Keyword Generation** → AI creates 5 unique search queries
6. **Save Queries** → Store in database for deduplication
7. **LinkedIn Search** → Find up to 10 leads per keyword
8. **Profile Scraping** → Get detailed profile data
9. **Duplicate Check** → Skip existing leads
10. **AI Qualification** → Score each lead (0 or 1)
11. **Data Extraction** → Structure qualified lead data
12. **Database Save** → Store leads with enrichment
13. **Results Display** → Show summary to user

## Tech Stack

- **Backend:** FastAPI, Python 3.11+
- **Database:** PostgreSQL (Supabase)
- **Database Driver:** psycopg2-binary
- **AI:** OpenAI GPT-4
- **LinkedIn APIs:** Apify
- **Frontend:** Vanilla HTML/CSS/JavaScript

## Project Structure

```
Deep research agent/
├── main.py              # FastAPI application
├── pipeline.py          # Research workflow orchestration
├── database.py          # PostgreSQL connection & operations
├── client.py            # External API clients (Apify, OpenAI)
├── test_connection.py   # Connection testing script
├── requirements.txt     # Python dependencies
├── .env                 # Environment variables (not in git)
├── static/
│   └── index.html      # Web interface
└── venv/               # Virtual environment (not in git)
```

## Development

### Test Connections

```bash
python test_connection.py
```

### View API Documentation

Visit `http://localhost:8000/docs` for interactive Swagger UI

### Monitor Logs

The server logs all operations with timestamps and status indicators:
- ✅ Success operations
- ❌ Failed operations
- 🔍 Search operations
- ⏭️ Skipped duplicates

## Environment Variables

| Variable | Description | Required |
|----------|-------------|----------|
| `DATABASE_URL` | PostgreSQL connection string | Yes |
| `OPENAI_API_KEY` | OpenAI API key for GPT-4 | Yes |
| `APIFY_SEARCH_TOKEN` | Apify token for LinkedIn search | Yes |
| `APIFY_PROFILE_TOKEN` | Apify token for profile scraping | Yes |

## Troubleshooting

### Database Connection Issues
- Verify `DATABASE_URL` in `.env` file
- Check if PostgreSQL is accessible
- Test with: `python test_connection.py`

### API Rate Limits
- Apify has rate limits per token
- OpenAI has token limits per minute
- Consider adding delays between requests

### No Leads Found
- Broaden search criteria
- Check Apify token validity
- Review qualification criteria

## License

MIT License - See LICENSE file for details

## Support

For issues and questions, please check:
1. API documentation at `/docs`
2. Connection test results
3. Server logs for error messages