from flask import Flask, render_template, request, redirect
import pandas as pd
import numpy as np
from pymongo import MongoClient
from sklearn.linear_model import LinearRegression

app = Flask(__name__)

# -------------------------------
# MongoDB Connection
# -------------------------------


# Create a new client and connect to the server
client = MongoClient("mongodb+srv://sales_data_023_027_028_046:CloudAkulAmeenaAmithAnushree123@cluster0.o3wtn.mongodb.net/?appName=Cluster0")
db = client["sales_analytics"]
collection = db["sales_data"]

# uploaded dataset path
dataset_path = "uploaded_dataset.csv"


# -------------------------------
# Home Page
# -------------------------------

@app.route("/")
def home():
    return render_template("index.html")


# -------------------------------
# Upload Page
# -------------------------------

@app.route("/upload")
def upload_page():
    return render_template("upload.html")


# -------------------------------
# Upload Dataset
# -------------------------------

@app.route("/upload", methods=["POST"])
def upload_dataset():

    file = request.files["dataset"]

    if file.filename == "":
        return redirect("/upload")

    df = pd.read_csv(file)

    # Save locally
    df.to_csv(dataset_path, index=False)

    # Store in MongoDB
    data = df.to_dict("records")

    collection.delete_many({})
    collection.insert_many(data)

    return redirect("/dashboard")


# -------------------------------
# Dashboard Analytics
# -------------------------------

@app.route("/dashboard")
def dashboard():

    try:
        df = pd.read_csv(dataset_path)
    except:
        return render_template("dashboard.html", has_data=False)
    
    df["Order_Date"] = pd.to_datetime(df["Order_Date"])

    start_date = df["Order_Date"].min()
    end_date = df["Order_Date"].max()

    total_records = len(df)

    duration_days = (end_date - start_date).days
    duration_years = round(duration_days / 365,2)
    duration_months = round(duration_days / 30,1)

    df["Order_Date"] = pd.to_datetime(df["Order_Date"])
    df["Month"] = df["Order_Date"].dt.to_period("M")

    # Regional sales
    region_sales = df.groupby("Region")["Sales"].sum()

    # Regional profit
    region_profit = df.groupby("Region")["Profit"].sum()

    # Category sales
    category_sales = df.groupby("Category")["Sales"].sum()

    # Category profit
    category_profit = df.groupby("Category")["Profit"].sum()

    # Monthly trend
    monthly_sales = df.groupby("Month")["Sales"].sum()

    # Top products
    top_products = df.groupby("Product")["Sales"].sum().nlargest(10)

    return render_template(
    "dashboard.html",
    has_data=True,

    start_date=start_date.strftime("%Y-%m-%d"),
    end_date=end_date.strftime("%Y-%m-%d"),

    duration_years=duration_years,
    duration_months=duration_months,

    total_records=total_records,

    region_labels=list(region_sales.index),
    region_sales=list(region_sales.values),
    region_profit=list(region_profit.values),

    category_labels=list(category_sales.index),
    category_sales=list(category_sales.values),
    category_profit=list(category_profit.values),

    months=list(monthly_sales.index.astype(str)),
    monthly_sales=list(monthly_sales.values),

    product_labels=list(top_products.index),
    product_sales=list(top_products.values)
)

# -------------------------------
# Prediction Page
# -------------------------------

@app.route("/prediction")
def prediction():

    try:
        df = pd.read_csv(dataset_path)
    except:
        return render_template("prediction.html", has_prediction=False)

    df["Order_Date"] = pd.to_datetime(df["Order_Date"])
    df["Month"] = df["Order_Date"].dt.to_period("M")

    # Monthly trend
    monthly = df.groupby("Month")[["Sales","Profit"]].sum().reset_index()

    months = monthly["Month"].astype(str).tolist()
    sales = monthly["Sales"].tolist()
    profits = monthly["Profit"].tolist()

    # Category
    category = df.groupby("Category")[["Sales","Profit"]].sum()

    category_labels = category.index.tolist()
    category_sales = category["Sales"].tolist()
    category_profit = category["Profit"].tolist()

    # Region
    region = df.groupby("Region")[["Sales","Profit"]].sum()

    region_labels = region.index.tolist()
    region_sales = region["Sales"].tolist()
    region_profit = region["Profit"].tolist()

    # Discount insight
    discount = df.groupby("Discount")["Sales"].sum()

    discount_labels = discount.index.astype(str).tolist()
    discount_sales = discount.tolist()

    # Predictions (simple trend)
    sales_prediction = round(np.mean(sales[-3:]) * 1.05,2)
    profit_prediction = round(np.mean(profits[-3:]) * 1.05,2)

    insights = [
        f"Total Revenue: {round(df['Sales'].sum(),2)}",
        f"Total Profit: {round(df['Profit'].sum(),2)}",
        f"Top Category: {category['Sales'].idxmax()}",
        f"Top Region: {region['Sales'].idxmax()}",
        f"Best Discount: {discount.idxmax()}"
    ]

    return render_template(
        "prediction.html",
        has_prediction=True,

        months=months,
        sales=sales,
        profits=profits,

        category_labels=category_labels,
        category_sales=category_sales,
        category_profit=category_profit,

        region_labels=region_labels,
        region_sales=region_sales,
        region_profit=region_profit,

        discount_labels=discount_labels,
        discount_sales=discount_sales,

        sales_prediction=sales_prediction,
        profit_prediction=profit_prediction,

        insights=insights
    )
# -------------------------------
# Run Server
# -------------------------------

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)