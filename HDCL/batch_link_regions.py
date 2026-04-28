import csv
import json
import uuid
import os
import pandas as pd
from datetime import datetime

# --- CONFIGURATION ---
BASE_PATH = os.path.dirname(os.path.abspath(__file__))
CSV_DIR = os.path.join(BASE_PATH, "CSV/")
OUTPUT_DIR = os.path.join(BASE_PATH, "json_output/")
MASTER_CSV = os.path.abspath(os.path.join(BASE_PATH, "../tcsg_master_occupations.csv"))
DATA_ELEMENTS_XLSX = os.path.join(BASE_PATH, "hdcl_data_elements.xlsx")
DATA_DESCRIPTIONS_XLSX = os.path.join(BASE_PATH, "HDCL_data _descriptions.xlsx")

# Create output dir if it doesn't exist
os.makedirs(OUTPUT_DIR, exist_ok=True)

# Mapping from various region names to Excel REGION names
REGION_NAME_MAP = {
    "Atlanta Region": "ATLANTA_REGIONAL",
    "Central Savannah": "CENTRAL_SAVANNAH_RIVER",
    "Coastal Georgia": "COASTAL_GEORGIA",
    "Georgia Mountains": "GEORGIA_MOUNTAINS",
    "Heart of Georgia 2": "HEART_OF_GEORGIA",
    "Middle Georgia": "MIDDLE_GEORGIA",
    "Northeast Geogia ": "NORTHEAST_GEORGIA",
    "Northeast Geogia": "NORTHEAST_GEORGIA",
    "Northwest Georgia": "NORTHWEST_GEORGIA",
    "River Valley 2": "RIVER_VALLEY",
    "Southern Georgia": "SOUTHERN_GEORGIA",
    "Southwest Georgia": "SOUTHWEST_GEORGIA",
    "Statewide": "STATE",
    "Three Rivers 6": "THREE_RIVERS"
}

# Mapping from CSV filename prefix to Excel REGION name (fallback)
FILENAME_REGION_MAP = {
    "Atlanta_Region": "ATLANTA_REGIONAL",
    "Central_Savannah": "CENTRAL_SAVANNAH_RIVER",
    "Coastal_Georgia": "COASTAL_GEORGIA",
    "Georgia_Mountains": "GEORGIA_MOUNTAINS",
    "Heart_of_Georgia_2": "HEART_OF_GEORGIA",
    "Middle_Georgia": "MIDDLE_GEORGIA",
    "Northeast_Geogia_": "NORTHEAST_GEORGIA",
    "Northwest_Georgia": "NORTHWEST_GEORGIA",
    "River_Valley_2": "RIVER_VALLEY",
    "Southern_Georgia": "SOUTHERN_GEORGIA",
    "Southwest_Georgia": "SOUTHWEST_GEORGIA",
    "Statewide": "STATE",
    "Three Rivers_6": "THREE_RIVERS"
}

def load_master_lookup():
    """Creates a robust lookup table for SOC matching."""
    lookup = {}
    if not os.path.exists(MASTER_CSV):
        print(f"⚠️ Warning: Master CSV not found at {MASTER_CSV}")
        return lookup
        
    with open(MASTER_CSV, mode='r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            soc = row['Human Coding Scheme'].strip()
            lookup[soc] = {"guid": row['Identifier'], "uri": row['URI'], "title": row['Full Statement']}
            base_soc = soc.split('.')[0]
            if base_soc not in lookup:
                lookup[base_soc] = lookup[soc]
    return lookup

def load_excel_data():
    """Loads the extra data elements from Excel."""
    if not os.path.exists(DATA_ELEMENTS_XLSX):
        print(f"⚠️ Warning: Excel data file not found at {DATA_ELEMENTS_XLSX}")
        return {}
        
    df = pd.read_excel(DATA_ELEMENTS_XLSX)
    data_lookup = {}
    for _, row in df.iterrows():
        region = str(row['REGION']).strip()
        soc = str(row['SOC']).strip()
        row_dict = row.to_dict()
        clean_row = {k: (v if pd.notna(v) else "") for k, v in row_dict.items()}
        data_lookup[(region, soc)] = clean_row
    return data_lookup

def load_column_descriptions():
    """Loads column descriptions from the descriptors Excel file."""
    if not os.path.exists(DATA_DESCRIPTIONS_XLSX):
        print(f"⚠️ Warning: Descriptors Excel file not found at {DATA_DESCRIPTIONS_XLSX}")
        return {}
        
    try:
        df = pd.read_excel(DATA_DESCRIPTIONS_XLSX, sheet_name='Data Descriptions')
        # Use columns 'HDCL COLUMN' and 'DATA DESCRIPTION'
        desc_dict = dict(zip(df['HDCL COLUMN'], df['DATA DESCRIPTION']))
        return desc_dict
    except Exception as e:
        print(f"⚠️ Error reading descriptors: {e}")
        return {}

def process_file(csv_path, master_lookup, excel_data, column_descriptions):
    filename = os.path.basename(csv_path)
    is_master = filename == "HDCL_Master_2026.csv"
    
    # Identify default region from filename prefix
    default_excel_region = None
    for prefix, reg in FILENAME_REGION_MAP.items():
        if filename.startswith(prefix):
            default_excel_region = reg
            break
            
    if not default_excel_region and not is_master:
        print(f"❓ Unknown region for file: {filename}")
        return 0

    region_display_name = filename.replace("_HDCL_2026.csv", "").replace("_", " ")
    
    cf_items = []
    cf_associations = []
    namespace = uuid.uuid5(uuid.NAMESPACE_DNS, f"{filename}.georgiacase.org")

    with open(csv_path, mode='r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            soc = row['SOC'].strip()
            
            # Determine region for this row
            excel_region = default_excel_region
            if is_master:
                csv_region = row.get('REGION', '').strip()
                excel_region = REGION_NAME_MAP.get(csv_region)
            
            if not excel_region:
                continue

            match = master_lookup.get(soc) or master_lookup.get(soc.split('.')[0])
            
            if match:
                local_id = str(uuid.uuid5(namespace, f"{excel_region}-{soc}"))
                extra_data = excel_data.get((excel_region, soc), {})
                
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
                
                cf_associations.append({
                    "identifier": str(uuid.uuid4()),
                    "associationType": "exactMatchOf",
                    "originNodeURI": f"https://case.georgiacase.org/ims/case/v1p1/CFItems/{local_id}",
                    "destinationNodeURI": match['uri']
                })

    # Wrap in CASE Structure
    case_package = {
        "CFDocument": {
            "identifier": f"ga-hdcl-2026-{filename.lower().replace('.csv', '')}",
            "title": f"2026 {region_display_name} High-Demand Career List",
            "lastChangeDateTime": datetime.now().isoformat(),
            "customFields": {
                "columnDescriptions": column_descriptions
            }
        },
        "CFItems": cf_items,
        "CFAssociations": cf_associations
    }

    output_path = os.path.join(OUTPUT_DIR, filename.replace(".csv", ".json"))
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(case_package, f, indent=2)
    return len(cf_items)

if __name__ == "__main__":
    print("🚀 Loading lookup data...")
    master = load_master_lookup()
    excel = load_excel_data()
    descriptions = load_column_descriptions()
    
    print(f"📂 Starting Batch Process for files in {CSV_DIR}...")
    
    csv_files = sorted([f for f in os.listdir(CSV_DIR) if f.endswith(".csv")])
    for file in csv_files:
        count = process_file(os.path.join(CSV_DIR, file), master, excel, descriptions)
        print(f"✅ Processed {file}: {count} careers linked and enriched.")

    print(f"\n🚀 All regional CASE files are ready in: {OUTPUT_DIR}")
