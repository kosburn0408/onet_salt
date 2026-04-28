import csv
import json
import os
from datetime import datetime

# --- CONFIGURATION ---
INPUT_FILE = os.path.expanduser("~/Products/ONET/tcsg_master_occupations.csv")
OUTPUT_FILE = os.path.join(os.path.expanduser("~/Products/ONET/"), "tcsg_master_registry.json")

def convert_csv_to_case():
    cf_items = []
    
    # Read the CSV you just generated
    with open(INPUT_FILE, mode='r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            # Building the CASE CFItem structure
            item = {
                "identifier": row['Identifier'],
                "uri": row['URI'],
                "fullStatement": row['Full Statement'],
                "humanCodingScheme": row['Human Coding Scheme'],
                "lastChangeDateTime": datetime.now().isoformat(),
                "CFItemType": row['Item Type'],
                "language": "en"
            }
            cf_items.append(item)

    # Wrap it in a CFDocument (The Framework)
    case_framework = {
        "CFDocument": {
            "identifier": "tcsg-master-occupational-registry-2026",
            "uri": "https://tcsg.georgiacase.org/ims/case/v1p1/CFDocuments/tcsg-master-registry",
            "title": "TCSG Master Occupational Registry",
            "lastChangeDateTime": datetime.now().isoformat(),
            "language": "en",
            "version": "1.0"
        },
        "CFItems": cf_items
    }

    # Save as JSON
    with open(OUTPUT_FILE, 'w', encoding='utf-8') as f:
        json.dump(case_framework, f, indent=2)

if __name__ == "__main__":
    if os.path.exists(INPUT_FILE):
        convert_csv_to_case()
        print(f"✅ Success! CASE JSON created at: {OUTPUT_FILE}")
    else:
        print(f"❌ Error: {INPUT_FILE} not found. Run the fetch script first!")