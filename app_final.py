# app.py
import os
import time
import pandas as pd
import streamlit as st
from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from urllib.parse import quote_plus

# ---------- Config ----------
st.set_page_config(page_title="Local Food Wastage", layout="wide")
load_dotenv()

DB_HOST = os.getenv("DB_HOST", "127.0.0.1")
DB_PORT = int(os.getenv("DB_PORT", "3306"))
DB_USER = os.getenv("DB_USER")
DB_PASS = os.getenv("DB_PASS") or ""
DB_NAME = os.getenv("DB_NAME", "food_waste")

# URL-encode the password in case it has @:/# etc.
PW = quote_plus(DB_PASS)
# ---------- DB engine (mysql-connector) ----------
@st.cache_resource
def get_engine():
    uri = f"mysql+mysqlconnector://{DB_USER}:{PW}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
    return create_engine(uri, pool_pre_ping=True, pool_recycle=1800)

engine = get_engine()

@st.cache_data(ttl=60, show_spinner=False)
def sql_df(query: str, params: dict | None = None) -> pd.DataFrame:
    with engine.connect() as conn:
        return pd.read_sql_query(text(query), conn, params=params)

def exec_sql(query: str, params: dict | None = None):
    with engine.begin() as conn:
        conn.execute(text(query), params or {})

# ---------- Helpers ----------
def make_contact_link(x: str) -> str:
    if not isinstance(x, str) or not x.strip():
        return ""
    s = x.strip()
    if "@" in s and "." in s:
        return f"[Email](mailto:{s})"
    digits = "".join(ch for ch in s if ch.isdigit() or ch in "+")
    return f"[Call](tel:{digits})" if digits else s

st.title("🍲 Local Food Wastage Management")

# Health check
try:
    ok = sql_df("SELECT 1 AS ok;")
    if ok.empty:
        st.warning("DB responded but empty. Check credentials/schema.")
        st.stop()
    else:
        st.success("DB connection OK ✅")
except Exception as e:
    st.error(f"DB error: {e}")
    st.stop()

# ---------- Tabs ----------
tab_dash, tab_list, tab_prov, tab_recv, tab_claims, tab_insights = st.tabs(
    ["📊 Dashboard", "📦 Listings", "👥 Providers", "🧑‍🤝‍🧑 Receivers", "📑 Claims", "🔎 Insights / 15 Queries"]
)

# ========== 1) Dashboard ==========
with tab_dash:
    kpi = sql_df("""
        SELECT 'providers' t, COUNT(*) c FROM providers
        UNION ALL SELECT 'receivers', COUNT(*) FROM receivers
        UNION ALL SELECT 'food_listings', COUNT(*) FROM food_listings
        UNION ALL SELECT 'claims', COUNT(*) FROM claims;
    """)
    def k(name): return int(kpi.loc[kpi.t==name, 'c'].iloc[0])
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Providers", k("providers"))
    c2.metric("Receivers", k("receivers"))
    c3.metric("Food Listings", k("food_listings"))
    c4.metric("Claims", k("claims"))

# ========== 2) Listings (filters) ==========
with tab_list:
    st.subheader("Available Food Listings")
    # Filter options
    cities = sql_df("SELECT DISTINCT Location AS City FROM food_listings WHERE Location IS NOT NULL ORDER BY City;")
    providers_opt = sql_df("SELECT Provider_ID, Name FROM providers ORDER BY Name;")
    food_types = sql_df("SELECT DISTINCT Food_Type FROM food_listings WHERE Food_Type IS NOT NULL ORDER BY Food_Type;")
    meal_types = sql_df("SELECT DISTINCT Meal_Type FROM food_listings WHERE Meal_Type IS NOT NULL ORDER BY Meal_Type;")

    c1, c2, c3, c4 = st.columns(4)
    city_f   = c1.selectbox("City", ["All"] + cities["City"].dropna().tolist())
    prov_f   = c2.selectbox("Provider", ["All"] + [f"{r.Name} (#{r.Provider_ID})" for _, r in providers_opt.iterrows()])
    ftype_f  = c3.selectbox("Food Type", ["All"] + food_types["Food_Type"].dropna().tolist())
    mtype_f  = c4.selectbox("Meal Type", ["All"] + meal_types["Meal_Type"].dropna().tolist())

    where, params = [], {}
    if city_f != "All":
        where.append("f.Location = :city"); params["city"] = city_f
    if prov_f != "All":
        pid = int(prov_f.split("#")[-1].strip(")"))
        where.append("f.Provider_ID = :pid"); params["pid"] = pid
    if ftype_f != "All":
        where.append("f.Food_Type = :ft"); params["ft"] = ftype_f
    if mtype_f != "All":
        where.append("f.Meal_Type = :mt"); params["mt"] = mtype_f
    where_sql = ("WHERE " + " AND ".join(where)) if where else ""

    q_list = f"""
        SELECT f.Food_ID, f.Food_Name, f.Quantity, f.Expiry_Date, f.Location,
               f.Food_Type, f.Meal_Type,
               p.Name AS Provider_Name, p.Type AS Provider_Type, p.Contact
        FROM food_listings f
        JOIN providers p ON p.Provider_ID = f.Provider_ID
        {where_sql}
        ORDER BY f.Expiry_Date ASC, f.Food_ID DESC;
    """
    df_list = sql_df(q_list, params)
    if "Contact" in df_list.columns:
        df_list["Contact"] = df_list["Contact"].apply(make_contact_link)
    st.dataframe(df_list, use_container_width=True, hide_index=True)

# ========== 3) Providers (by city) ==========
with tab_prov:
    st.subheader("Providers by City")
    prov_cities = sql_df("SELECT DISTINCT City FROM providers WHERE City IS NOT NULL ORDER BY City;")
    city_pick = st.selectbox("City", ["All"] + prov_cities["City"].dropna().tolist(), key="prov_city")
    if city_pick == "All":
        df_prov = sql_df("SELECT Provider_ID, Name, Type, Address, City, Contact FROM providers ORDER BY City, Name;")
    else:
        df_prov = sql_df("""
            SELECT Provider_ID, Name, Type, Address, City, Contact
            FROM providers WHERE City = :c ORDER BY Name;
        """, {"c": city_pick})
    if "Contact" in df_prov.columns:
        df_prov["Contact"] = df_prov["Contact"].apply(make_contact_link)
    st.dataframe(df_prov, use_container_width=True, hide_index=True)

# ========== 4) Receivers (by city) ==========
with tab_recv:
    st.subheader("Receivers by City")
    recv_cities = sql_df("SELECT DISTINCT City FROM receivers WHERE City IS NOT NULL ORDER BY City;")
    rcity = st.selectbox("City", ["All"] + recv_cities["City"].dropna().tolist(), key="recv_city")
    if rcity == "All":
        df_recv = sql_df("SELECT Receiver_ID, Name, Type, City, Contact FROM receivers ORDER BY City, Name;")
    else:
        df_recv = sql_df("""
            SELECT Receiver_ID, Name, Type, City, Contact
            FROM receivers WHERE City = :c ORDER BY Name;
        """, {"c": rcity})
    if "Contact" in df_recv.columns:
        df_recv["Contact"] = df_recv["Contact"].apply(make_contact_link)
    st.dataframe(df_recv, use_container_width=True, hide_index=True)

# ========== 5) Claims (status + filters + update) ==========
with tab_claims:
    st.subheader("Claims Summary")
    df_status = sql_df("SELECT Status, COUNT(*) AS cnt FROM claims GROUP BY Status ORDER BY cnt DESC;")
    st.dataframe(df_status, use_container_width=True, hide_index=True)

    st.markdown("### Filter Claims")
    foods = sql_df("SELECT Food_ID, Food_Name FROM food_listings ORDER BY Food_ID DESC LIMIT 1000;")
    recvs = sql_df("SELECT Receiver_ID, Name FROM receivers ORDER BY Name;")

    colA, colB = st.columns(2)
    fopt = colA.selectbox("Filter by Food (optional)", ["All"] + [f"{r.Food_Name} (#{r.Food_ID})" for _, r in foods.iterrows()])
    ropt = colB.selectbox("Filter by Receiver (optional)", ["All"] + [f"{r.Name} (#{r.Receiver_ID})" for _, r in recvs.iterrows()])

    cwhere, cparams = [], {}
    if fopt != "All":
        cwhere.append("c.Food_ID = :fid"); cparams["fid"] = int(fopt.split("#")[-1].strip(")"))
    if ropt != "All":
        cwhere.append("c.Receiver_ID = :rid"); cparams["rid"] = int(ropt.split("#")[-1].strip(")"))
    cwhere_sql = ("WHERE " + " AND ".join(cwhere)) if cwhere else ""

    # Q11: claims by receiver (filtered)
    st.markdown("#### Claims by Receiver")
    q_claims_by_recv = f"""
        SELECT r.Receiver_ID, r.Name, COUNT(*) AS claims_count
        FROM claims c
        JOIN receivers r ON r.Receiver_ID = c.Receiver_ID
        {cwhere_sql if ropt!='All' else ""}
        GROUP BY r.Receiver_ID, r.Name
        ORDER BY claims_count DESC;
    """
    st.dataframe(sql_df(q_claims_by_recv, cparams if ropt!='All' else {}), use_container_width=True, hide_index=True)

    # Q12: claims by food (filtered)
    st.markdown("#### Claims by Food")
    q_claims_by_food = f"""
        SELECT f.Food_ID, f.Food_Name, COUNT(c.Claim_ID) AS claims_count
        FROM food_listings f
        LEFT JOIN claims c ON c.Food_ID = f.Food_ID
        {cwhere_sql if fopt!='All' else ""}
        GROUP BY f.Food_ID, f.Food_Name
        ORDER BY claims_count DESC, f.Food_ID;
    """
    st.dataframe(sql_df(q_claims_by_food, cparams if fopt!='All' else {}), use_container_width=True, hide_index=True)

    st.markdown("### Update Claim Status")
    claim_id = st.text_input("Claim_ID")
    cc1, cc2 = st.columns(2)
    if cc1.button("Mark Completed"):
        exec_sql("UPDATE claims SET Status='Completed' WHERE Claim_ID = :cid", {"cid": claim_id})
        st.success("Marked Completed ✅"); st.cache_data.clear()
    if cc2.button("Cancel Claim"):
        exec_sql("UPDATE claims SET Status='Cancelled' WHERE Claim_ID = :cid", {"cid": claim_id})
        st.success("Marked Cancelled ✅"); st.cache_data.clear()

# ========== 6) Insights / 15 Queries ==========
with tab_insights:
    st.subheader("All 15 Queries & Outputs")

    queries = [
        ("Q1: Count of providers", "SELECT COUNT(*) AS providers FROM providers;"),
        ("Q2: Count of receivers", "SELECT COUNT(*) AS receivers FROM receivers;"),
        ("Q3: Count of food listings", "SELECT COUNT(*) AS food_listings FROM food_listings;"),
        ("Q4: Count of claims", "SELECT COUNT(*) AS claims FROM claims;"),

        ("Q5: Providers in a city (example: New Jessica)", """
         SELECT Name, Type, Address, City, Contact
         FROM providers WHERE City = 'New Jessica' ORDER BY Name;
        """),
        ("Q6: Receivers in a city (example: East Sheena)", """
         SELECT Name, Type, City, Contact
         FROM receivers WHERE City = 'East Sheena' ORDER BY Name;
        """),

        ("Q7: Food available by location", """
         SELECT Location AS City, COUNT(*) AS listings
         FROM food_listings GROUP BY Location ORDER BY listings DESC;
        """),
        ("Q8: Food available by provider", """
         SELECT p.Name, COUNT(*) AS listings
         FROM food_listings f JOIN providers p ON p.Provider_ID = f.Provider_ID
         GROUP BY p.Name ORDER BY listings DESC;
        """),
        ("Q9: Food available by type", """
         SELECT Food_Type, COUNT(*) AS cnt
         FROM food_listings GROUP BY Food_Type ORDER BY cnt DESC;
        """),
        ("Q10: Food available by meal type", """
         SELECT Meal_Type, COUNT(*) AS cnt
         FROM food_listings GROUP BY Meal_Type ORDER BY cnt DESC;
        """),

        ("Q11: Claims by receiver", """
         SELECT r.Receiver_ID, r.Name, COUNT(*) AS claims_count
         FROM claims c JOIN receivers r ON r.Receiver_ID = c.Receiver_ID
         GROUP BY r.Receiver_ID, r.Name ORDER BY claims_count DESC;
        """),
        ("Q12: Claims by food", """
         SELECT f.Food_ID, f.Food_Name, COUNT(c.Claim_ID) AS claims_count
         FROM food_listings f LEFT JOIN claims c ON c.Food_ID = f.Food_ID
         GROUP BY f.Food_ID, f.Food_Name ORDER BY claims_count DESC, f.Food_ID;
        """),
        ("Q13: Provider with most Completed claims", """
         SELECT p.Provider_ID, p.Name, COUNT(*) AS completed_claims
         FROM claims c JOIN food_listings f ON f.Food_ID = c.Food_ID
         JOIN providers p ON p.Provider_ID = f.Provider_ID
         WHERE c.Status='Completed'
         GROUP BY p.Provider_ID, p.Name
         ORDER BY completed_claims DESC;
        """),
        ("Q14: Expired vs non-expired (today)", """
         SELECT
           SUM(CASE WHEN Expiry_Date IS NOT NULL AND Expiry_Date < CURDATE() THEN 1 ELSE 0 END) AS expired_rows,
           SUM(CASE WHEN Expiry_Date IS NULL OR Expiry_Date >= CURDATE() THEN 1 ELSE 0 END) AS non_expired_rows
         FROM food_listings;
        """),
        ("Q15: Claims by month", """
         SELECT DATE_FORMAT(Timestamp, '%Y-%m') AS ym, COUNT(*) AS claims_count
         FROM claims GROUP BY ym ORDER BY ym;
        """),
    ]

    for title, q in queries:
        st.markdown(f"**{title}**")
        st.dataframe(sql_df(q), use_container_width=True, hide_index=True)