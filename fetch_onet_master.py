import requests
import csv
import uuid
import os
import time

# --- CONFIGURATION ---
API_KEY = 'TgB51-6iBfV-dwU5d-YQr5H' 
# NOTE: V2 uses a different base URL than the one in the older docs
BASE_URL = "https://api-v2.onetcenter.org/online/occupations/"

OUTPUT_DIR = os.path.expanduser("~/Products/ONET/")
OUTPUT_FILE = os.path.join(OUTPUT_DIR, "tcsg_master_occupations.csv")
NAMESPACE_TCSG = uuid.uuid5(uuid.NAMESPACE_DNS, 'tcsg.georgiacase.org')

def get_deterministic_uuid(soc_code):
    return str(uuid.uuid5(NAMESPACE_TCSG, soc_code))

def fetch_onet_occupations():
    # V2 strictly uses the X-API-Key header
    headers = {
        'X-API-Key': API_KEY,
        'Accept': 'application/json'
    }
    
    all_occupations = []
    start = 1
    total = 1 
    
    print(f"🚀 Connecting to O*NET API v2.0 at api-v2.onetcenter.org...")

    while start <= total:
        # V2 uses start and end parameters for pagination
        params = {
            'start': start,
            'end': start + 99
        }
        
        response = requests.get(BASE_URL, headers=headers, params=params)
        
        if response.status_code != 200:
            print(f"❌ Error: {response.status_code}")
            print(f"Details: {response.text}")
            break
            
        data = response.json()
        total = data.get('total', 0)
        batch = data.get('occupation', [])
        all_occupations.extend(batch)
        
        print(f"📦 Progress: {len(all_occupations)} / {total} occupations retrieved...")
        
        start += 100
        time.sleep(0.2) # Polite rate limiting

    return all_occupations

def save_to_case_csv(occupations):
    headers = ['Identifier', 'Full Statement', 'Human Coding Scheme', 'Item Type', 'URI']
    
    with open(OUTPUT_FILE, mode='w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=headers)
        writer.writeheader()
        
        for occ in occupations:
            soc_code = occ['code']
            guid = get_deterministic_uuid(soc_code)
            
            writer.writerow({
                'Identifier': guid,
                'Full Statement': occ['title'],
                'Human Coding Scheme': soc_code,
                'Item Type': 'Occupation',
                'URI': f"https://tcsg.georgiacase.org/ims/case/v1p1/CFItems/{guid}"
            })

if __name__ == "__main__":
    if not os.path.exists(OUTPUT_DIR):
        os.makedirs(OUTPUT_DIR)
        
    data = fetch_onet_occupations()
    if data:
        save_to_case_csv(data)
        print(f"\n✅ Success! {len(data)} items saved to: {OUTPUT_FILE}")