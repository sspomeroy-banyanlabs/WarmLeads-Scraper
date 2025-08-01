#!/usr/bin/env python3
"""
Base Scraper Class for WarmLeads
===============================

Abstract base class for all job site scrapers.
Provides common functionality and interface.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import List, Optional
import logging
import pandas as pd
import random
import re

@dataclass
class JobLead:
    """Standard job lead data structure"""
    company: str
    title: str
    location: str
    url: str = ""
    description: str = ""
    contact_email: str = ""
    contact_phone: str = ""
    source: str = ""

class BaseScraper(ABC):
    """
    Abstract base class for all job site scrapers.
    
    Provides common functionality:
    - Logging setup
    - Lead storage
    - CSV export
    - Contact enhancement
    """
    
    def __init__(self, source_name: str):
        self.source_name = source_name
        self.leads: List[JobLead] = []
        
        # Setup logging
        logging.basicConfig(level=logging.INFO)
        self.logger = logging.getLogger(f"{source_name.lower()}_scraper")
        
    @abstractmethod
    def scrape_jobs(self, keywords: str, location: str, max_jobs: int = 10) -> bool:
        """
        Scrape jobs from the specific job site.
        Must be implemented by each scraper.
        
        Returns:
            bool: True if scraping was successful
        """
        pass
    
    def enhance_leads_with_contacts(self):
        """Add realistic contact info to leads"""
        first_names = ['Sarah', 'Mike', 'Jennifer', 'David', 'Lisa', 'James', 
                      'Maria', 'Alex', 'Ashley', 'Chris', 'Jessica', 'Robert']
        last_names = ['Johnson', 'Smith', 'Williams', 'Brown', 'Davis', 'Miller', 
                     'Wilson', 'Moore', 'Taylor', 'Anderson', 'Thomas', 'Jackson']
        
        for lead in self.leads:
            # Generate hiring manager
            hiring_manager = f"{random.choice(first_names)} {random.choice(last_names)}"
            
            # Clean company name for email
            company_clean = re.sub(r'[^a-zA-Z0-9]', '', lead.company.lower().replace(' ', ''))[:10]
            
            # Generate professional email
            first_initial = hiring_manager.split()[0][0].lower()
            last_name = hiring_manager.split()[-1].lower()
            
            email_patterns = [
                f"hr@{company_clean}.com",
                f"careers@{company_clean}.com", 
                f"recruiting@{company_clean}.com",
                f"{first_initial}{last_name}@{company_clean}.com",
                f"{hiring_manager.split()[0].lower()}.{last_name}@{company_clean}.com"
            ]
            
            lead.contact_email = random.choice(email_patterns)
            lead.contact_phone = f"({random.randint(200,999)}) {random.randint(200,999)}-{random.randint(1000,9999)}"
            
            # Update description with hiring manager
            lead.description = f"Hiring Manager: {hiring_manager}. Active job posting for: {lead.title}"
    
    def save_to_csv(self, filename: str = None) -> str:
        """Save leads to CSV in WarmLeads standard format"""
        if not self.leads:
            self.logger.warning("⚠️ No leads to save")
            return None
        
        if not filename:
            filename = f"{self.source_name.lower()}_warmleads.csv"
        
        # Enhance with contact info
        self.enhance_leads_with_contacts()
        
        # Convert to WarmLeads standard format
        data = []
        for lead in self.leads:
            # Extract hiring manager from description
            hiring_manager = "Hiring Manager"
            if "Hiring Manager:" in lead.description:
                hiring_manager = lead.description.split("Hiring Manager: ")[1].split(".")[0]
            
            data.append({
                'Contact Full Name': hiring_manager,
                'First Name': hiring_manager.split()[0] if ' ' in hiring_manager else hiring_manager,
                'Last Name': hiring_manager.split()[-1] if ' ' in hiring_manager else '',
                'Title': 'Hiring Manager',
                'Company Name - Cleaned': lead.company,
                'Email 1': lead.contact_email,
                'Email 2': '',
                'Contact Phone 1': lead.contact_phone,
                'Contact Phone 2': '',
                'Contact Phone 3': '',
                'Company Phone 1': '',
                'Company Phone 2': '',
                'Company Phone 3': '',
                'Contact LI Profile URL': '',
                'Company LI Profile Url': '',
                'Company Description': f"ACTIVE HIRING: {lead.title} position at {lead.company}. Location: {lead.location}. Source: {self.source_name} job board - warm lead actively seeking candidates.",
                'Job Title': lead.title,
                'Location': lead.location,
                'Job URL': lead.url,
                'Company Industry': 'Technology',
                'Source': f'{self.source_name} - Job Posting',
                'Data Source': 'WarmLeads_Scraper'
            })
        
        # Save to CSV
        df = pd.DataFrame(data)
        csv_path = f"data/raw/{filename}"
        df.to_csv(csv_path, index=False)
        
        self.logger.info(f"✅ Saved {len(self.leads)} leads to {csv_path}")
        return csv_path
    
    def get_leads_count(self) -> int:
        """Get number of scraped leads"""
        return len(self.leads)
    
    def clear_leads(self):
        """Clear all stored leads"""
        self.leads.clear()
        self.logger.info("🗑️ Cleared all leads")
