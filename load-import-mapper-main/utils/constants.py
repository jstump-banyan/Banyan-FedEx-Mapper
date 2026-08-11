"""
constants.py
------------
All mapping constants for the Load Import Mapper.
Single source of truth — update here, nowhere else.
"""
"""
constants.py
All mapping constants for the Load Import Mapper.
"""

FEDEX_SERVICE_MAP: dict[str, str] = {
    "Express NonTrans":              "FedEx Express Saver",
    "FedEx 2Day":                    "FedEx 2Day",
    "FedEx 2Day AM":                 "FedEx 2Day A.M.",
    "FedEx Economy":                 "FedEx Ground",
    "FedEx First Overnight":         "FedEx First Overnight",
    "FedEx International Economy":   "FedEx International Economy",
    "FedEx International Priority":  "FedEx International Priority",
    "FedEx Intl Priority Express":   "FedEx International Priority Express",
    "FedEx Intl Connect Plus":       "FedEx International Connect Plus",
    "FedEx Priority Overnight":      "FedEx Priority Overnight",
    "FedEx Standard Overnight":      "FedEx Standard Overnight",
    "Ground":                        "FedEx Ground",
    "Home Delivery":                 "FedEx Home Delivery",
    "International Economy Freight": "FedEx International Economy",
    "International Ground":          "FedEx Ground",
    "International Priority":        "FedEx International Priority",
    "International Priority Freight":"FedEx International Priority",
}

FEDEX_SKIP_SERVICES: set[str] = {
    "On-Call Pickup",
    "Regular Pickup",
    "FedEx 3Day Freight",
}

FEDEX_CODE_SKIP: set[str] = {
    "00", "S7", "S8", "S9", "EI", "RS",
    "17", "18", "21", "31", "39", "57",
    "70", "80", "82", "83", "84", "86",
    "1P", "2P", "2A", "RL", "RM", "F4",
    "FC", "NM", "GV", "CZ",
    "22", "23", "24", "25", "26", "32",
    "T1", "T2", "T3", "T4", "T5", "T6",
    "S1", "S2", "S3", "S4", "S5", "S6",
}

FEDEX_CODE_SIMPLE: dict[str, str] = {
    "04": "FedEx International Economy",
    "05": "FedEx Standard Overnight",
    "49": "FedEx 2Day A.M.",
    "87": "FedEx SameDay",
    "88": "FedEx SameDay City",
    "90": "FedEx Home Delivery",
    "92": "FedEx Ground",
    "95": "FedEx Ground",
    "E1": "FedEx Priority Overnight Extra Hours",
    "E5": "FedEx Standard Overnight Extra Hours",
    "E6": "FedEx First Overnight Extra Hours",
    "EC": "FedEx International Connect Plus",
}

FEDEX_CODE_DUAL: dict[str, tuple] = {
    "01": ("FedEx Priority Overnight",  "FedEx International Priority"),
    "03": ("FedEx 2Day",                "FedEx International Economy"),
    "06": ("FedEx First Overnight",     "FedEx International First"),
    "20": ("FedEx Express Saver",       "FedEx Ground"),
}

LOAD_IMPORT_COLUMNS: list[str] = [
    "Load #", "Client Reference Number", "BOL#", "PO#", "Invoice ID#",
    "BillingID", "I Am The (Shipper, Consignee, or ThirdParty)",
    "Pay Type (Collect or Prepaid)", "Billing Company Name",
    "Billing Company Data Note", "Billing Address Name", "Billing Address 1",
    "Billing Address 2", "Billing City", "Billing State", "Billing Zip",
    "Billing Country", "Billing Contact Phone", "Billing Contact Fax",
    "Billing Contact Email", "Shipper Name", "Shipper Location Name",
    "Shipper Note", "Shipper Vendor Id", "Shipper DC Ref Number",
    "Shipper Address 1", "Shipper Address 2", "Shipper City", "Shipper State",
    "Shipper Zip", "Shipper Country", "Shipper Contact First Name",
    "Shipper Contact Last Name", "Shipper Contact Phone #",
    "Shipper Contact Phone Ext", "Shipper Contact Fax",
    "Shipper Contact Email Address", "Shipper Dock Name", "Shipper Dock Note",
    "Pick Up Date", "Shipper Dock Open Time", "Shipper Dock Pick up Time",
    "Shipper Dock Close Time", "Shipper Pickup Number",
    "Shipper Limited Access Type", "Consignee Name", "Consignee Location Name",
    "Consignee Note", "Consignee Vendor Id", "Consignee DC Ref Number",
    "Consignee Address 1", "Consignee Address 2", "Consignee City",
    "Consignee State", "Consignee Zip", "Consignee Country",
    "Consignee Contact First Name", "Consignee Contact Last Name",
    "Consignee Contact Phone #", "Consignee Contact Phone Ext",
    "Consignee Contact Fax", "Consignee Contact Email Address",
    "Consignee Dock Name", "Consignee Dock Note", "Delivery Date",
    "Consignee Dock Open Time", "Consignee Dock Delivery Time",
    "Consignee Dock Close Time", "Consignee Delivery Number",
    "Consignee Limited Access Type", "Product Qty", "Product Package Type",
    "SKU", "Description", "NMFC", "Class", "Product Weight", "Length",
    "Width", "Height", "Delivery Confirmation", "Declared Value",
    "Parcel COD Type", "Parcel COD Amount", "Additional Handling Y/N",
    "Large Package Y/N", "Dry Ice Y/N", "Dry Ice Weight", "Hazmat Y/N",
    "Hazmat UN Code", "Hazmat Class", "Hazmat Proper Shipping Name",
    "Hazmat Packaging Group", "Hazmat Contact Name", "Hazmat Phone Number",
    "Hazmat Phone Ext", "Hazmat Poison Y/N", "Shipping Mode", "Shipping Qty",
    "Shipping PackageType", "Additional Weight", "Equipment Type",
    "Special Instructions", "Accessorials (reference accessorial code tab)",
    "Declared Liability $", "COD $", "Awarded Carrier SCAC",
    "Awarded Carrier Service", "Raw Charge", "Carrier Charge",
    "Customer Charge", "Transit Time (days)", "Carrier Quote ID #", "Pro#",
    "Account Number", "Dispatch Y/N", "BOL Email", "Route #",
    "Get Market Rate", "Stop Number", "Tracking Number(s)",
]