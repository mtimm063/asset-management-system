#---------------------------------------------------------------------
# Program Name:  Asset Management System
# Author:        Michael Timm
# Date:          05Apr2026
# Description:   An inventory system for tracking IT asset using a
#                SQLite backend
#
#---------------------------------------------------------------------
# Program Inputs:   User selections, Hardware Specifications (Make,
#                   Model, S/N), Search Terms for Management
# Program Outputs:  Persistent SQLite DB, Formatted Text Reports
#                   
#---------------------------------------------------------------------

#------------------------------------------------------
# SECTION 1: DATABASE AND UTILITIES
#------------------------------------------------------
import sqlite3
from datetime import datetime

def setup_database():
    """
    Connect to or create the database file
    """
    connection = sqlite3.connect("inventory.db")
    cursor = connection.cursor()

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS assets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            
            -- ElectronicAsset Attributes (Parent)
            category TEXT,       -- Computing, Mobile, or Network
            asset_id TEXT UNIQUE,
            make TEXT,
            model TEXT,
            serial_number TEXT,
            status TEXT,
            location TEXT,

            -- Shared Attributes
            device_type TEXT,    -- Computing and Network
            os_version TEXT,     -- Computing and Mobile
            
            -- ComputingDevice Attributes (Child) 
            storage_cap_gb INTEGER,
            ram_gb INTEGER,
            
            -- MobileDevice Attributes (Child)
            imei_number TEXT,
            phone_number TEXT,
            
            -- NetworkHardware Attributes (Child)
            firmware_ver TEXT,
            port_count INTEGER,

            --  Date Field
            date_archived TEXT
        )
    ''')

    connection.commit()
    connection.close()
    print(">>> SUCCESS: Database initialized!")

def get_int_input(prompt):
    """
    Ensures the user enters a whole number before proceeding.
    """
    while True:
        value = input(prompt).strip()
        if value.isdigit():
            return int(value)
        print("\n*** ERROR: Invalid input. Please enter a number (e.g., 16).")

def get_required_input(prompt):
    """
    Forces the user to provide a non-empty string.
    """
    while True:
        data = input(prompt).strip()
        if data:
            return data
        print("\n*** ERROR: This field is required. Please enter a value.")

def get_filtered_assets(category_filter="ALL", include_archived=False):
    """
    Helper to fetch assets from DB based on category returning a list of rows.
    """
    connection = sqlite3.connect("inventory.db")
    cursor = connection.cursor()
    
    # Base logic for Category
    if category_filter == "ALL":
        query = "SELECT * FROM assets WHERE 1=1"
        params = []
    else:
        query = "SELECT * FROM assets WHERE category = ?"
        params = [category_filter]

    # Archive Filter
    if not include_archived:
        query += " AND status != 'Archived'"

    # Sorting
    query += " ORDER BY category ASC, asset_id ASC"
    
    cursor.execute(query, params)
    rows = cursor.fetchall()
    connection.close()
    return rows

#------------------------------------------------------
# SECTION 2: ASSET MANAGEMENT LOGIC
#------------------------------------------------------
def add_computing_device(asset_id, make, model, serial, status, location, device_type, os, storage, ram):
    """
    Adds a computing device to the database
    Ensures asset_id is unique and reports success or duplicate error
    """
    connection = sqlite3.connect("inventory.db")
    cursor = connection.cursor()
    try:
        cursor.execute('''
            INSERT INTO assets (category, asset_id, make, model, serial_number, status, location, device_type, os_version, storage_cap_gb, ram_gb)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', ("Computing Device", asset_id, make, model, serial, status, location, device_type, os, storage, ram))
        connection.commit()
        print(f"\n>>> SUCCESS: Added Computing Device: {asset_id}")
    except sqlite3.IntegrityError:
        print(f"*** ERROR: {asset_id} already exists.")
    finally:
        connection.close()

def add_mobile_device(asset_id, make, model, serial, status, location, os, imei, phone):
    """
    Adds a mobile device to the database
    Ensures asset_id is unique and reports success or duplicate error
    """
    connection = sqlite3.connect("inventory.db")
    cursor = connection.cursor()
    try:
        cursor.execute('''
            INSERT INTO assets (category, asset_id, make, model, serial_number, status, location, os_version, imei_number, phone_number)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', ("Mobile Device", asset_id, make, model, serial, status, location, os, imei, phone))
        connection.commit()
        print(f"\n>>> SUCCESS: Added Mobile Device: {asset_id}")
    except sqlite3.IntegrityError:
        print(f"*** ERROR: {asset_id} already exists.")
    finally:
        connection.close()

def add_network_hardware(asset_id, make, model, serial, status, location, device_type, firmware, ports):
    """
    Adds a network hardware device to the database
    Ensures asset_id is unique and reports success or duplicate error
    """
    connection = sqlite3.connect("inventory.db")
    cursor = connection.cursor()
    try:
        cursor.execute('''
            INSERT INTO assets (category, asset_id, make, model, serial_number, status, location, device_type, firmware_ver, port_count)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', ("Network Hardware", asset_id, make, model, serial, status, location, device_type, firmware, ports))
        connection.commit()
        print(f"\n>>> SUCCESS: Added Network Hardware: {asset_id}")
    except sqlite3.IntegrityError:
        print(f"*** ERROR: {asset_id} already exists.")
    finally:
        connection.close()

def manage_asset(search_term):
    """
    Allows managers and administrators to update status of assets.
    """
    connection = sqlite3.connect("inventory.db")
    cursor = connection.cursor()

    search_term = search_term.upper()

    # Look up asset by asset_id or serial_number
    query = ("SELECT make, model, asset_id, serial_number FROM assets WHERE  asset_id = ? OR serial_number = ?")
    cursor.execute(query, (search_term, search_term))
    asset = cursor.fetchone()
    
    if not asset:
        print(f"\n***  ERROR: Asset {search_term} not found")
        connection.close()
        return

    actual_id = asset[2]

    print(f"\nManaging Asset {actual_id} | {asset[0]} {asset[1]} S/N: {asset[3]}")
    print("1. Assign to Person (Checkout)")
    print("2. Send to Maintenance")
    print("3. Return to Stock")
    print("4. Custom Update (Manual Entry)")
    print("Q. Retrun to Main Menu")
    
    action = input("\nSelect an action (1-5): ")

    # Menu selections to with predefined statsu/location
    if action == "1":
        new_loc = get_required_input("Enter Person's Name or Device Location: ")
        new_stat = "In-Service"
    elif action == "2":
        new_loc = "Repair Shelf"
        new_stat = "Maintenance"
    elif action == "3":
        new_loc = "Asset Storage Room"
        new_stat = "In-Stock"
    elif action == "4":
        new_loc = get_required_input("Enter Custom Location: ")
        new_stat = get_required_input("Enter Custom Status: ")
    else:
        print("Exiting updating asset. Returning to Main Menu.")
        return

    # Apply update to database
    cursor.execute("UPDATE assets SET location = ?, status = ? WHERE asset_id = ?", 
                   (new_loc, new_stat, actual_id))
    connection.commit()
    connection.close()
    print(f"\n>>> UPDATE SUCCESSFUL: Asset is now {new_stat} at {new_loc}.")
    
def archive_asset(search_term):
    """
    Places asset in archive status.
    """
    today = datetime.now().strftime("%Y-%m-%d")
    
    connection = sqlite3.connect("inventory.db")
    cursor = connection.cursor()

    search_term = search_term.upper()

    # Look up asset by asset_id or serial_number
    query = ("SELECT make, model, serial_number, asset_id FROM assets WHERE  asset_id = ? OR serial_number = ?")
    cursor.execute(query, (search_term, search_term))
    asset = cursor.fetchone()

    if not asset:
        print(f"\n*** ERROR: Asset {search_term} not found")
        connection.close()
        return

    actual_id = asset[3]

    print(f"\nArchiving: {asset[0]} {asset[1]} (S/N: {asset[2]})")
    print("Please choose reason for archive:")
    print("1. End of life")
    print("2. Unrepairable")
    print("3. Lost/Missing")
    print("Q. Return to Main Menu")

    choice = input("\nPlease select an option: ")

    # Standardize archive reason label
    if choice == "1":
        new_loc = "EOL - To be recycled"
    elif choice == "2":
        new_loc = "BER - To be recycled"
    elif choice == "3":
        new_loc = "Missing/Unknown/Lost"
    else:
        print("Exiting archiving. Returning to Main Menu.")
        connection.close()
        return

    new_status = "Archived"

    # Apply update to database
    cursor.execute("UPDATE assets SET status = ?, location = ?, date_archived = ? WHERE asset_id = ?",
                   (new_status, new_loc, today, actual_id))
    connection.commit()
    connection.close()
    print(f"\n>>> SUCCESS: Asset {actual_id} has been marked as {new_status}.")
    
def generate_report(category_filter="ALL"):
    """
    Creates a .txt report of assets.
    """
    # Use helper to get the data
    rows = get_filtered_assets(category_filter, include_archived=True)

    if not rows:
        print(f"\n*** ERROR: No assets found to report for: {category_filter}")
        return

    # Determine filename based on filter
    if category_filter == "ALL":
        filename = "inventory_report_full.txt"
    else:
        filename = f"inventory_report_{category_filter.lower().replace(' ', '_')}.txt"

    print("\n--- REPORT TYPE ---")
    print("1. Active Assets Only")
    print("2. Full Inventory (Including Archives)")
    report_type = input("Selection: ")

    if report_type == "2":
        rows = get_filtered_assets(category_filter, include_archived=True)
        report_label = "FULL_HISTORY"
    elif report_type == "1":
        rows = get_filtered_assets(category_filter, include_archived=False)
        report_label = "ACTIVE_ONLY"
    else:
        print("\n*** ERROR: Invalid input. Not report generated. Returning to Main Menu.")
        return
    
    with open(filename, "w") as f:
        f.write("IT ASSET REPORT\n")
        f.write("="*60 + "\n")
        
        current_cat = ""
        
        for row in rows:
            # Category Header Logic
            if row[1] != current_cat:
                current_cat = row[1]
                f.write(f"\n[{current_cat.upper()}]\n")
                f.write("-" * 20 + "\n")
            
            # Define variables for every row
            asset_id = row[2]
            make = row[3]
            model = row[4]
            sn = row[5]
            status = row[6]
            loc = row[7]
            date_retired = row[16]
            
            # Basic info
            f.write(f"ID: {asset_id: <10} | {make} {model} | S/N: {sn}\n")
            f.write(f"   Status: {status: <12} | Location: {loc}\n")
            
            # Category specific specs
            if current_cat == "Computing Device":
                f.write(f"   Details:  Type: {row[8]} | OS: {row[9]} | Storage: {row[10]}GB | RAM: {row[11]}GB\n")
            
            elif current_cat == "Mobile Device":
                f.write(f"   Details:  OS: {row[9]} | IMEI: {row[12]} | Phone: {row[13]}\n")
            
            elif current_cat == "Network Hardware":
                f.write(f"   Details:  Type: {row[8]} | Firmware: {row[14]} | Ports: {row[15]}\n")

            if status == "Archived":
                f.write(f"    >>> RETIRED ON: {date_retired}\n")
            
            f.write("   " + "."*40 + "\n")

    print(f"\n>>> SUCCESS: Report generated: {filename}")

#------------------------------------------------------
# SECTION 3: INTERFACE AND MENUS
#------------------------------------------------------ 
def get_user_category_choice():
    """
    Standardized menu for selecting asset categories.
    Returns the string name of the category or 'ALL'.
    """
    print("\n--- SELECT CATEGORY ---")
    print("1. All Assets")
    print("2. Computing Device")
    print("3. Mobile Device")
    print("4. Network Hardware")
    print("Q. Return to Main Menu")
    
    choice = input("\nSelection: ")
    
    mapping = {
        "1": "ALL",
        "2": "Computing Device",
        "3": "Mobile Device",
        "4": "Network Hardware"
    }
    
    return mapping.get(choice)

def add_asset_menu():
    """
    Main entry point for adding assets. Gathers common data, 
    then branches to specific functions based on category.
    """
    print("\n--- ADD NEW ASSET ---")
    print("1. Computing Device (Laptop/Desktop)")
    print("2. Mobile Device (Phone/Tablet)")
    print("3. Network Hardware (Switch/Router)")
    print("Q. Cancel")
    
    cat_choice = input("\nSelect Category: ").upper()
    
    if cat_choice == "Q":
        print("Exiting updating asset. Returning to Main Menu.")
        return

    # Gather common data needed for all devices
    asset_id = get_required_input("Enter Asset ID: ").upper()
    make = get_required_input("Enter Make (e.g., Dell, Cisco, Apple): ").upper()
    model = get_required_input("Enter Model (e.g., Latitude, iPad): ").upper()
    serial = get_required_input("Enter Serial Number: ").upper()
    status = "In-Stock"  # Default for new items
    location = "Main Storage" # Default for new items

    # Branch to specific data gathering
    if cat_choice == "1":
        # Additional data for computer devices
        device_type = get_required_input("Device Type (Laptop/Desktop/Server): ").upper()
        os = get_required_input("Operating System: ").upper()
        storage = get_int_input("Storage Size (GB): ")
        ram = get_int_input("RAM Size (GB): ")

        print("\n--- REVIEW ENTRY ---")
        print(f"ID: {asset_id} | Make/Model: {make} {model}")
        print(f"Type: {device_type} | OS: {os} | RAM: {ram}GB | Storage: {storage}GB")
        
        confirm = input("\nDoes this look correct? (Y/N): ").strip().lower()
        
        if confirm == 'y':
            add_computing_device(asset_id, make, model, serial, status, location, device_type, os, storage, ram)
        else:
            print("\n*** ERROR: Entry cancelled. Returning to menu.")
            return 

    elif cat_choice == "2":
        # Additional data for mobile devices
        os = get_required_input("Operating System (iOS/Android): ")
        imei = get_required_input("IMEI Number: ")
        phone = get_required_input("Phone Number (or N/A): ")

        print("\n--- REVIEW ENTRY ---")
        print(f"ID: {asset_id} | Make/Model: {make} {model}")
        print(f"OS: {os} | IMEI: {imei} | Phone Number: {phone}")
        
        confirm = input("\nDoes this look correct? (Y/N): ").strip().lower()

        if confirm == 'y':
            add_mobile_device(asset_id, make, model, serial, status, location, os, imei, phone)
        else:
            print("\n*** ERROR: Entry cancelled. Returning to menu.")
            return

    elif cat_choice == "3":
        # Additional data for network hardware
        device_type = get_required_input("Device Type (Switch/Router/AP): ").upper()
        firmware = get_required_input("Firmware Version: ")
        ports = get_int_input("Port Count: ")
        
        print("\n--- REVIEW ENTRY ---")
        print(f"ID: {asset_id} | Make/Model: {make} {model}")
        print(f"Type: {device_type} | Firmware: {firmware} | Ports: {ports}")
        
        confirm = input("\nDoes this look correct? (Y/N): ").strip().lower()

        if confirm == 'y':
            add_network_hardware(asset_id, make, model, serial, status, location, device_type, firmware, ports)
        else:
            print("\n*** ERROR: Entry cancelled. Returning to menu.")
            return

    else:
        print("Invalid selection.")

def view_assets(category_filter="ALL"):
    """
    Displays filtered assets to the console with category-specific details.
    """
    rows = get_filtered_assets(category_filter)

    if not rows:
        print(f"\n*** ERROR: No active assets found for category: {category_filter}")
        return

    print(f"\n--- Current Active Inventory ({category_filter}) ---")
    print("-" * 50)
    
    for row in rows:
        # Display share fields
        cat = row[1]
        asset_id = row[2]
        make = row[3]
        model = row[4]
        sn = row[5]
        
        print(f"[{cat.upper()}] ID: {asset_id} | {make} {model} | S/N: {sn}")

        # Print category specific fields based on asset category
        if cat == "Computing Device":
            print(f"   Type: {row[8]} | OS: {row[9]} | RAM: {row[11]}GB")
        elif cat == "Mobile Device":
            print(f"   OS: {row[9]} | IMEI: {row[12]} | Phone Number: {row[13]}")
        elif cat == "Network Hardware":
            print(f"   Type: {row[8]} | Firmware: {row[14]} | Ports: {row[15]}")

def select_role():
    """
    Handles the initial login/role selection.
    """
    print("--- ASSET MANAGEMENT SYSTEM ---")
    print("1. Administrator")
    print("2. Manager")
    print("3. Employee")
    choice = input("Select your role: ")

    # Map menu selection for specific role
    if choice == "1":
        return "1", "Administrator"
    elif choice == "2":
        return "2", "Manager"
    else:
        # Defaulf for invalid input
        return "3", "Employee"

def main_menu():
    """
    Primary application loop.
    """
    # Get the role at the start
    role_id, role_name = select_role()

    while True:
        print(f"\n" + "="*30)
        print(f" MAIN MENU ({role_name} Mode)")
        print("="*30)
        print("1. View Active Asset Status")
    
        # Manager and Admin options
        if role_id in ["1", "2"]: 
            print("2. Assign/Manage Asset")
            print("3. Generate Printed Report")
        
        # Admin only options
        if role_id == "1": 
            print("4. Add New Asset")
            print("5. Archive Record")
        
        print("Q. Quit")
    
        choice = input("\nChoice: ").upper()

        # Process choices
        if choice == "1":
            selected_cat = get_user_category_choice()
            if selected_cat:
                view_assets(selected_cat)

        elif choice == "2" and role_id in ["1", "2"]:
            target = input("Enter Asset ID or S/N to Manage: ")
            manage_asset(target)

        elif choice == "3" and role_id in ["1", "2"]:
            selected_cat = get_user_category_choice()
            if selected_cat:
                generate_report(selected_cat)

        elif choice == "4" and role_id == "1":
            add_asset_menu() 

        elif choice == "5" and role_id == "1":
            target = input("Enter Asset ID or S/N to Archive: ")
            archive_asset(target)
    
        elif choice == "Q":
            print("Exiting system. Goodbye!")
            break 
    
        else:
            print("\nInvalid choice. Please select again.")
    
if __name__ == "__main__":
    setup_database()
    main_menu()
