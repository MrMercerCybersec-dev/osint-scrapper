import os
import re
import random
import requests
from bs4 import BeautifulSoup
from PIL import Image
from PIL.ExifTags import TAGS
from urllib.parse import urljoin, urlparse

# --- SYSTEM BANNER WITH CUSTOM ASCII ART ---
BANNER = r"""
 ██████╗ ███████╗██╗███╗   ██╗████████╗    ███╗   ███╗██████╗ 
██╔═══██╗██╔════╝██║████╗  ██║╚══██╔══╝    ████╗ ████║██╔══██╗
██║   ██║███████╗██║██╔██╗ ██║   ██║       ██╔████╔██║██████╔╝
██║   ██║╚════██║██║██║╚██╗██║   ██║       ██║╚██╔╝██║██╔══██╗
╚██████╔╝███████║██║██║ ╚████║   ██║       ██║ ╚═╝ ██║██║  ██║
 ╚═════╝ ╚══════╝╚═╝╚═╝  ╚═══╝   ╚═╝       ╚═╝     ╚═╝╚═╝  ╚═╝
                M  E  R  C  E  R      S  E  C  
        >> Automated OSINT & Metadata Reconnaissance Tool <<
"""
print(BANNER)

# Rotational User-Agents to mimic real browser traffic patterns
USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.2 Safari/605.1.15",
    "Mozilla/5.0 (X11; Linux x86_64; rv:109.0) Gecko/20100101 Firefox/119.0"
]

class OsintScraper:
    def __init__(self, target_url):
        self.target_url = target_url
        self.domain = urlparse(target_url).netloc
        self.headers = {"User-Agent": random.choice(USER_AGENTS)}
        self.session = requests.Session()
        
        # Output directory structure
        self.output_dir = f"recon_{self.domain.replace('.', '_')}"
        os.makedirs(f"{self.output_dir}/media", exist_ok=True)

    def harvest_intel(self):
        """Fetches the target page and runs regex patterns against the raw content"""
        print(f"[*] Initializing connection pipeline to: {self.target_url}")
        try:
            response = self.session.get(self.target_url, headers=self.headers, timeout=15)
            if response.status_code != 200:
                print(f"[!] Target returned non-200 status code: {response.status_code}")
                return None
            return response.text
        except Exception as e:
            print(f"[!] Pipeline connection failure: {e}")
            return None

    def parse_footprints(self, html_content):
        """Scans the page structure for specific target intelligence data points"""
        print("[*] Parsing asset page structure for intelligence footprints...")
        soup = BeautifulSoup(html_content, 'html.parser')
        
        # 1. Regex Intelligence Extractions
        emails = set(re.findall(r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}', html_content))
        phone_patterns = set(re.findall(r'\+?\d{1,4}?[-.\s]?\(?\d{1,3}?\)?[-.\s]?\d{1,4}[-.\s]?\d{1,4}[-.\s]?\d{1,9}', html_content))
        
        print(f"[+] Harvested {len(emails)} Unique Email Addresses.")
        print(f"[+] Harvested {len(phone_patterns)} Potential Phone Identifiers.")

        # 2. Extract Internal/External Endpoint Links
        endpoints = set()
        for anchor in soup.find_all('a', href=True):
            full_url = urljoin(self.target_url, anchor['href'])
            endpoints.add(full_url)

        # 3. Target Media Mapping (Image Analysis Queue)
        images_queued = []
        for img in soup.find_all('img', src=True):
            img_url = urljoin(self.target_url, img['src'])
            if any(img_url.lower().endswith(ext) for ext in ['.jpg', '.jpeg', '.png']):
                images_queued.append(img_url)

        return {
            "emails": list(emails),
            "phones": list(phone_patterns),
            "endpoints": list(endpoints),
            "images": images_queued
        }

    def analyze_image_metadata(self, img_url):
        """Downloads discovered images locally to strip and parse hidden EXIF metadata profiles"""
        try:
            img_name = os.path.basename(urlparse(img_url).path)
            local_path = os.path.join(self.output_dir, "media", img_name)
            
            # Download the target asset
            img_data = self.session.get(img_url, headers=self.headers, timeout=10).content
            with open(local_path, 'wb') as f:
                f.write(img_data)
                
            # Parse standard JPEG/TIFF EXIF data headers
            image = Image.open(local_path)
            exif_data = image._getexif()
            
            if exif_data:
                print(f"\n[!] ALERT: Hidden EXIF Data Found in: {img_name}")
                for tag_id, value in exif_data.items():
                    tag_name = TAGS.get(tag_id, tag_id)
                    # Filter for specific points of high-value investigative metrics
                    if tag_name in ['Make', 'Model', 'DateTime', 'Software', 'GPSInfo']:
                        print(f"    -> {tag_name}: {value}")
        except Exception:
            # Handles compression variants or images missing metadata headers silently
            pass

    def run(self):
        html = self.harvest_intel()
        if not html:
            return
            
        intel_report = self.parse_footprints(html)
        
        # Analyze downloaded media properties if present
        if intel_report["images"]:
            print(f"[*] Processing {len(intel_report['images'])} discovered assets for metadata disclosure mapping...")
            for img_endpoint in intel_report["images"][:5]: # Hard cap limit at 5 targets to maintain focus
                self.analyze_image_metadata(img_endpoint)

        # Commit final structure data reports to disk
        report_path = os.path.join(self.output_dir, "recon_brief.json")
        with open(report_path, 'w') as out:
            import json
            json.dump(intel_report, out, indent=4)
        print(f"\n[+] Execution chain finalized. Target metrics written to: {report_path}")

if __name__ == "__main__":
    target = input("Enter target exploration URL (e.g., https://example.com): ").strip()
    if not target.startswith(('http://', 'https://')):
        target = 'https://' + target
        
    scraper = OsintScraper(target)
    scraper.run()
