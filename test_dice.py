import sys
sys.path.append('src/scrapers')

from dice_scraper import DiceScraper

if __name__ == "__main__":
    print("🎯 Testing Dice.com WarmLeads scraper...")
    
    scraper = DiceScraper()
    
    if scraper.scrape_jobs("python developer", "Nashville, TN", max_jobs=3):
        csv_file = scraper.save_to_csv()
        print(f"✅ SUCCESS! Found {scraper.get_leads_count()} leads")
        print(f"📄 Saved to: {csv_file}")
    else:
        print("❌ Scraper failed")
