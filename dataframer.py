import pandas as pd

# Explicitly load only the useful columns
usecols = [0, 3, 4, 5, 8]

df = pd.read_csv("Account.csv",
                 usecols=usecols,
                 decimal=",")
df = df.iloc[::-1]  # Reverse the df

# Rename columns
df.columns = ["Date", "Product", "Description","Mutation", "Amount"]

# Fill missing text
df["Description"] = df["Description"].fillna("")
df["Product"] = df["Product"].fillna("")

# Convert dtypes
df["Date"] = pd.to_datetime(df["Date"], format="%d-%m-%Y")
df["Description"] = df["Description"].astype("string")
df["Product"] = df["Product"].astype("category")
df["Amount"] = df["Amount"].astype("float64")

df.to_csv("Account_clean.csv", index=False, encoding="utf-8")
print(df.head())

# Create a mask to identify rows where "Description" contains the specified strings
mask = df["Mutation"].str.contains("iDEAL Deposit|iDEAL starting", na = False)

# Calculate the cumulative sum for the "Amount" column where the mask is True
# Use this to create a new "Deposits" column, filling NaN for non-matching rows
df["Deposits"] = df["Amount"].where(mask).cumsum().ffill().fillna(0).astype(int)
print(df[df["Date"].isna()])

df = df.iloc[:, [0, 5]]  # Date, Deposits
