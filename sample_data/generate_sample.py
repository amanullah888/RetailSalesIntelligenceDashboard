"""Generate a realistic 2000-row retail sales dataset for demo use."""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import random

PRODUCTS = {
    "Technology": {
        "Phones":     ["iPhone 14 Pro", "Samsung Galaxy S23", "Google Pixel 7", "OnePlus 11"],
        "Computers":  ["MacBook Pro 14\"", "Dell XPS 15", "Lenovo ThinkPad X1", "HP Spectre 360"],
        "Accessories":["AirPods Pro", "USB-C Hub 7-in-1", "Mechanical Keyboard", "27\" 4K Monitor"],
    },
    "Furniture": {
        "Chairs": ["ErgoFlex Pro Chair", "Gaming Chair X", "Executive Leather Chair", "Mesh Back Chair"],
        "Tables": ["Height-Adj Standing Desk", "Solid Oak Coffee Table", "Glass Dining Table", "Bedside Table"],
        "Storage":["5-Shelf Bookcase", "4-Drawer Filing Cabinet", "Storage Ottoman", "Modular Wardrobe"],
    },
    "Office Supplies": {
        "Paper":   ["A4 Copy Paper 500s", "Premium Notebook A5", "Sticky Note Cube", "Graph Paper Pad"],
        "Binders": ["3-Ring Binder 2\"", "Presentation Folder", "Expanding File Organizer"],
        "Labels":  ["Return Address Labels", "Color-Coded Filing Labels", "Dot Sticker Assortment"],
    },
}

REGIONS = {
    "East":    ["New York", "Boston", "Philadelphia", "Washington DC", "Baltimore"],
    "West":    ["Los Angeles", "San Francisco", "Seattle", "Denver", "Phoenix"],
    "Central": ["Chicago", "Dallas", "Houston", "Minneapolis", "Kansas City"],
    "South":   ["Atlanta", "Nashville", "Charlotte", "New Orleans", "Tampa"],
}

SEGMENTS   = ["Consumer", "Corporate", "Home Office"]
SHIP_MODES = ["Standard Class", "Second Class", "First Class", "Same Day"]
FIRST_NAMES = ["James","Mary","Robert","Patricia","John","Jennifer","Michael","Linda",
               "David","Barbara","William","Susan","Richard","Jessica","Joseph","Sarah",
               "Thomas","Karen","Charles","Nancy","Mark","Lisa","Paul","Betty"]
LAST_NAMES  = ["Smith","Johnson","Williams","Brown","Jones","Garcia","Miller","Davis",
               "Wilson","Martinez","Anderson","Taylor","Thomas","Hernandez","Moore","Jackson",
               "Lee","White","Harris","Clark","Lewis","Robinson","Walker","Young"]


def generate_sample_data(n: int = 2000) -> pd.DataFrame:
    """Return a DataFrame with n rows of synthetic retail sales data."""
    random.seed(42)
    np.random.seed(42)

    start_date = datetime(2021, 1, 1)
    end_date   = datetime(2024, 12, 31)
    total_days = (end_date - start_date).days

    # Pre-generate customer pool so same IDs recur (realistic repeat-purchase pattern)
    num_customers = 400
    customer_pool = [
        (f"CUST-{1000+i}", f"{random.choice(FIRST_NAMES)} {random.choice(LAST_NAMES)}",
         random.choice(SEGMENTS))
        for i in range(num_customers)
    ]

    rows = []
    for i in range(n):
        category  = random.choice(list(PRODUCTS))
        sub_cat   = random.choice(list(PRODUCTS[category]))
        product   = random.choice(PRODUCTS[category][sub_cat])
        region    = random.choice(list(REGIONS))
        city      = random.choice(REGIONS[region])
        cust_id, cust_name, segment = random.choice(customer_pool)
        ship_mode = random.choice(SHIP_MODES)

        order_date = start_date + timedelta(days=random.randint(0, total_days))
        ship_date  = order_date + timedelta(days=random.randint(1, 7))

        base_price = {"Technology": 300, "Furniture": 180, "Office Supplies": 20}[category]
        qty        = random.randint(1, 8)
        price      = round(base_price * np.random.lognormal(0, 0.45), 2)
        discount   = round(random.choice([0, 0, 0, 0, 0.1, 0.2, 0.3, 0.4, 0.5]), 2)
        sales      = round(price * qty * (1 - discount), 2)
        # Simulate category-level cost structure
        margin_base = {"Technology": 0.22, "Furniture": 0.35, "Office Supplies": 0.45}[category]
        margin      = np.random.normal(margin_base, 0.08)
        profit      = round(sales * margin, 2)

        rows.append({
            "Order ID":     f"ORD-{10000 + i}",
            "Order Date":   order_date.strftime("%Y-%m-%d"),
            "Ship Date":    ship_date.strftime("%Y-%m-%d"),
            "Ship Mode":    ship_mode,
            "Customer ID":  cust_id,
            "Customer Name":cust_name,
            "Segment":      segment,
            "City":         city,
            "Region":       region,
            "Category":     category,
            "Sub-Category": sub_cat,
            "Product Name": product,
            "Sales":        sales,
            "Quantity":     qty,
            "Discount":     discount,
            "Profit":       profit,
        })

    return pd.DataFrame(rows)


if __name__ == "__main__":
    df = generate_sample_data()
    df.to_csv("sample_sales.csv", index=False)
    print(f"Saved {len(df):,} rows → sample_sales.csv")
    print(df.head())
