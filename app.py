import os
import pandas as pd
import numpy as np
import seaborn as sns
import streamlit as st
import plotly.express as px
import matplotlib.pyplot as plt
from sqlalchemy import create_engine,text 
from dotenv import load_dotenv
from urllib.parse import quote_plus

load_dotenv()
db_user = os.getenv("DB_USER")
db_password = os.getenv("DB_PASSWORD")
db_host = os.getenv("DB_HOST")
db_name = os.getenv("DB_NAME")
db_port = os.getenv("DB_PORT")

safe_password = quote_plus(db_password)
db_url = f"mysql+pymysql://{db_user}:{safe_password}@{db_host}:{db_port}/{db_name}"
engine = create_engine(db_url)


def run_query(query):
    df = pd.read_sql(query,engine)
    return df

st.set_page_config(page_title="Cart2Insights",layout="wide")
st.title("cart2Insight: E-commerce Dashboard")

section = st.sidebar.radio(
    "Selection Section",
    [
         "Business Overview",
         "Sales Analysis",
         "Customer Analysis",
         "Seller & Product Analysis",
         "Delivery Analysis",
         "Customer Experience",
    ],
)

if section == "Business Overview":
    st.header("Business Overview")
    
    total_revenue = run_query("SELECT SUM(payment_value) AS value FROM order_payments")
    total_orders = run_query("SELECT COUNT(DISTINCT order_id) AS value FROM orders")
    total_customers = run_query("SELECT COUNT(DISTINCT customer_unique_id) AS value FROM customers")
    total_sellers = run_query("SELECT COUNT(DISTINCT seller_id) AS value FROM sellers")
    avg_order_value = run_query(
        "SELECT SUM(payment_value) / COUNT(DISTINCT order_id) AS value FROM order_payments"
    )
    avg_review = run_query("SELECT AVG(review_score) AS value FROM order_reviews")

    col1, col2, col3 = st.columns(3)
    col4, col5, col6 = st.columns(3)

    col1.metric("Total Revenue", round(total_revenue["value"][0], 2))
    col2.metric("Total Orders", int(total_orders["value"][0]))
    col3.metric("Total Customers", int(total_customers["value"][0]))
    col4.metric("Total Sellers", int(total_sellers["value"][0]))
    col5.metric("Average Order Value", round(avg_order_value["value"][0], 2))
    col6.metric("Average Review Score", round(avg_review["value"][0], 2))

elif section == "Sales Analysis":
    st.subheader("Sales Analysis")

    month_query = """
        SELECT DATE_FORMAT(o.order_purchase_timestamp, '%%Y-%%m') AS month,
               SUM(p.payment_value) AS revenue
        FROM orders o
        JOIN order_payments p ON o.order_id = p.order_id
        GROUP BY month
        ORDER BY month
    """
    month = run_query(month_query)
    fig1 = px.line(month, x="month", y="revenue", markers=True)
    st.plotly_chart(fig1, use_container_width=True)

    st.subheader("Revenue by Category (Top 10)")
    revenue_cat = """
    SELECT pr.product_category_name AS category,
           SUM(oi.price) AS revenue
    FROM order_items oi
    JOIN products pr ON oi.product_id = pr.product_id
    WHERE pr.product_category_name IS NOT NULL
    GROUP BY category
    ORDER BY revenue DESC
    LIMIT 10
"""
    category = run_query(revenue_cat)
    fig2 = px.bar(category, x="revenue", y="category", orientation="h")
    fig2.update_layout(yaxis={"categoryorder": "total ascending"})
    st.plotly_chart(fig2, use_container_width=True)

    st.subheader("Top Selling Products")
    selling = """
        SELECT product_id,
               COUNT(*) AS unit_sold,
               SUM(price) AS revenue
        FROM order_items
        GROUP BY product_id
        ORDER BY unit_sold DESC
        LIMIT 10
    """
    top = run_query(selling)
    st.dataframe(top, use_container_width=True)

elif section  == "Customer Analysis":
    st.header("Customer Analysis")
    st.subheader("Customers by State")

    state = """SELECT customer_state AS state,
               COUNT(DISTINCT customer_unique_id) AS customers
        FROM customers
        GROUP BY state
        HAVING customers > 100
        ORDER BY customers DESC"""
    customer_state = run_query(state)
    fig3 = px.bar(customer_state, x="state", y="customers")
    st.plotly_chart(fig3,use_container_width=True)

    st.subheader("Customer Spending")
    spending = """WITH customer_spend AS (
            SELECT c.customer_unique_id,
                   SUM(p.payment_value) AS total_spent
            FROM orders o
            JOIN customers c ON o.customer_id = c.customer_id
            JOIN order_payments p ON o.order_id = p.order_id
            GROUP BY c.customer_unique_id
        )
        SELECT total_spent
        FROM customer_spend
        WHERE total_spent <= 1000"""
    customer_spend = run_query(spending)
    fig2 = px.histogram(customer_spend, x="total_spent", nbins=50)
    st.plotly_chart(fig2, use_container_width=True)

    st.subheader("Top 10 Customers by Spending")
    top_customer = """ WITH customer_spend AS (
            SELECT c.customer_unique_id,
                   COUNT(DISTINCT o.order_id) AS orders,
                   SUM(p.payment_value) AS total_spent
            FROM orders o
            JOIN customers c ON o.customer_id = c.customer_id
            JOIN order_payments p ON o.order_id = p.order_id
            GROUP BY c.customer_unique_id
        )
        SELECT customer_unique_id, orders, total_spent
        FROM customer_spend
        ORDER BY total_spent DESC
        LIMIT 10"""
    top_customers = run_query(top_customer)
    st.dataframe(top_customers,use_container_width=True)

elif section == "Seller & Product Analysis":
    st.header("Seller & Product Analysis")
    st.subheader("Top seller by Revenue")

    seller_query=""" WITH seller_stats AS (
            SELECT seller_id,
                   COUNT(DISTINCT order_id) AS orders,
                   SUM(price) AS revenue
            FROM order_items
            GROUP BY seller_id
        )
        SELECT RANK() OVER (ORDER BY revenue DESC) AS seller_rank,
               seller_id,
               orders,
               revenue
        FROM seller_stats
        ORDER BY seller_rank"""
    top_seller = run_query(seller_query)
    st.dataframe(top_seller, use_container_width=True)

    st.subheader("Seller Revenue Chart")
    fig4 = px.bar(top_seller,x="seller_id",y="revenue")
    st.plotly_chart(fig4, use_container_width=True)

    st.subheader("seller Rating")
    rating = """ SELECT oi.seller_id,
               COUNT(DISTINCT oi.order_id) AS orders,
               ROUND(AVG(r.review_score), 2) AS avg_rating
        FROM order_items oi
        JOIN order_reviews r ON oi.order_id = r.order_id
        GROUP BY oi.seller_id
        HAVING orders >= 30
        ORDER BY avg_rating DESC
        LIMIT 20"""
    seller_rating = run_query(rating)
    fig5 = px.bar(seller_rating, x="seller_id", y="avg_rating")
    st.plotly_chart(fig5,use_container_width=True)

elif section == "Delivery Analysis":
    st.header("Delivery Analysis")
    st.subheader("Average Delivery Analysis")
    average_delivery = """SELECT AVG(DATEDIFF(order_delivered_customer_date, order_purchase_timestamp)) AS avg_days FROM orders
        WHERE order_delivered_customer_date IS NOT NULL"""
    avg_delivery = run_query(average_delivery)
    st.metric("Average Delivery Time", round(avg_delivery["avg_days"][0], 1))

    st.subheader("On time vs Delayed Orders")
    time = """  SELECT CASE
                   WHEN order_delivered_customer_date <= order_estimated_delivery_date THEN 'On time'
                   ELSE 'Delayed'
               END AS status,
               COUNT(*) AS orders
        FROM orders
        WHERE order_delivered_customer_date IS NOT NULL
        GROUP BY status"""
    on_time = run_query(time)
    fig6 = px.pie(on_time,names="status",values="orders")
    st.plotly_chart(fig6,use_container_width=True)

    st.subheader("Average Review Score: On time vs Delayed")
    delay_review_sql = """
        SELECT CASE
                   WHEN o.order_delivered_customer_date <= o.order_estimated_delivery_date THEN 'On time'
                   ELSE 'Delayed'
               END AS status,
               AVG(r.review_score) AS avg_review
        FROM orders o
        JOIN order_reviews r ON o.order_id = r.order_id
        WHERE o.order_delivered_customer_date IS NOT NULL
        GROUP BY status
    """
    delay_review = run_query(delay_review_sql)
    fig7 = px.bar(delay_review, x="status", y="avg_review")
    st.plotly_chart(fig7, use_container_width=True)

elif section == "Customer Experience":
    st.header("Customer Experience")
    st.subheader("Review Score Distribution")
    score = """
        SELECT review_score,
               COUNT(*) AS reviews
        FROM order_reviews
        GROUP BY review_score
        ORDER BY review_score
    """
    score_df = run_query(score)
    fig7 = px.bar(score_df, x="review_score", y="reviews")
    st.plotly_chart(fig7, use_container_width=True)

    st.subheader("Average Review Score by Category (Top 10)")
    categories = """
        SELECT pr.product_category_name AS category,
               AVG(r.review_score) AS avg_review
        FROM order_reviews r
        JOIN order_items oi ON r.order_id = oi.order_id
        JOIN products pr ON oi.product_id = pr.product_id
        GROUP BY category
        ORDER BY avg_review DESC
        LIMIT 10
    """
    category = run_query(categories)
    fig8 = px.bar(category, x="category", y="avg_review")
    st.plotly_chart(fig8, use_container_width=True)

