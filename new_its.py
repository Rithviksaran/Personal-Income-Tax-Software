import mysql.connector
import sys

# Database Configuration
db_config = {
    "host": "localhost",
    "user": "root",
    "password": "",
    "database": "INCOME_TAX_SOFTWARE"
}

try:
    db = mysql.connector.connect(**db_config)
    cursor = db.cursor()
except mysql.connector.Error as err:
    print(f"Error: {err}")
    sys.exit()

def calculate_tax(income):
    """Calculates tax based on Indian New Tax Regime slabs."""
    if income <= 300000:
        tax = 0
        slab = "0%"
    elif 300000 < income <= 700000:
        tax = (income - 300000) * 0.05
        slab = "5%"
    elif 700000 < income <= 1000000:
        tax = 20000 + (income - 700000) * 0.10
        slab = "10%"
    elif 1000000 < income <= 1200000:
        tax = 50000 + (income - 1000000) * 0.15
        slab = "15%"
    elif 1200000 < income <= 1500000:
        tax = 80000 + (income - 1200000) * 0.20
        slab = "20%"
    else:
        tax = 140000 + (income - 1500000) * 0.30
        slab = "30%"
    
    tax_percentage = (tax / income * 100) if income > 0 else 0
    return tax, slab, tax_percentage

print("===== PERSONAL TAX SOFTWARE =====")

# Loop to keep the program running until Option 3 is selected
while True:
    try:
        # Check if user is new
        is_new = input("\nAre you a new user? (yes/no): ").lower().strip()
        
        if is_new == 'yes':
            print("\n--- Register New User ---")
            bank_no = input("Enter Bank Account Number: ")
            name = input("Enter Full Name: ")
            init_income = float(input("Enter Initial Annual Income: "))
            
            # Insert into DETAILS table
            cursor.execute("INSERT INTO DETAILS (BANK_ACCOUNT_NO, NAME, INCOME_BEFORE_TAX) VALUES (%s, %s, %s)", 
                           (bank_no, name, init_income))
            
            # Calculate and insert into COMPUTED_TAX so the record exists for future updates
            tax, slab, percent = calculate_tax(init_income)
            remaining = init_income - tax
            cursor.execute("INSERT INTO COMPUTED_TAX (BANK_ACCOUNT_NO, TAX_PAYABLE, SLAB_REFERRED, INCOME_AFTER_TAX) VALUES (%s, %s, %s, %s)",
                           (bank_no, tax, slab, remaining))
            
            db.commit()
            print(f"User {name} registered successfully!")

        print("\nMain Menu:")
        print("1. View Dashboard\n2. Update Data\n3. Exit")
        choice = int(input("Enter your choice (1, 2, or 3): "))

        if choice == 1:
            bank_acc_no = input("Enter BANK_ACCOUNT_NO: ")
            query = """
                SELECT 
                    d.INCOME_BEFORE_TAX, 
                    c.INCOME_AFTER_TAX, 
                    c.TAX_PAYABLE, 
                    c.SLAB_REFERRED, 
                    c.TIME
                FROM DETAILS d 
                JOIN COMPUTED_TAX c ON d.BANK_ACCOUNT_NO = c.BANK_ACCOUNT_NO 
                WHERE d.BANK_ACCOUNT_NO = %s;
            """
            cursor.execute(query, (bank_acc_no,))
            result = cursor.fetchone()
            
            if result:
                ibt, iat, tp, slab, time = result
                print("\n--- DASHBOARD ---")
                print(f"Income Before Tax: ₹{ibt}")
                print(f"Income After Tax:  ₹{iat}")
                print(f"Tax Payable:       ₹{tp}")
                print(f"Slab Referred:     {slab}")
                print(f"Last Updated:      {time}")
            else:
                print("No record found for this Account Number.")

        elif choice == 2:
            bank_acctno = input("Enter your bank account number: ")
            income = float(input("Enter your updated annual income in ₹: "))
            
            # Update the main Details table
            cursor.execute("UPDATE DETAILS SET INCOME_BEFORE_TAX = %s WHERE BANK_ACCOUNT_NO = %s", (income, bank_acctno))
            
            # Calculate New Tax
            tax, slab_label, tax_percent = calculate_tax(income)
            remaining = income - tax
            
            # Update the Computed table
            update_tax_query = """
                UPDATE COMPUTED_TAX 
                SET TAX_PAYABLE = %s, SLAB_REFERRED = %s, INCOME_AFTER_TAX = %s 
                WHERE BANK_ACCOUNT_NO = %s
            """
            cursor.execute(update_tax_query, (tax, slab_label, remaining, bank_acctno))
            
            db.commit()
            
            print("\n===== TAX SUMMARY UPDATED =====")
            print(f"Total Income: ₹{income}")
            print(f"Tax Payable:  ₹{tax} ({slab_label} Slab)")
            print(f"Effective Tax Rate: {tax_percent:.2f}%")
            print(f"Net Income:   ₹{remaining}")

        elif choice == 3:
            print("Shutting down. Goodbye!")
            break # Exit the while loop
        
        else:
            print("Invalid selection. Please try again.")

    except ValueError:
        print("Error: Please enter a valid numeric value.")
    except mysql.connector.Error as err:
        print(f"Database Error: {err}")
        db.rollback()

# Cleanup
if db.is_connected():
    cursor.close()
    db.close()