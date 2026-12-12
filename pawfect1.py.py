

import sqlite3
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from datetime import datetime
import os

# ==========================================
# PAWFECT STORE - BUSINESS ANALYTICS PROJECT
# ==========================================

conn = sqlite3.connect("pawfect_store.db")
cursor = conn.cursor()

# ==========================================
# 1. CREATE DATABASE TABLES
# ==========================================

cursor.execute("""
CREATE TABLE IF NOT EXISTS Products (
    product_id TEXT PRIMARY KEY,
    product_name TEXT NOT NULL,
    pet_type TEXT,
    category TEXT,
    brand TEXT,
    pack_size TEXT,
    purchase_cost REAL,
    selling_price REAL,
    stock INTEGER,
    quantity_sold INTEGER DEFAULT 0
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS Sales (
    sale_id INTEGER PRIMARY KEY AUTOINCREMENT,
    product_id TEXT,
    customer_id TEXT,
    quantity INTEGER,
    sale_price REAL,
    revenue REAL,
    sale_date TEXT
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS Customers (
    customer_id TEXT PRIMARY KEY,
    customer_name TEXT
)
""")

conn.commit()


# ==========================================
# 2. PRODUCT CLASS
# ==========================================

class Product:

    def __init__(self, product_id, product_name, pet_type,
                 category, brand, pack_size, purchase_cost,
                 selling_price, stock, quantity_sold=0):

        self.product_id = product_id
        self.product_name = product_name
        self.pet_type = pet_type
        self.category = category
        self.brand = brand
        self.pack_size = pack_size
        self.purchase_cost = purchase_cost
        self.selling_price = selling_price
        self.stock = stock
        self.quantity_sold = quantity_sold

    def display(self):
        print("\nProduct ID:", self.product_id)
        print("Product Name:", self.product_name)
        print("Pet Type:", self.pet_type)
        print("Category:", self.category)
        print("Brand:", self.brand)
        print("Pack Size:", self.pack_size)
        print("Purchase Cost:", self.purchase_cost)
        print("Selling Price:", self.selling_price)
        print("Stock:", self.stock)
        print("Quantity Sold:", self.quantity_sold)


# ==========================================
# 3. ADD PRODUCT
# ==========================================

def add_product():

    print("\n--- ADD NEW PRODUCT ---")

    try:
        product_id = input("Enter Product ID: ").strip()
        product_name = input("Enter Product Name: ").strip()
        pet_type = input("Enter Pet Type: ").strip().title()
        category = input("Enter Category: ").strip().title()
        brand = input("Enter Brand: ").strip().title()
        pack_size = input("Enter Pack Size: ").strip()

        purchase_cost = float(input("Enter Purchase Cost: "))
        selling_price = float(input("Enter Selling Price: "))
        stock = int(input("Enter Stock Quantity: "))

        if not all([product_id, product_name, pet_type,
                    category, brand, pack_size]):
            print("All fields are required.")
            return

        if purchase_cost < 0 or selling_price < 0 or stock < 0:
            print("Prices and stock cannot be negative.")
            return

        cursor.execute("""
        INSERT INTO Products VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (product_id, product_name, pet_type, category,
              brand, pack_size, purchase_cost, selling_price,
              stock, 0))

        conn.commit()
        print("Product added successfully!")

    except sqlite3.IntegrityError:
        print("Product ID already exists!")

    except ValueError:
        print("Enter valid numeric values!")


# ==========================================
# 4. SEARCH INVENTORY
# ==========================================

def search_inventory():

    search = input("Enter Product ID or Name: ").strip()

    df = pd.read_sql_query("""
    SELECT * FROM Products
    WHERE product_id LIKE ? OR product_name LIKE ?
    """, conn, params=('%' + search + '%', '%' + search + '%'))

    if df.empty:
        print("Product not found!")
    else:
        print(df.to_string(index=False))


# ==========================================
# 5. VIEW ALL PRODUCTS
# ==========================================

def view_products():

    df = pd.read_sql_query(
        "SELECT * FROM Products", conn
    )

    if df.empty:
        print("No products available.")
    else:
        print("\n--- PRODUCT INVENTORY ---")
        print(df.to_string(index=False))


# ==========================================
# 6. CALCULATE GROSS MARGIN
# ==========================================

def calculate_margin(purchase_cost, selling_price):

    if selling_price <= 0:
        return 0

    margin = (
        (selling_price - purchase_cost) /
        selling_price
    ) * 100

    return round(margin, 2)


# ==========================================
# 7. RECORD PET PRODUCT SALE
# ==========================================

def record_pet_product_sale():

    print("\n--- RECORD SALES ---")

    product_id = input("Enter Product ID: ").strip()

    try:
        quantity = int(input("Enter Quantity Sold: "))

        if quantity <= 0:
            print("Quantity must be positive.")
            return

        cursor.execute("""
        SELECT product_name, selling_price, stock
        FROM Products WHERE product_id = ?
        """, (product_id,))

        product = cursor.fetchone()

        if product is None:
            print("Product not found!")
            return

        name, price, stock = product

        if quantity > stock:
            print("Insufficient stock!")
            return

        customer_id = input(
            "Enter Customer ID (press Enter to skip): "
        ).strip()

        if customer_id:
            customer_name = input("Enter Customer Name: ").strip()

            cursor.execute("""
            INSERT OR IGNORE INTO Customers
            VALUES (?, ?)
            """, (customer_id, customer_name))

        revenue = quantity * price

        cursor.execute("""
        UPDATE Products
        SET stock = stock - ?,
            quantity_sold = quantity_sold + ?
        WHERE product_id = ?
        """, (quantity, quantity, product_id))

        cursor.execute("""
        INSERT INTO Sales
        (product_id, customer_id, quantity,
         sale_price, revenue, sale_date)
        VALUES (?, ?, ?, ?, ?, ?)
        """, (product_id, customer_id or None,
              quantity, price, revenue,
              datetime.now().strftime("%Y-%m-%d %H:%M:%S")))

        conn.commit()

        print("\nSale recorded successfully!")
        print("Product:", name)
        print("Quantity:", quantity)
        print("Total Revenue: Rs.", revenue)

    except ValueError:
        print("Invalid quantity!")


# ==========================================
# 8. UPDATE STOCK
# ==========================================

def update_stock():

    product_id = input("Enter Product ID: ").strip()

    try:
        quantity = int(input("Enter Additional Stock: "))

        if quantity <= 0:
            print("Quantity must be positive.")
            return

        cursor.execute("""
        UPDATE Products
        SET stock = stock + ?
        WHERE product_id = ?
        """, (quantity, product_id))

        conn.commit()

        if cursor.rowcount:
            print("Stock updated successfully!")
        else:
            print("Product not found!")

    except ValueError:
        print("Enter valid quantity!")


# ==========================================
# 9. CHECK LOW STOCK
# ==========================================

def check_stock_level():

    df = pd.read_sql_query("""
    SELECT product_id, product_name, stock
    FROM Products
    WHERE stock <= 10
    ORDER BY stock ASC
    """, conn)

    print("\n--- LOW STOCK PRODUCTS ---")

    if df.empty:
        print("No low-stock products.")
    else:
        print(df.to_string(index=False))


# ==========================================
# 10. DATA CLEANING
# ==========================================

def clean_data():

    df = pd.read_sql_query(
        "SELECT * FROM Products", conn
    )

    if df.empty:
        print("No data available.")
        return

    print("\n--- DATA CLEANING REPORT ---")

    print("\nDuplicate Product IDs:")
    print(df[df.duplicated("product_id", keep=False)])

    print("\nMissing Values:")
    print(df.isnull().sum())

    print("\nMissing Pet or Category:")
    print(df[
        df["pet_type"].isna() |
        df["category"].isna() |
        (df["pet_type"].astype(str).str.strip() == "") |
        (df["category"].astype(str).str.strip() == "")
    ])

    print("\nInvalid Prices:")
    print(df[
        (df["purchase_cost"] < 0) |
        (df["selling_price"] < 0)
    ])

    print("\nNegative Stock:")
    print(df[df["stock"] < 0])

    # Standardize text labels
    for col in ["pet_type", "category", "brand"]:
        df[col] = (
            df[col].fillna("Unknown")
            .astype(str).str.strip().str.title()
        )

    # Remove duplicate IDs
    df = df.drop_duplicates(
        subset="product_id", keep="first"
    )

    # Remove invalid records
    df = df[
        (df["purchase_cost"] >= 0) &
        (df["selling_price"] >= 0) &
        (df["stock"] >= 0)
    ]

    df.to_csv("pawfect_cleaned_products.csv", index=False)

    print("\nCleaned data exported successfully!")


# ==========================================
# 11. BUSINESS ANALYTICS
# ==========================================

def business_analysis():

    products = pd.read_sql_query(
        "SELECT * FROM Products", conn
    )

    sales = pd.read_sql_query(
        "SELECT * FROM Sales", conn
    )

    if products.empty:
        print("No product data available.")
        return

    print("\n========== BUSINESS ANALYTICS ==========")

    # NumPy margin calculation
    products["gross_margin"] = np.where(
        products["selling_price"] > 0,
        ((products["selling_price"] -
          products["purchase_cost"]) /
         products["selling_price"]) * 100,
        0
    )

    print("\nProduct Gross Margins:")
    print(products[
        ["product_name", "brand", "gross_margin"]
    ].to_string(index=False))

    if sales.empty:
        print("\nNo sales recorded yet.")
    else:
        revenue = sales["revenue"].sum()

        sales = sales.merge(
            products[["product_id", "purchase_cost",
                      "pet_type", "category"]],
            on="product_id",
            how="left"
        )

        sales["gross_profit"] = (
            sales["quantity"] *
            (sales["sale_price"] - sales["purchase_cost"])
        )

        gross_profit = sales["gross_profit"].sum()

        print("\nTotal Revenue: Rs.", round(revenue, 2))
        print("Gross Profit: Rs.", round(gross_profit, 2))

        margin = (
            gross_profit / revenue * 100
            if revenue > 0 else 0
        )

        print("Overall Gross Margin:", round(margin, 2), "%")

        print("\nSales by Pet Type:")
        print(
            sales.groupby("pet_type")["quantity"]
            .sum().sort_values(ascending=False)
        )

        print("\nCategory-wise Demand:")
        print(
            sales.groupby("category")["quantity"]
            .sum().sort_values(ascending=False)
        )

        print("\nTop 5 Best-Selling Products:")
        print(
            sales.groupby("product_id")["quantity"]
            .sum().sort_values(ascending=False).head(5)
        )

        print("\nRepeat Customers:")
        repeat = sales.dropna(
            subset=["customer_id"]
        ).groupby("customer_id")["sale_id"].nunique()

        print(repeat[repeat > 1])

        print("\nNumber of Repeat Customers:",
              len(repeat[repeat > 1]))

    stock_value = (
        products["stock"] * products["purchase_cost"]
    ).sum()

    print("\nTotal Inventory Cost Value: Rs.",
          round(stock_value, 2))


# ==========================================
# 12. DATA VISUALIZATION
# ==========================================

def create_charts():

    products = pd.read_sql_query(
        "SELECT * FROM Products", conn
    )

    sales = pd.read_sql_query(
        "SELECT * FROM Sales", conn
    )

    if products.empty or sales.empty:
        print("Products and sales data are required for charts.")
        return

    data = sales.merge(
        products,
        on="product_id",
        suffixes=("_sale", "_product")
    )

    # Chart 1: Sales by Pet Type
    data.groupby("pet_type")["quantity"].sum().plot(
        kind="bar",
        title="Sales by Pet Type"
    )
    plt.ylabel("Quantity Sold")
    plt.tight_layout()
    plt.show()

    # Chart 2: Top Product Categories
    data.groupby("category")["quantity"].sum().plot(
        kind="bar",
        title="Top Product Categories"
    )
    plt.ylabel("Quantity Sold")
    plt.tight_layout()
    plt.show()

    # Chart 3: Gross Margin by Brand
    products["gross_margin"] = np.where(
        products["selling_price"] > 0,
        ((products["selling_price"] -
          products["purchase_cost"]) /
         products["selling_price"]) * 100,
        0
    )

    products.groupby("brand")["gross_margin"].mean().plot(
        kind="bar",
        title="Gross Margin by Brand"
    )
    plt.ylabel("Gross Margin (%)")
    plt.tight_layout()
    plt.show()

    # Chart 4: Stock versus Sales
    products.set_index("product_name")[
        ["stock", "quantity_sold"]
    ].plot(
        kind="bar",
        title="Stock versus Sales"
    )
    plt.ylabel("Quantity")
    plt.tight_layout()
    plt.show()


# ==========================================
# 13. SQL ANALYSIS
# ==========================================

def sql_analysis():

    print("\n--- CATEGORY-WISE REVENUE ---")

    cursor.execute("""
    SELECT p.category, SUM(s.revenue)
    FROM Products p
    JOIN Sales s
    ON p.product_id = s.product_id
    GROUP BY p.category
    ORDER BY SUM(s.revenue) DESC
    """)

    for row in cursor.fetchall():
        print(row)

    print("\n--- STOCK LEVELS ---")

    cursor.execute("""
    SELECT product_name, stock
    FROM Products
    ORDER BY stock ASC
    """)

    for row in cursor.fetchall():
        print(row)


# ==========================================
# 14. EXPORT DATA
# ==========================================

def export_data():

    products = pd.read_sql_query(
        "SELECT * FROM Products", conn
    )

    sales = pd.read_sql_query(
        "SELECT * FROM Sales", conn
    )

    products.to_csv("pawfect_products.csv", index=False)
    sales.to_csv("pawfect_sales.csv", index=False)

    # Export category stock summary
    stock_summary = products.groupby(
        "category"
    )["stock"].sum().reset_index()

    stock_summary.to_csv(
        "pawfect_stock_summary.csv", index=False
    )

    print("\nAll reports exported successfully!")
    print("1. pawfect_products.csv")
    print("2. pawfect_sales.csv")
    print("3. pawfect_stock_summary.csv")


# ==========================================
# 15. BUSINESS REPORT
# ==========================================

def business_report():

    products = pd.read_sql_query(
        "SELECT * FROM Products", conn
    )

    sales = pd.read_sql_query(
        "SELECT * FROM Sales", conn
    )

    if products.empty:
        print("Add products to generate a report.")
        return

    print("\n========== PAWFECT STORE BUSINESS REPORT ==========")

    if not sales.empty:

        top = sales.groupby(
            "product_id"
        )["quantity"].sum().sort_values(ascending=False)

        print("\nBEST-SELLING PRODUCTS:")

        best = products[
            products["product_id"].isin(top.head(5).index)
        ]

        print(best[
            ["product_id", "product_name", "stock"]
        ].to_string(index=False))

        data = sales.merge(
            products[["product_id", "category", "purchase_cost"]],
            on="product_id"
        )

        data["profit"] = (
            data["quantity"] *
            (data["sale_price"] - data["purchase_cost"])
        )

        print("\nPROFITABLE CATEGORIES:")
        print(
            data.groupby("category")["profit"]
            .sum().sort_values(ascending=False)
        )

        customer_orders = sales.dropna(
            subset=["customer_id"]
        ).groupby("customer_id")["sale_id"].nunique()

        print("\nREPEAT CUSTOMERS:",
              len(customer_orders[customer_orders > 1]))

    print("\nSTOCK RISKS:")

    low_stock = products[products["stock"] <= 10]

    if low_stock.empty:
        print("No immediate low-stock risks.")
    else:
        print(low_stock[
            ["product_name", "stock"]
        ].to_string(index=False))

    print("\nBUSINESS RECOMMENDATIONS:")

    if not sales.empty:

        demand = sales.groupby(
            "product_id"
        )["quantity"].sum()

        for product_id, quantity in demand.items():

            item = products[
                products["product_id"] == product_id
            ]

            if item.empty:
                continue

            item = item.iloc[0]

            if item["stock"] <= 10:
                print(
                    "Replenish", item["product_name"],
                    "- low stock and recorded demand."
                )

        category_demand = data.groupby(
            "category"
        )["quantity"].sum()

        if not category_demand.empty:
            print(
                "Promote product bundles in the",
                category_demand.idxmax(),
                "category."
            )

        if len(sales.dropna(subset=["customer_id"])) > 0:
            print(
                "Introduce loyalty points and repeat-purchase "
                "discounts for registered customers."
            )

    else:
        print("Record sales to identify demand and purchasing patterns.")

    print("===================================================")


# ==========================================
# 16. MAIN MENU
# ==========================================

def main_menu():

    while True:

        print("\n")
        print("==============================================")
        print("        PAWFECT STORE MANAGEMENT SYSTEM")
        print("        PET PRODUCTS BUSINESS ANALYTICS")
        print("==============================================")

        print("1. Add New Product")
        print("2. Search Inventory")
        print("3. View All Products")
        print("4. Record Pet Product Sale")
        print("5. Update Stock")
        print("6. View Low Stock Items")
        print("7. Calculate Product Margin")
        print("8. Business Analytics")
        print("9. Data Cleaning")
        print("10. Generate Charts")
        print("11. SQL Analysis")
        print("12. Generate Business Report")
        print("13. Export Data to CSV")
        print("14. Exit")

        choice = input("\nEnter Your Choice: ").strip()

        if choice == "1":
            add_product()

        elif choice == "2":
            search_inventory()

        elif choice == "3":
            view_products()

        elif choice == "4":
            record_pet_product_sale()

        elif choice == "5":
            update_stock()

        elif choice == "6":
            check_stock_level()

        elif choice == "7":

            try:
                cost = float(input("Enter Purchase Cost: "))
                price = float(input("Enter Selling Price: "))

                if cost < 0 or price < 0:
                    print("Prices cannot be negative.")
                else:
                    print(
                        "Gross Margin:",
                        calculate_margin(cost, price), "%"
                    )

            except ValueError:
                print("Enter valid prices.")

        elif choice == "8":
            business_analysis()

        elif choice == "9":
            clean_data()

        elif choice == "10":
            create_charts()

        elif choice == "11":
            sql_analysis()

        elif choice == "12":
            business_report()

        elif choice == "13":
            export_data()

        elif choice == "14":
            print("\nThank you for using Pawfect Store!")
            conn.close()
            break

        else:
            print("Invalid choice! Please select 1 to 14.")


# ==========================================
# 17. START APPLICATION
# ==========================================

if __name__ == "__main__":

    print("Welcome to PAWFECT STORE!")

    main_menu()
    
    
   
# ==========================================
# 12. DATA VISUALIZATION
# ==========================================

def create_charts():

    products = pd.read_sql_query(
        "SELECT * FROM Products", conn
    )

    sales = pd.read_sql_query(
        "SELECT * FROM Sales", conn
    )

    if products.empty:
        print("Please add products first!")
        return

    if sales.empty:
        print("Please record sales first!")
        return

    # Graph 1: Stock of Products
    plt.figure(figsize=(8, 5))
    plt.bar(products["product_name"], products["stock"],
            color="skyblue")
    plt.title("Product Stock Analysis")
    plt.xlabel("Product Name")
    plt.ylabel("Available Stock")
    plt.xticks(rotation=45)
    plt.tight_layout()
    plt.show()

    # Graph 2: Quantity Sold
    plt.figure(figsize=(8, 5))
    plt.bar(products["product_name"],
            products["quantity_sold"], color="orange")
    plt.title("Product Sales Analysis")
    plt.xlabel("Product Name")
    plt.ylabel("Quantity Sold")
    plt.xticks(rotation=45)
    plt.tight_layout()
    plt.show()

    # Graph 3: Revenue Analysis
    plt.figure(figsize=(8, 5))
    plt.bar(sales["product_id"], sales["revenue"],
            color="green")
    plt.title("Revenue Analysis")
    plt.xlabel("Product ID")
    plt.ylabel("Revenue (Rs.)")
    plt.tight_layout()
    plt.show()

    # Graph 4: Sales by Pet Type
    data = sales.merge(
        products[["product_id", "pet_type"]],
        on="product_id"
    )

    pet_sales = data.groupby("pet_type")["quantity"].sum()

    plt.figure(figsize=(7, 5))
    plt.pie(pet_sales, labels=pet_sales.index,
            autopct="%1.1f%%")
    plt.title("Sales by Pet Type")
    plt.show()

    print("All 4 graphs generated successfully!")
 



