import sqlite3
import pandas as pd
conn = sqlite3.connect('sql')
tables = pd.read_sql_query("""
    SELECT name
    FROM sqlite_master
    WHERE type='table';
""", conn)
print(tables)
print("members:")
members = pd.read_sql_query("SELECT * FROM members", conn)
print(members)

print("books:")
books = pd.read_sql_query("SELECT * FROM books", conn)
print(books)

print("checkouts:")
checkouts = pd.read_sql_query("SELECT * FROM checkouts", conn)
print(checkouts)
# Q1: How much is each member borrowing?
q1 = pd.read_sql_query("""
SELECT
    m.member_id,
    m.first_name,
    m.last_name,
    COUNT(c.checkout_id) AS checkout_count
FROM members m
LEFT JOIN checkouts c
ON m.member_id = c.member_id
GROUP BY m.member_id, m.first_name, m.last_name
""", conn)
print("Q1: Borrowing per member")
print(q1.head())

# Q2: Which books match author pattern A%
q2 = pd.read_sql_query("""
SELECT book_id, title, author
FROM books
WHERE author LIKE 'A%'
""", conn)
print("Q2: Books with author starting A")
print(q2.head())

#Q3: Most popular books
q3 = pd.read_sql_query("""
SELECT
    b.book_id,
    b.title,
    COUNT(c.checkout_id) AS checkout_count
FROM books b
LEFT JOIN checkouts c
ON b.book_id = c.book_id
GROUP BY b.book_id, b.title
ORDER BY checkout_count DESC
LIMIT 5
""", conn)
print("Q3: Top 5 popular books")
print(q3)

# Q4: Most active readers
q4 = pd.read_sql_query("""
SELECT
    m.member_id,
    m.first_name,
    m.last_name,
    COUNT(c.checkout_id) AS checkout_count
FROM members m
JOIN checkouts c
ON m.member_id = c.member_id
GROUP BY m.member_id, m.first_name, m.last_name
ORDER BY checkout_count DESC
LIMIT 10
""", conn)
print("Q4: Top 10 active readers")
print(q4)

# --- Q5: Neighborhood activity further back in time ---
q5 = pd.read_sql_query("""
SELECT
    c.checkout_id,
    c.member_id,
    m.first_name,
    m.last_name,
    m.neighborhood,
    c.book_id,
    c.checkout_date,
    c.return_date
FROM checkouts c
JOIN members m
ON c.member_id = m.member_id
WHERE m.neighborhood = 'Maadi'
ORDER BY c.checkout_date DESC
LIMIT 10 OFFSET 10
""", conn)
print("Q5: Maadi neighborhood activity (past recent)")
print(q5)
conn.close()
import pandas as pd
books_json = pd.read_json('json')
print("JSON Columns:")
print(books_json.columns.tolist())
print(books_json.head())
html_tables = pd.read_html('html')
print("Number of HTML tables:", len(html_tables))
reading_kickoff = html_tables[0]
print("HTML Columns:")
print(reading_kickoff.columns.tolist())
print(reading_kickoff.head())
conn = sqlite3.connect("sql")
members = pd.read_sql_query("SELECT * FROM members", conn)
checkouts = pd.read_sql_query("SELECT * FROM checkouts", conn)
conn.close()
checkouts_before = len(checkouts)
stage1 = checkouts.merge(members, on="member_id", how="left")
print(stage1)
pre_existing_dupes = checkouts["checkout_id"].duplicated().sum()
print(f"Note: {pre_existing_dupes} duplicate checkout_id(s) already existed "
      f"in the source data (left as-is for Task 2 to handle).")
totals = (
    checkouts.groupby("member_id")
    .size()
    .rename("total_checkouts")
    .reset_index()
)
stage1 = stage1.merge(totals, on="member_id", how="left")

print(f"Stage 1 -- Members + Checkouts (pandas only): "
      f"{len(stage1)} checkouts, all linked to a member. "
      f"{stage1['member_id'].isna().sum()} checkout(s) with no matching member "
      f"(kept, not dropped).")

print(stage1)

conn = sqlite3.connect("sql")
books_sql = pd.read_sql_query("SELECT * FROM books", conn)
conn.close()
books_full = books_sql.merge(books_json, on="book_id", how="left")

stage1_len = len(stage1)
stage2 = stage1.merge(books_full, on="book_id", how="left")
print(books_full)

print(f"Stage 2 -- Book details added: {len(stage2)} checkouts "
      f"(unchanged from Stage 1). "
      f"{stage2['title'].isna().sum()} checkout(s) with no matching book.")

kickoff_tables = pd.read_html("html")
kickoff_raw = kickoff_tables[0]
kickoff_before = len(kickoff_raw)

kickoff = kickoff_raw.rename(columns={
    "Member ID": "member_id",
    "Book ID": "book_id",
    "Checkout Date": "checkout_date",
})
kickoff["checkout_id"] = pd.NA   # not assigned on the Kickoff sheet
kickoff["return_date"] = pd.NA   # not due back until end of summer
kickoff["checkout_source"] = "Reading Kickoff"
stage2["checkout_source"] = "Database"

kickoff = kickoff.merge(members, on="member_id", how="left")
kickoff = kickoff.merge(totals, on="member_id", how="left")
kickoff = kickoff.merge(books_full, on="book_id", how="left")
column_order = [
    "checkout_id", "member_id", "first_name", "last_name", "grade",
    "neighborhood", "membership_status", "join_date",
    "book_id", "title", "author", "genre", "pages",
    "publication_year", "publisher",
    "checkout_date", "return_date", "checkout_source", "total_checkouts",
]
stage2 = stage2[column_order]
kickoff = kickoff[column_order]
final = pd.concat([stage2, kickoff], ignore_index=True)

print("\nFinal combined dataset")
print("Shape:", final.shape)
print(final["checkout_source"].value_counts())
final.to_csv("EYOUTH-31109291100287-Library-task1_combined_data.csv", index=False)
print(f"\nSaved EYOUTH-31109291100287-Library-task1_combined_data.csv with {len(final)} rows "
      f"and {len(final.columns)} columns.")

df = pd.read_csv("EYOUTH-31109291100287-Library-task1_combined_data.csv")
print("Original shape:", df.shape)

print("\nMissing values before cleaning:")
print(df.isna().sum())

text_columns = ["first_name","last_name","neighborhood","membership_status","title","author","genre","publisher"]
for column in text_columns:
    df[column] = df[column].fillna("Unknown")

df["grade"] = df["grade"].fillna(df["grade"].median())
df["publication_year"] = df["publication_year"].fillna(df["publication_year"].median())
df["join_date"] = df["join_date"].fillna(df["join_date"].mode()[0])
missing_checkout_ids = df["checkout_id"].isna()
next_id = int(df["checkout_id"].max()) + 1
df.loc[missing_checkout_ids, "checkout_id"] = range(next_id,next_id + missing_checkout_ids.sum())
df["checkout_id"] = df["checkout_id"].astype(int)
df["total_checkouts"] = df["total_checkouts"].fillna(0)
duplicates = df.duplicated().sum()
print("\nTrue duplicate rows:", duplicates)
df = df.drop_duplicates()
print("Shape after removing duplicates:", df.shape)
print("\nNeighborhood values before standardization:")
print(df["neighborhood"].value_counts(dropna=False))
print("\nMembership status before standardization:")
print(df["membership_status"].value_counts(dropna=False))
df["neighborhood"] = (df["neighborhood"].str.strip().str.title().fillna("Unknown"))
df["membership_status"] = (df["membership_status"].str.strip().str.title().fillna("Unknown"))
print(df["neighborhood"].unique())
print(df["membership_status"].unique())
member_mask = df["member_id"].isin(members["member_id"])
orphan_records = df[~member_mask]
print("Orphan member records:", len(orphan_records))
print("Orphan member IDs:")
print(orphan_records["member_id"].unique())
df = df[member_mask].copy()
print("\nMissing values after cleaning:")
print(df.isna().sum())
print("\nDuplicate rows after cleaning:")
print(df.duplicated().sum())
print("\nOrphan member records after cleaning:")
print((~df["member_id"].isin(members["member_id"])).sum())
print("\nFinal shape:", df.shape)
print("\nSample of cleaned data:")
print(df)
df.to_csv("EYOUTH-31109291100287-Library-task2_cleaned_data.csv",index=False)
print("\nTask 2 completed successfully!")
print("Cleaned data shape:", df.shape)

df = pd.read_csv("EYOUTH-31109291100287-Library-task2_cleaned_data.csv")
members_per_neighborhood = (df.groupby("neighborhood")["member_id"].nunique().rename("member_count"))
checkouts_per_neighborhood = (df.groupby("neighborhood").size().rename("checkout_count"))
neighborhood_comparison = pd.concat([members_per_neighborhood, checkouts_per_neighborhood],axis=1).reset_index()
print("Neighborhood Comparison:")
print(neighborhood_comparison)