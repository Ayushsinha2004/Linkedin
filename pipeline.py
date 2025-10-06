import logging
import json
from typing import List, Dict, Any, Optional
from client import ApifyClient, OpenAIClient
from database import database_manager

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')


class ResearchPipeline:
    """Automated LinkedIn research pipeline"""
    
    def __init__(self):
        self.apify = ApifyClient()
        self.openai = OpenAIClient()
        self.db = database_manager
    
    def run(self, initial_query: str, clarifying_answers: Optional[Dict[str, str]] = None) -> Dict[str, Any]:
        """Execute the full research pipeline"""
        logging.info(f"🚀 Starting research pipeline for: {initial_query}")
        
        # Build full query with answers
        query_context = initial_query
        if clarifying_answers:
            for question, answer in clarifying_answers.items():
                query_context += f"\nQ: {question}\nA: {answer}"
        
        # Get search history to avoid duplicates
        history = self.db.get_search_history()
        previous_queries = [h.get("Query", "") for h in history]
        previous_countries = [h.get("Country code", "") for h in history]
        
        logging.info(f"📚 Found {len(previous_queries)} previous searches")
        
        # Generate unique keywords
        keywords = self.openai.generate_keywords(
            query_context, 
            previous_queries, 
            previous_countries,
            count=5
        )
        
        if not keywords:
            logging.error("❌ Failed to generate keywords")
            return {"status": "error", "message": "Failed to generate keywords"}
        
        logging.info(f"🔑 Generated {len(keywords)} unique keywords")
        
        # Save keywords to history
        for kw in keywords:
            self.db.save_search_query(kw.get("keyword", ""), kw.get("country_code", ""))
        
        # Process each keyword
        total_leads_found = 0
        total_leads_qualified = 0
        total_leads_saved = 0
        
        for idx, keyword_obj in enumerate(keywords):
            keyword = keyword_obj.get("keyword", "")
            country = keyword_obj.get("country_code", "us")
            
            logging.info(f"\n🔍 [{idx+1}/{len(keywords)}] Searching: '{keyword}' in {country}")
            
            # Search LinkedIn
            search_results = self.apify.search_linkedin(keyword, country, max_leads=10)
            total_leads_found += len(search_results)
            
            logging.info(f"   Found {len(search_results)} leads")
            
            # Process each lead
            for lead in search_results:
                profile_url = lead.get("user_link")
                if not profile_url:
                    continue
                
                # Check if already processed
                existing = self.db.check_lead_exists(profile_url)
                if existing:
                    logging.info(f"   ⏭️  Skipping existing lead: {profile_url}")
                    continue
                
                # Scrape full profile
                profile_data = self.apify.scrape_profile(profile_url)
                if not profile_data:
                    continue
                
                # Prepare data for qualification
                basic_info = self._format_basic_info(profile_data)
                experience = json.dumps(profile_data.get("experiences", []))
                
                # Qualify lead
                is_qualified = self.openai.qualify_lead(basic_info, experience)
                
                if is_qualified == 1:
                    total_leads_qualified += 1
                    logging.info(f"   ✅ Qualified lead: {profile_data.get('fullName')}")
                    
                    # Extract structured data
                    lead_data = self.openai.extract_lead_data(basic_info, experience, profile_url)
                    
                    if lead_data:
                        # Save to database
                        success = self.db.save_lead(lead_data)
                        if success:
                            total_leads_saved += 1
                else:
                    logging.info(f"   ❌ Lead not qualified")
        
        result = {
            "status": "success",
            "summary": {
                "keywords_generated": len(keywords),
                "leads_found": total_leads_found,
                "leads_qualified": total_leads_qualified,
                "leads_saved": total_leads_saved
            },
            "keywords": keywords
        }
        
        logging.info(f"\n✨ Pipeline complete: {total_leads_saved}/{total_leads_found} leads saved")
        return result
    
    def _format_basic_info(self, profile: Dict[str, Any]) -> str:
        """Format profile data into basic info string"""
        parts = [
            f"Name: {profile.get('fullName', 'N/A')}",
            f"Headline: {profile.get('headline', 'N/A')}",
            f"Job Title: {profile.get('jobTitle', 'N/A')}",
            f"Company: {profile.get('companyName', 'N/A')}",
            f"Industry: {profile.get('companyIndustry', 'N/A')}",
            f"Company Size: {profile.get('companySize', 'N/A')}",
            f"Duration: {profile.get('currentJobDurationInYrs', 'N/A')} years",
            f"Location: {profile.get('addressCountryOnly', 'N/A')}",
            f"About: {profile.get('about', 'N/A')[:500]}",
            f"Email: {profile.get('email', 'N/A')}"
        ]
        return "\n".join(parts)
    
    def generate_questions(self, query: str) -> List[str]:
        """Generate clarifying questions for a query"""
        return self.openai.generate_clarifying_questions(query, max_questions=3)
