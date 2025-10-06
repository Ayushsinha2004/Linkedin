# 🚀 Single Endpoint Research Flow

## New Endpoint: `/research/complete`

A **single POST endpoint** that handles the complete research flow in two steps.

## How It Works

### **Step 1: Send Query, Get Questions**

**Request:**
```bash
POST /research/complete
```

```json
{
  "query": "Find CIOs in family offices"
}
```

**Response:**
```json
{
  "status": "questions_generated",
  "query": "Find CIOs in family offices",
  "questions": [
    "What geographic region are you targeting?",
    "What minimum AUM are you looking for?",
    "What specific expertise or background?"
  ],
  "message": "Please provide answers to these questions and call this endpoint again with the 'answers' field"
}
```

### **Step 2: Send Query + Answers, Get Results**

**Request:**
```bash
POST /research/complete
```

```json
{
  "query": "Find CIOs in family offices",
  "answers": [
    "United States and Canada",
    "$100M+",
    "Alternative investments"
  ]
}
```

**Response:**
```json
{
  "status": "research_complete",
  "query": "Find CIOs in family offices",
  "questions_and_answers": {
    "What geographic region are you targeting?": "United States and Canada",
    "What minimum AUM are you looking for?": "$100M+",
    "What specific expertise or background?": "Alternative investments"
  },
  "results": {
    "status": "success",
    "summary": {
      "keywords_generated": 5,
      "leads_found": 35,
      "leads_qualified": 12,
      "leads_saved": 12
    },
    "keywords": [...]
  }
}
```

## Usage Examples

### Using cURL

**Step 1: Get Questions**
```bash
curl -X POST http://localhost:8000/research/complete \
  -H "Content-Type: application/json" \
  -d '{"query": "Find CIOs in family offices"}'
```

**Step 2: Submit Answers**
```bash
curl -X POST http://localhost:8000/research/complete \
  -H "Content-Type: application/json" \
  -d '{
    "query": "Find CIOs in family offices",
    "answers": [
      "United States and Canada",
      "$100M+",
      "Alternative investments"
    ]
  }'
```

### Using Python

```python
import requests

BASE_URL = "http://localhost:8000"

# Step 1: Get questions
response = requests.post(
    f"{BASE_URL}/research/complete",
    json={"query": "Find CIOs in family offices"}
)
data = response.json()
print("Questions:", data["questions"])

# Step 2: Submit answers
response = requests.post(
    f"{BASE_URL}/research/complete",
    json={
        "query": "Find CIOs in family offices",
        "answers": [
            "United States and Canada",
            "$100M+",
            "Alternative investments"
        ]
    }
)
results = response.json()
print("Results:", results["results"]["summary"])
```

### Using JavaScript/Fetch

```javascript
const BASE_URL = "http://localhost:8000";

// Step 1: Get questions
const response1 = await fetch(`${BASE_URL}/research/complete`, {
  method: "POST",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify({
    query: "Find CIOs in family offices"
  })
});
const data = await response1.json();
console.log("Questions:", data.questions);

// Step 2: Submit answers
const response2 = await fetch(`${BASE_URL}/research/complete`, {
  method: "POST",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify({
    query: "Find CIOs in family offices",
    answers: [
      "United States and Canada",
      "$100M+",
      "Alternative investments"
    ]
  })
});
const results = await response2.json();
console.log("Results:", results.results.summary);
```

## Request Schema

```typescript
{
  query: string;           // Required: Your research query
  answers?: string[];      // Optional: Array of 3 answers (in order)
}
```

## Response Schemas

### When No Answers Provided (Questions Generated)
```typescript
{
  status: "questions_generated";
  query: string;
  questions: string[];     // Array of 3 questions
  message: string;
}
```

### When Answers Provided (Research Complete)
```typescript
{
  status: "research_complete";
  query: string;
  questions_and_answers: {
    [question: string]: string;  // Question-answer pairs
  };
  results: {
    status: "success";
    summary: {
      keywords_generated: number;
      leads_found: number;
      leads_qualified: number;
      leads_saved: number;
    };
    keywords: Array<{
      keyword: string;
      country_code: string;
    }>;
  };
}
```

## Error Responses

### Invalid Number of Answers
```json
{
  "detail": "Expected 3 answers, but got 2"
}
```
**Status Code:** 400

### Database Not Connected
```json
{
  "detail": "Database not connected. Check DATABASE_URL."
}
```
**Status Code:** 503

### Internal Server Error
```json
{
  "detail": "Error message here"
}
```
**Status Code:** 500

## Comparison: Old vs New

### Old Way (2 Separate Endpoints)
```
1. POST /research/questions → Get questions
2. POST /research/start     → Submit answers + run research
```

### New Way (1 Single Endpoint)
```
1. POST /research/complete (no answers) → Get questions
2. POST /research/complete (with answers) → Run research
```

## Benefits

✅ **Simpler API** - Only one endpoint to remember  
✅ **Stateless** - No need to track which step you're on  
✅ **Flexible** - Can be called with or without answers  
✅ **Consistent** - Same endpoint for the entire flow  
✅ **RESTful** - Single resource with different states  

## API Documentation

Visit **http://localhost:8000/docs** to see the interactive API documentation with the new endpoint!

## All Available Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/research/complete` | ✨ **NEW** - Complete flow in one endpoint |
| POST | `/research/questions` | Generate questions only |
| POST | `/research/start` | Start research with answers |
| GET | `/research/history` | Get search history |
| GET | `/leads` | Get saved leads |
| GET | `/health` | Check system health |
| GET | `/` | Web interface |
| GET | `/docs` | API documentation |

## Notes

- The `answers` array must be in the **same order** as the questions
- Questions are generated fresh each time (may vary slightly)
- The endpoint validates the number of answers matches questions
- All research results are saved to the database automatically

## Testing

Start the server and try it:
```bash
python main.py
```

Then visit:
- **Interactive API:** http://localhost:8000/docs
- **Web Interface:** http://localhost:8000
