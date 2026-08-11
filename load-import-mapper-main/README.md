# FedEx Load Import Mapper

A Python-based tool that converts raw FedEx carrier invoice files into the standardized ProShip/Banyan Technology load import CSV format, enabling on-time performance tracking.

> **Note on AI assistance:** This codebase was built and expanded with the assistance of Claude (Anthropic). The code is intentionally written to be well-structured, clearly commented, and AI-parseable — meaning if something breaks or needs updating, you can paste relevant files directly into Claude or another AI assistant and it will be able to understand and fix the logic without needing deep Python expertise.

---

## What It Does

- Reads raw FedEx invoice `.xlsx` files from the `FedEx Raw Files` folder
- Maps invoice columns to the 121-column ProShip load import format
- Auto-detects two FedEx invoice format families (standard and EDI/legacy)
- Filters out non-freight rows (pickups, metadata, freight-only services)
- Normalizes country codes, service types, dates, and addresses
- Outputs a clean `.csv` to the `FedEx Converted` folder ready for ProShip import
- Packaged as a single `.exe` — no Python install needed for end users

---

## Folder Structure (Shared Drive)

```
Load Import Converters\
    FedEx Load Import Mapper.exe    ← double-click to run
    FedEx Raw Files\                ← drop invoice files here
    FedEx Converted\                ← output CSVs appear here
```

---

## Project Structure (This Repo)

```
load-import-mapper/
├── app.py                  ← Tkinter UI (wraps the mapper for non-technical users)
├── main.py                 ← CLI entry point (for running via command line)
├── requirements.txt        ← Python dependencies
├── BUILD_INSTRUCTIONS.txt  ← How to rebuild the .exe
├── mappers/
│   ├── base_mapper.py      ← Abstract base class all carriers inherit from
│   └── fedex_mapper.py     ← FedEx-specific mapping logic (standard + EDI formats)
└── utils/
    └── constants.py        ← All service maps, skip codes, and the 121-column header
```

---

## Invoice Format Auto-Detection

The mapper automatically detects which FedEx invoice format it is reading:

| Format | Key Identifier | Service Column | Date Format |
|---|---|---|---|
| Standard (AIG, HLC, Raceway) | `Shipment Tracking Number` column | Text description | MM/DD/YYYY |
| EDI / Legacy (Aurora, etc.) | `Tracking Number` column (no "Shipment" prefix) | Numeric FSMS code | YYYYMMDD |

No user action required — just select the file and run.

---

## Key Mapping Defaults

| Field | Value |
|---|---|
| Pay Type | Prepaid |
| I Am The | Shipper |
| Awarded Carrier SCAC | PRSH |
| Account Number | PRSH |
| Shipping Mode | PARCEL |
| Equipment Type | Van-standard trailer |
| Product/Shipping Package Type | Boxes |
| Class | 50 |
| Product Qty / Shipping Qty | 1 |
| Raw / Carrier / Customer Charge | 0.01 |
| Dispatch Y/N | N |

---

## EDI Service Code Logic

The EDI format uses numeric/alpha FSMS codes in the `Svc` column. Resolution lives in `FedExMapper.resolve_edi_service()` in `fedex_mapper.py` and uses three structures defined in `constants.py`:

- **`FEDEX_CODE_SKIP`** — rows with these codes are dropped entirely (pickups, freight, TNT, metadata)
- **`FEDEX_CODE_SIMPLE`** — codes with a single unambiguous ProShip mapping
- **`FEDEX_CODE_DUAL`** — codes whose meaning depends on origin/destination country pair

### Country-based resolution rules

For dual-meaning codes (`01`, `03`, `06`):
- Same origin and destination country → domestic service (e.g. Priority Overnight)
- Different origin and destination country → international service (e.g. International Priority)

For code `20` (special case):
- US → US only → FedEx Express Saver
- Everything else → FedEx Ground

---

## Row Filtering

Rows are automatically dropped if:
- Service type is in the skip list (On-Call Pickup, Regular Pickup, freight codes, etc.)
- Required address fields are missing (Address, City, Zip, or Country on either shipper or consignee)

Dropped tracking numbers are logged in the UI log window for review.

---

## How to Run (End Users)

1. Copy invoice files into `FedEx Raw Files\`
2. Double-click `FedEx Load Import Mapper.exe`
3. Click **Add Files…** and select the invoice files
4. Confirm the output folder is `FedEx Converted\`
5. Click **▶ Run**
6. Import the output CSV into ProShip

---

## How to Rebuild the .exe (After Code Changes)

You need Python installed with PATH enabled. See `BUILD_INSTRUCTIONS.txt` for full detail.

**Quick version:**

```powershell
# Install dependencies (first time only)
python -m pip install pyinstaller pandas openpyxl xlrd

# Navigate to project folder
cd "path\to\load-import-mapper"

# Build
python -m PyInstaller --onefile --windowed --name "FedEx Load Import Mapper" --add-data "mappers;mappers" --add-data "utils;utils" app.py
```

Then copy `dist\FedEx Load Import Mapper.exe` to the shared `Load Import Converters` folder.

---

## How to Add a New FedEx Service Code

Open `utils/constants.py` and add the code to the appropriate section:

- If it should be **skipped** → add to `FEDEX_CODE_SKIP`
- If it has **one mapping regardless of country** → add to `FEDEX_CODE_SIMPLE`
- If it depends on **origin/destination country** → add to `FEDEX_CODE_DUAL`

Then rebuild the exe.

---

## How to Add a New Carrier

1. Create a new file `mappers/[carrier]_mapper.py`
2. Subclass `BaseMapper` and implement `transform()`
3. Register it in `main.py` under `CARRIER_REGISTRY`
4. Add a carrier option in `app.py` if needed

The FedEx mapper is the reference implementation — follow the same pattern.

---

## Dependencies

```
pandas
openpyxl
xlrd>=2.0.1
```

---

