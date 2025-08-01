#!/usr/bin/env python3
"""
Dice.com Scraper - Updated for WarmLeads
========================================

Scrapes job postings from Dice.com using improved data extraction.
Inherits from BaseScraper for consistency.
"""

import time
import random
import requests
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from selenium.common.exceptions import TimeoutException, NoSuchElementException
import undetected_chromedriver as uc
import re
from typing import Optional
import sys
sys.path.append('src/scrapers')


# Import base scraper and job lead model
from base_scraper import BaseScraper, JobLead

class DiceScraper(BaseScraper):
    """Dice.com job scraper with improved data extraction"""
    
    def __init__(self):
        super().__init__("Dice.com")
        self.driver = None
        
    def setup_simple_driver(self):
        """Ultra-simple Chrome setup"""
        try:
            # Try basic Chrome first
            options = Options()
            options.add_argument('--no-sandbox')
            options.add_argument('--disable-dev-shm-usage')
            options.add_argument('--disable-blink-features=AutomationControlled')
            options.add_experimental_option("excludeSwitches", ["enable-automation"])
            options.add_experimental_option('useAutomationExtension', False)
            
            # Try regular webdriver first (fastest)
            try:
                from webdriver_manager.chrome import ChromeDriverManager
                from selenium.webdriver.chrome.service import Service
                
                service = Service(ChromeDriverManager().install())
                self.driver = webdriver.Chrome(service=service, options=options)
                self.logger.info("✅ Regular Chrome driver working")
                
            except Exception:
                # Fallback to undetected
                self.driver = uc.Chrome(options=options)
                self.logger.info("✅ Undetected Chrome driver working")
            
            # Basic stealth
            self.driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
            return True
            
        except Exception as e:
            self.logger.error(f"❌ Driver setup failed: {e}")
            return False
    
    def scrape_jobs(self, keywords: str = "python developer", location: str = "Nashville, TN", max_jobs: int = 10) -> bool:
        """
        Scrape jobs from Dice.com with improved data extraction
        
        Args:
            keywords: Job search keywords
            location: Location to search
            max_jobs: Maximum number of jobs to scrape
            
        Returns:
            bool: True if scraping was successful
        """
        if not self.setup_simple_driver():
            return False
        
        try:
            # Build search URL
            search_url = f"https://www.dice.com/jobs?q={keywords.replace(' ', '%20')}&location={location.replace(' ', '%20').replace(',', '%2C')}"
            
            self.logger.info(f"🔍 Searching Dice: {search_url}")
            self.driver.get(search_url)
            time.sleep(random.uniform(3, 6))
            
            # Wait for job cards to load
            self.logger.info("⏳ Waiting for jobs to load...")
            time.sleep(10)
            
            # Find job cards with improved selectors
            job_elements = self.driver.find_elements(By.CSS_SELECTOR, 'div[data-testid*="job"]')
            
            if not job_elements:
                self.logger.error("❌ No job elements found")
                return False
            
            self.logger.info(f"✅ Found {len(job_elements)} job elements!")
            
            # Extract job data with improved parsing
            jobs_processed = 0
            for i, job_element in enumerate(job_elements[:max_jobs]):
                try:
                    job_data = self._extract_job_data_improved(job_element, i+1)
                    if job_data:
                        self.leads.append(job_data)
                        jobs_processed += 1
                        self.logger.info(f"   📋 {i+1}. {job_data.company} - {job_data.title}")
                    
                except Exception as e:
                    self.logger.warning(f"⚠️ Job {i+1} extraction failed: {e}")
                    continue
            
            self.logger.info(f"✅ Processed {jobs_processed} jobs from Dice")
            return jobs_processed > 0
            
        except Exception as e:
            self.logger.error(f"❌ Dice scraping failed: {e}")
            return False
        
        finally:
            if self.driver:
                self.driver.quit()
    
    def _extract_job_data_improved(self, job_element, job_num: int) -> Optional[JobLead]:
        """
        IMPROVED job data extraction with better company name detection
        """
        try:
            # Get all text from the job element
            full_text = job_element.text.strip()
            
            if not full_text:
                return None
            
            # Parse the text to extract company, title, location
            lines = [line.strip() for line in full_text.split('\n') if line.strip()]
            
            company = "Unknown Company"
            title = "Developer Position"
            location = "Nashville, TN"
            
            # IMPROVED PARSING LOGIC
            valid_companies = []
            valid_titles = []
            valid_locations = []
            
            for i, line in enumerate(lines):
                line_lower = line.lower()
                
                # SKIP search result metadata
                if any(skip_word in line_lower for skip_word in [
                    'results', 'new)', 'easy apply', 'today', 'yesterday', 
                    'days ago', 'week ago', 'sponsored', 'featured'
                ]):
                    continue
                
                # COMPANY DETECTION - look for proper company patterns
                if self._is_valid_company_name(line):
                    valid_companies.append(line)
                
                # JOB TITLE DETECTION
                if any(keyword in line_lower for keyword in [
                    'developer', 'engineer', 'python', 'software', 'programmer',
                    'architect', 'analyst', 'specialist', 'manager', 'director'
                ]):
                    if len(line) > 10 and not any(skip in line_lower for skip in ['results', 'new)']):
                        valid_titles.append(line)
                
                # LOCATION DETECTION
                if any(location_indicator in line for location_indicator in [
                    ', TN', ', Tennessee', ', CA', ', TX', ', NY', ', FL',
                    'Remote', 'Nashville', 'Memphis', 'Knoxville'
                ]):
                    if len(line) < 100:  # Avoid long descriptions
                        valid_locations.append(line)
            
            # SELECT BEST OPTIONS
            if valid_companies:
                company = valid_companies[0]  # Take first valid company
            
            if valid_titles:
                title = valid_titles[0]  # Take first valid title
            
            if valid_locations:
                location = valid_locations[0]  # Take first valid location
            
            # Try to find job URL from any links in the element
            job_url = ""
            try:
                link_elements = job_element.find_elements(By.CSS_SELECTOR, 'a')
                for link in link_elements:
                    href = link.get_attribute('href')
                    if href and ('/jobs/' in href or 'dice.com' in href):
                        job_url = href
                        break
            except:
                pass
            
            # Create job lead using base class model
            job_lead = JobLead(
                company=company.strip(),
                title=title.strip(),
                location=location.strip(),
                url=job_url,
                source=self.source_name
            )
            
            self.logger.info(f"   📋 Extracted: {company} - {title} - {location}")
            return job_lead
            
        except Exception as e:
            self.logger.warning(f"⚠️ Job data extraction error: {e}")
            return None
    
    def _is_valid_company_name(self, text: str) -> bool:
        """
        Determine if text looks like a valid company name
        """
        text_lower = text.lower().strip()
        
        # REJECT if it contains these patterns
        reject_patterns = [
            'results', 'new)', 'easy apply', 'today', 'yesterday',
            'days ago', 'week ago', 'sponsored', 'featured', 'apply',
            'job', 'position', 'role', 'hiring', 'search', 'filter'
        ]
        
        if any(pattern in text_lower for pattern in reject_patterns):
            return False
        
        # REJECT if it's too short or too long
        if len(text) < 3 or len(text) > 80:
            return False
        
        # REJECT if it's mostly numbers
        if re.search(r'\d{3,}', text):  # Contains 3+ consecutive digits
            return False
        
        # ACCEPT if it looks like a company name
        company_indicators = [
            'inc', 'llc', 'corp', 'company', 'technologies', 'tech',
            'systems', 'solutions', 'consulting', 'services', 'group'
        ]
        
        # Strong company indicators
        if any(indicator in text_lower for indicator in company_indicators):
            return True
        
        # ACCEPT if it's reasonably formatted text (likely a company name)
        if 5 <= len(text) <= 50 and not text.isupper() and ' ' in text:
            return True
        
        return False

# Test function for development
def test_dice_scraper():
    """Test the Dice scraper"""
    print("🎯 Testing Dice.com WarmLeads scraper...")
    
    scraper = DiceScraper()
    
    if scraper.scrape_jobs("python developer", "Nashville, TN", max_jobs=3):
        csv_file = scraper.save_to_csv()
        
        print(f"✅ SUCCESS! Found {scraper.get_leads_count()} real job leads")
        print(f"📄 Saved to: {csv_file}")
        
        # Show sample
        for i, lead in enumerate(scraper.leads[:3]):
            print(f"   {i+1}. {lead.company} - {lead.title}")
        
        return csv_file
    else:
        print("❌ Dice scraper failed")
        return None

if __name__ == "__main__":
    print("🎯 Testing Dice.com WarmLeads scraper...")
    
    scraper = DiceScraper()
    
    if scraper.scrape_jobs("python developer", "Nashville, TN", max_jobs=3):
        csv_file = scraper.save_to_csv()
        print(f"✅ SUCCESS! Found {scraper.get_leads_count()} leads")
        print(f"📄 Saved to: {csv_file}")
    else:
        print("❌ Scraper failed")
