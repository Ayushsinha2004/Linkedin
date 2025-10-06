import logging
from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.responses import JSONResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, Dict, Any, List
from pipeline import ResearchPipeline
from database import database_manager
import uvicorn
import os

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

app = FastAPI(
    title="Deep Research Agent API",
    description="LinkedIn research automation with AI-powered lead qualification",
    version="1.0.0"
)

# Enable CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static files
if os.path.exists("static"):
    app.mount("/static", StaticFiles(directory="static"), name="static")

pipeline = ResearchPipeline()


class ResearchRequest(BaseModel):
    """Request model for initiating research"""
    query: str
    clarifying_answers: Optional[Dict[str, str]] = None


class QuestionRequest(BaseModel):
    """Request model for generating clarifying questions"""
    query: str


class CompleteResearchRequest(BaseModel):
    """Request model for complete research flow in single request"""
    query: str
    answers: Optional[List[str]] = None  # Answers to the 3 questions in order


@app.get("/", response_class=HTMLResponse)
async def root():
    """Serve the web interface"""
    try:
        with open("static/index.html", "r", encoding="utf-8") as f:
            return f.read()
    except FileNotFoundError:
        return HTMLResponse(content="<h1>Welcome to Deep Research Agent API</h1><p>Visit <a href='/docs'>/docs</a> for API documentation</p>")


@app.get("/api")
async def api_root():
    """API health check endpoint"""
    return {
        "status": "online",
        "service": "Deep Research Agent",
        "version": "1.0.0"
    }


@app.get("/health")
async def health_check():
    """Check system health including database connection"""
    db_connected = database_manager.is_connected()
    
    return {
        "status": "healthy" if db_connected else "degraded",
        "database": "connected" if db_connected else "disconnected",
        "message": "All systems operational" if db_connected else "Database connection issue"
    }


@app.post("/research/questions")
async def generate_questions(request: QuestionRequest):
    """Generate clarifying questions for a research query"""
    try:
        questions = pipeline.generate_questions(request.query)
        
        return {
            "status": "success",
            "query": request.query,
            "questions": questions
        }
    except Exception as e:
        logging.error(f"Failed to generate questions: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/research/start")
async def start_research(request: ResearchRequest, background_tasks: BackgroundTasks):
    """Start the research pipeline"""
    
    # Validate database connection
    if not database_manager.is_connected():
        raise HTTPException(
            status_code=503, 
            detail="Database not connected. Check DATABASE_URL."
        )
    
    try:
        # Run pipeline synchronously for now (can be made async)
        result = pipeline.run(request.query, request.clarifying_answers)
        
        return JSONResponse(content=result)
        
    except Exception as e:
        logging.error(f"Pipeline execution failed: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/research/history")
async def get_research_history():
    """Get previous research queries"""
    try:
        history = database_manager.get_search_history()
        
        return {
            "status": "success",
            "count": len(history),
            "history": history
        }
    except Exception as e:
        logging.error(f"Failed to retrieve history: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/leads")
async def get_leads(limit: int = 50):
    """Get saved leads from database"""
    try:
        if not database_manager.is_connected():
            raise HTTPException(status_code=503, detail="Database not connected")
        
        leads = database_manager.get_all_leads(limit)
        
        return {
            "status": "success",
            "count": len(leads),
            "leads": leads
        }
    except Exception as e:
        logging.error(f"Failed to retrieve leads: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/research/complete")
async def complete_research_flow(request: CompleteResearchRequest):
    """
    Complete research flow in a single request:
    1. Generate 3 clarifying questions (if no answers provided)
    2. If answers provided, run the research pipeline
    
    This allows for both:
    - First call: Send query, get questions back
    - Second call: Send query + answers, get research results
    """
    
    # Validate database connection
    if not database_manager.is_connected():
        raise HTTPException(
            status_code=503, 
            detail="Database not connected. Check DATABASE_URL."
        )
    
    try:
        # If no answers provided, generate questions
        if not request.answers or len(request.answers) == 0:
            logging.info(f"Generating questions for: {request.query}")
            questions = pipeline.generate_questions(request.query)
            
            return {
                "status": "questions_generated",
                "query": request.query,
                "questions": questions,
                "message": "Please provide answers to these questions and call this endpoint again with the 'answers' field"
            }
        
        # If answers provided, run the research
        logging.info(f"Starting research with answers for: {request.query}")
        
        # Generate questions again to match with answers
        questions = pipeline.generate_questions(request.query)
        
        # Validate we have the right number of answers
        if len(request.answers) != len(questions):
            raise HTTPException(
                status_code=400,
                detail=f"Expected {len(questions)} answers, but got {len(request.answers)}"
            )
        
        # Build clarifying_answers dict
        clarifying_answers = {}
        for i, question in enumerate(questions):
            clarifying_answers[question] = request.answers[i]
        
        # Run the pipeline
        result = pipeline.run(request.query, clarifying_answers)
        
        return {
            "status": "research_complete",
            "query": request.query,
            "questions_and_answers": clarifying_answers,
            "results": result
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logging.error(f"Complete research flow failed: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
