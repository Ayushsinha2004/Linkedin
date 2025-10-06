import os
import requests
import logging
from typing import List, Dict, Any, Optional
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

class ApifyClient:
    """Client for Apify LinkedIn APIs"""
    
    def __init__(self):
        self.search_token = os.getenv("APIFY_SEARCH_TOKEN")
        self.profile_token = os.getenv("APIFY_PROFILE_TOKEN")
        
        if not self.search_token or not self.profile_token:
            logging.warning("⚠️ Apify tokens not found in environment variables")
    
    def search_linkedin(self, keyword: str, country_code: str, max_leads: int = 10) -> List[Dict[str, Any]]:
        """Search LinkedIn for leads using Apify"""
        url = f"https://api.apify.com/v2/acts/caprolok~linkedin-leads-generator/run-sync-get-dataset-items?token={self.search_token}"
        
        # Try different payload formats based on Apify documentation
        payload = {
            "keyword": keyword,
            "location": country_code.upper(),  # Ensure uppercase
            "language": "en",
            "maxLeads": max_leads
        }
        
        try:
            logging.info(f"Searching LinkedIn: '{keyword}' in {country_code}")
            response = requests.post(url, json=payload, timeout=120)
            
            # Apify returns 201 (Created) for successful runs, not 200
            if response.status_code not in [200, 201]:
                logging.error(f"Apify API Error {response.status_code}: {response.text[:300]}")
                response.raise_for_status()
                
            data = response.json()
            
            if not data:
                logging.warning(f"No results returned for '{keyword}' in {country_code}")
                return []
                
            logging.info(f"✅ Found {len(data)} leads for '{keyword}'")
            return data if isinstance(data, list) else []
            
        except requests.exceptions.HTTPError as e:
            error_text = e.response.text[:300] if hasattr(e.response, 'text') else str(e)
            logging.error(f"LinkedIn search HTTP error for '{keyword}': {e.response.status_code} - {error_text}")
            return []
        except Exception as e:
            logging.error(f"LinkedIn search failed for '{keyword}': {str(e)}")
            return []
    
    def scrape_profile(self, profile_url: str) -> Optional[Dict[str, Any]]:
        """Scrape detailed LinkedIn profile using Apify"""
        url = f"https://api.apify.com/v2/acts/dev_fusion~linkedin-profile-scraper/run-sync-get-dataset-items?token={self.profile_token}"
        
        payload = {
            "profileUrls": [profile_url]
        }
        
        try:
            logging.info(f"Scraping profile: {profile_url}")
            response = requests.post(url, json=payload, timeout=120)
            
            # Apify returns 201 (Created) for successful runs
            if response.status_code not in [200, 201]:
                logging.error(f"Profile scraping error {response.status_code}: {response.text[:300]}")
                response.raise_for_status()
                
            data = response.json()
            
            if data:
                logging.info(f"✅ Successfully scraped profile")
                return data[0] if isinstance(data, list) else data
            else:
                logging.warning(f"No profile data returned for {profile_url}")
                return None
                
        except Exception as e:
            logging.error(f"Profile scraping failed for '{profile_url}': {str(e)}")
            return None


class OpenAIClient:
    """Client for OpenAI API operations"""
    
    def __init__(self):
        self.client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
    
    def generate_clarifying_questions(self, user_query: str, max_questions: int = 3) -> List[str]:
        """Generate clarifying questions for research"""
        prompt = f"""You are a Strategic Research Analyst. The user wants to research: "{user_query}"

Generate up to {max_questions} clarifying questions to better understand their needs and refine the search.
Return ONLY a JSON array of questions, no other text.

Example: ["What industry are you targeting?", "What geographic region?", "What seniority level?"]"""
        
        try:
            response = self.client.chat.completions.create(
                model="gpt-4",
                messages=[{"role": "user", "content": prompt}],
                temperature=0.7
            )
            
            import json
            questions = json.loads(response.choices[0].message.content)
            return questions[:max_questions]
        except Exception as e:
            logging.error(f"Failed to generate clarifying questions: {str(e)}")
            return []
    
    def generate_keywords(self, query_with_answers: str, previous_queries: List[str], previous_countries: List[str], count: int = 5) -> List[Dict[str, str]]:
        """Generate unique search keywords avoiding duplicates"""
        prompt = f"""Generate {count} unique LinkedIn search queries based on: {query_with_answers}

CRITICAL: Avoid these previous queries: {previous_queries}
CRITICAL: Vary country codes, not just: {previous_countries}

IMPORTANT: Use ONLY 2-letter ISO country codes (US, UK, CA, AU, DE, FR, SG, JP, IN, etc.)
DO NOT use full country names or 3-letter codes.

Use these diversification strategies:
1. Title Variation (VP, Director, Head of, Chief)
2. Industry Rotation (different sectors)
3. Temporal Modifiers (hiring, speaking, publishing)
4. Skill Focus (specific expertise)
5. Geographic Variations (different countries using 2-letter codes)
6. Network Angles (alumni, members)
7. Thought Leadership (author, speaker)

Return ONLY a JSON array of objects with "keyword" and "country_code" fields.
Example: [{{"keyword": "VP Capital Allocation Family Office", "country_code": "US"}}, {{"keyword": "Director Investments Private Equity", "country_code": "UK"}}, ...]

Valid country codes: US, UK, CA, AU, DE, FR, SG, JP, IN, NL, CH, AE, HK, BR, MX, ES, IT, SE, NO, DK"""
        
        try:
            response = self.client.chat.completions.create(
                model="gpt-4",
                messages=[{"role": "user", "content": prompt}],
                temperature=0.8
            )
            
            import json
            keywords = json.loads(response.choices[0].message.content)
            
            # Validate and fix country codes
            validated_keywords = []
            for kw in keywords[:count]:
                country_code = kw.get("country_code", "US").upper()
                
                # Ensure it's only 2 letters
                if len(country_code) > 2:
                    # Try to extract 2-letter code from common patterns
                    country_map = {
                        "USA": "US", "UNITED STATES": "US",
                        "UK": "UK", "UNITED KINGDOM": "UK", "ENGLAND": "UK",
                        "CANADA": "CA", "AUSTRALIA": "AU", "GERMANY": "DE",
                        "FRANCE": "FR", "SINGAPORE": "SG", "JAPAN": "JP",
                        "INDIA": "IN", "NETHERLANDS": "NL", "SWITZERLAND": "CH"
                    }
                    country_code = country_map.get(country_code[:20], country_code[:2])
                
                validated_keywords.append({
                    "keyword": kw.get("keyword", ""),
                    "country_code": country_code
                })
            
            return validated_keywords
        except Exception as e:
            logging.error(f"Failed to generate keywords: {str(e)}")
            return []
    
    def qualify_lead(self, basic_info: str, experience: str) -> int:
        """Qualify lead: returns 1 for qualified, 0 for not qualified"""
        prompt = f"""You are a Lead Qualification Analyst. Evaluate this profile:

BASIC INFO: {basic_info}
EXPERIENCE: {experience}

NEGATIVE FILTERS (automatic 0):
- Retail-focused role
- Junior/entry-level role
- General consultant with no allocation focus

POSITIVE CRITERIA (5 points total):
1pt - Job Title & Seniority (CIO, Director Investments, PM)
1pt - Firm Type (Family Office, PE/VC, Endowment)
1pt - Core Keywords (Capital allocation, Asset allocation)
1pt - Secondary Keywords (Fund selection, Due diligence)
1pt - Affiliations & Size (Tiger 21, CFA, AUM $100M+)

SCORING:
- Negative filter match → 0
- Score 0-2 points → 0
- Score 3-5 points → 1

Return ONLY a single digit: 1 or 0"""
        
        try:
            response = self.client.chat.completions.create(
                model="gpt-4",
                messages=[{"role": "user", "content": prompt}],
                temperature=0.3
            )
            
            result = response.choices[0].message.content.strip()
            return int(result) if result in ["0", "1"] else 0
        except Exception as e:
            logging.error(f"Failed to qualify lead: {str(e)}")
            return 0
    
    def extract_lead_data(self, basic_info: str, experience: str, profile_url: str) -> Optional[Dict[str, Any]]:
        """Extract structured lead data from profile"""
        prompt = f"""Extract structured data from this LinkedIn profile:

BASIC INFO: {basic_info}
EXPERIENCE: {experience}
PROFILE URL: {profile_url}

Return ONLY a JSON object with these fields:
{{
  "Name": "Full name",
  "Company": "Current employer",
  "Title": "Job title",
  "Email": "email or null",
  "LinkedIn URL": "{profile_url}",
  "Quality Score": "High/Medium/Low",
  "Justification": "One sentence based on facts",
  "Personalization Notes": "2-3 bullet points: achievements, content, interests, outreach hooks"
}}

Quality Score Criteria:
- High: C-level decision-maker in target industry with recent wins
- Medium: Influential practitioner with relevant publications
- Low: Network connection only"""
        
        try:
            response = self.client.chat.completions.create(
                model="gpt-4",
                messages=[{"role": "user", "content": prompt}],
                temperature=0.5
            )
            
            import json
            lead_data = json.loads(response.choices[0].message.content)
            return lead_data
        except Exception as e:
            logging.error(f"Failed to extract lead data: {str(e)}")
            return None
