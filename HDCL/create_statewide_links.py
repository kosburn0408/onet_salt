import csv
import json
import uuid
import os
import pandas as pd
from datetime import datetime

# --- CONFIGURATION ---
BASE_PATH = os.path.dirname(os.path.abspath(__file__))
MASTER_CSV = os.path.abspath(os.path.join(BASE_PATH, "../tcsg_master_occupations.csv"))
STATEWIDE_CSV = os.path.join(BASE_PATH, "CSV/Statewide_HDCL_2026.csv")
OUTPUT_JSON = os.path.join(BASE_PATH, "Statewide_HDCL_2026_Links.json")
DATA_ELEMENTS_XLSX = os.path.join(BASE_PATH, "hdcl_data_elements.xlsx")
DATA_DESCRIPTIONS_XLSX = os.path.join(BASE_PATH, "HDCL_data _descriptions.xlsx")

# Namespace for the new HDCL Items (different from Master to avoid ID collisions)
NAMESPACE_HDCL = uuid.uuid5(uuid.NAMESPACE_DNS, 'hdcl.georgiacase.org')

def load_master_lookup():
    """Creates a lookup table: {SOC_CODE: {GUID, URI, TITLE}}"""
    lookup = {}
    if not os.path.exists(MASTER_CSV):
        print(f"⚠️ Warning: Master CSV not found at {MASTER_CSV}")
        return lookup
        
    with open(MASTER_CSV, mode='r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            # O*NET uses 11-3071.03, HDCL uses 11-3071. 
            # We strip decimals for a broad match if needed.
            short_soc = row['Human Coding Scheme'].split('.')[0]
            lookup[short_soc] = {
                "guid": row['Identifier'],
                "uri": row['URI'],
                "title": row['Full Statement']
            }
    return lookup

def load_excel_data():
    """Loads the extra data elements from Excel for the STATE region."""
    if not os.path.exists(DATA_ELEMENTS_XLSX):
        print(f"⚠️ Warning: Excel data file not found at {DATA_ELEMENTS_XLSX}")
        return {}
        
    df = pd.read_excel(DATA_ELEMENTS_XLSX)
    # Filter for STATE region
    state_df = df[df['REGION'] == 'STATE']
    
    data_lookup = {}
    for _, row in state_df.iterrows():
        soc = str(row['SOC']).strip()
        # Convert row to dict, handling NaN values
        row_dict = row.to_dict()
        clean_row = {k: (v if pd.notna(v) else "") for k, v in row_dict.items()}
        data_lookup[soc] = clean_row
    return data_lookup

def load_column_descriptions():
    """Loads column descriptions from the descriptors Excel file."""
    if not os.path.exists(DATA_DESCRIPTIONS_XLSX):
        print(f"⚠️ Warning: Descriptors Excel file not found at {DATA_DESCRIPTIONS_XLSX}")
        return {}
        
    try:
        df = pd.read_excel(DATA_DESCRIPTIONS_XLSX, sheet_name='Data Descriptions')
        desc_dict = dict(zip(df['HDCL COLUMN'], df['DATA DESCRIPTION']))
        return desc_dict
    except Exception as e:
        print(f"⚠️ Error reading descriptors: {e}")
        return {}

def create_hdcl_derivative():
    master_lookup = load_master_lookup()
    excel_data = load_excel_data()
    column_descriptions = load_column_descriptions()
    cf_items = []
    cf_associations = []
    
    if not os.path.exists(STATEWIDE_CSV):
        print(f"❌ Error: Statewide CSV not found at {STATEWIDE_CSV}")
        return

    with open(STATEWIDE_CSV, mode='r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            soc = row['SOC'].strip()
            # Handle SOCs that might not have decimals in the HDCL file
            lookup_soc = soc.split('.')[0]
            
            if lookup_soc in master_lookup:
                master_info = master_lookup[lookup_soc]
                
                # 1. Create a unique ID for THIS specific listing on the 2026 Statewide list
                local_id = str(uuid.uuid5(NAMESPACE_HDCL, f"statewide-2026-{soc}"))
                
                # Get extra data from Excel
                extra_data = excel_data.get(soc, {})
                
                # 2. Define the Local Item (Derivative)
                item = {
                    "identifier": local_id,
                    "fullStatement": row['DESCRIPTION'],
                    "humanCodingScheme": soc,
                    "CFItemType": "High Demand Career",
                    "lastChangeDateTime": datetime.now().isoformat()
                }
                
                if extra_data:
                    item["customFields"] = extra_data
                    
                cf_items.append(item)
                
                # 3. Create the Association to the Master
                cf_associations.append({
                    "identifier": str(uuid.uuid4()),
                    "associationType": "exactMatchOf",
                    "originNodeURI": f"https://case.georgiacase.org/ims/case/v1p1/CFItems/{local_id}",
                    "destinationNodeURI": master_info['uri'],
                    "lastChangeDateTime": datetime.now().isoformat()
                })
            else:
                print(f"⚠️ Warning: SOC {soc} ({row['DESCRIPTION']}) not found in Master List.")

    # Wrap in a CFDocument
    case_package = {
        "CFDocument": {
            "identifier": "ga-statewide-hdcl-2026",
            "title": "2026 Georgia Statewide High-Demand Career List",
            "lastChangeDateTime": datetime.now().isoformat(),
            "customFields": {
                "columnDescriptions": column_descriptions
            }
        },
        "CFItems": cf_items,
        "CFAssociations": cf_associations
    }

    with open(OUTPUT_JSON, 'w', encoding='utf-8') as f:
        json.dump(case_package, f, indent=2)

if __name__ == "__main__":
    create_hdcl_derivative()
    print(f"✅ Success! Statewide Derivative created at: {OUTPUT_JSON}")
