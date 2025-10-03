import pandas as pd
import re
import yfinance as yf

def clean_account_df(filepath):
    df = pd.read_csv(filepath, usecols=[0, 3, 4, 5, 8])
    df.columns = ["Date", "Product", "Description", "Mutation", "Amount"]
    df["Description"] = df["Description"].fillna("")
    df["Product"] = df["Product"].fillna("")
    df = df.dropna(subset=[df.columns[0]])
    df["Date"] = pd.to_datetime(df["Date"], format="%d-%m-%Y")
    df["Description"] = df["Description"].astype("string")
    df["Product"] = df["Product"].astype("category")
    df["Amount"] = df["Amount"].str.replace(",", ".").astype("float64")
    df = df.sort_values("Date", ascending=True)
    return df

# Clean the account dataframe
df = clean_account_df("Account.csv")

# Export cleaned dataframe
df.to_csv("Account_clean.csv", index=False, encoding="utf-8")

def deposits_over_time(df):
    # Create a mask to identify rows where "Description" contains the specified strings
    mask = df["Mutation"].str.contains("iDEAL Deposit|iDEAL storting", na = False)

    # Calculate the cumulative sum for the "Amount" column where the mask is True
    # Use this to create a new "Deposits" column, filling NaN for non-matching rows
    df["Deposits"] = df["Amount"].where(mask).cumsum().ffill().fillna(0).astype(int)
    df = df.iloc[:, [0, 5]]  # Date, Deposits
    return df

def transactions(df):
    transactions_df = df.copy()
    pattern = r"(\w+)\s+(\d+)\s+@\s+([\d,\.]+)\s+([A-Z]{3})"
    transactions_df[["Action", "Quantity", "Price", "Currency"]] = (transactions_df["Mutation"].str.extract(pattern))
    transactions_df["Quantity"] = pd.to_numeric(transactions_df["Quantity"], errors="coerce").astype("Int64")
    transactions_df["Price"] = (transactions_df["Price"]
                   .str.replace(".", "", regex=False)
                   .str.replace(",",".")
                   .astype(float))
    transactions_df["Action"] = transactions_df["Action"].astype("category")
    transactions_df["Currency"] = transactions_df["Currency"].astype("category")
    transactions_df = transactions_df.dropna(subset=[transactions_df.columns[8]])
    return transactions_df

df.to_csv("Account_clean.csv", index=False, encoding="utf-8")
deposits_df = deposits_over_time(df)
transactions_df = transactions(df)

trades_df = transactions_df.loc[transactions_df["Action"].isin(["Koop", "Verkoop"]), 
                   ["Date", "Product", "Action", "Quantity"]].copy()
print(trades_df.head())

# -------------------------------
# 2. Normalize Quantity (positive for buy, negative for sell)
# -------------------------------
trades_df["Quantity"] = trades_df.apply(
    lambda row: row["Quantity"] if row["Action"] == "Koop" else -row["Quantity"],
    axis=1
)

dates = pd.date_range(trades_df["Date"].min(), trades_df["Date"].max(), freq="MS")

symbols_real = {
    "ALPHABET INC CLASS A": "GOOGL",
    "AMUNDI MSCI DISRUPTIVE TECHNOLOGY": "UNIC.MI",
    "AMUNDI NASDAQ-100 II UCITS ETF ACC": "UST.PA",
    "ASM INTERNATIONAL": "ASM.AS",
    "ASML HOLDING NV": "ASML.AS",
    "AST SPACEMOBILE INC": "ASTS",
    "AT&T INC": "T",
    "BE SEMICONDUCTOR INDUSTRIES NV": "BESI.AS",
    "BLACKBERRY LTD": "BB.TO",
    "BNP PARIBAS EASY STOXX EUROPE 600": "ETSZ.DE",
    "CLOVER HEALTH INVESTMENTS CORP": "CLOV",
    "GAMESTOP CORP": "GME",
    "HSBC MSCI WORLD UCITS ETF": "H4ZJ.BE",
    "ISHARES AEX UCITS ETF EUR (DIST)": "IAEX.AS",
    "ISHARES MSCI WORLD UCITS ETF USD (DIST)": "IQQW.DE",
    "ISHARES NASDAQ 100 UCITS ETF USD (ACC)": "CNDX.AS", 
    "ISHARES STOXX GLOBAL SELECT DIVIDEND": "ISPA.DE",
    "NVIDIA CORP": "NVDA",
    "PALANTIR TECHNOLOGIES INC": "PLTR",
    "PALANTIR TECHNOLOGIES INC. CLASS A": "PLTR",
    "RHEINMETALL AG": "RHM.DE",
    "UNILEVER PLC": "UNA.AS",
    "VANECK AEX UCITS ETF": "TDT.AS",
    "VANECK SEMICONDUCTOR UCITS ETF": "VVSM.DE",
    "VANGUARD S&P 500 UCITS ETF USD": "VUSA.AS",
    "VIRGIN GALACTIC HOLDINGS INC": "SPCE"
}

symbols = {
    "ALPHABET INC CLASS A": "GOOGL",
    "AMUNDI MSCI DISRUPTIVE TECHNOLOGY": "UNIC.MI",
    "AMUNDI NASDAQ-100 II UCITS ETF ACC": "UST.PA"
}

# 7. Fetch monthly price data for each stock
price_data = {}
#for name, ticker in symbols.items():
for name, ticker in list(symbols.items())[:3]:  # For testing, limit to first 3
    data = yf.download(
        ticker,
        start=dates.min(),
        end=dates.max(),
        interval="1mo",
        progress=False,
        auto_adjust=False,
        rounding=True,
    )
    if data.empty or "Open" not in data.columns:
        print(f"⚠️ No 'Open' price data for {name} ({ticker}), skipping...")
        continue
    price_data[name] = data["Open"]

print(price_data["ALPHABET INC CLASS A"].tail())
monthly_holdings = {}


for name in symbols.keys():
    stock_trades = trades_df[trades_df["Product"] == name].copy()
    if stock_trades.empty:
        continue
    # Resample to monthly, summing quantities
    stock_trades.set_index("Date", inplace=True)
    monthly_qty = stock_trades["Quantity"].resample("MS").sum().cumsum()
    monthly_holdings[name] = monthly_qty

# 8. Combine holdings and prices to get monthly value per stock
portfolio_monthly = pd.DataFrame(index=dates)

for name in monthly_holdings:
    qty = monthly_holdings[name].reindex(dates, method="ffill").fillna(0)
    price_df = price_data.get(name)
    if price_df is None:
        price_series = pd.Series(0, index=dates)
    else:
        # Select the first column (the ticker) from the DataFrame
        price_series = price_df.iloc[:, 0].reindex(dates, method="ffill").fillna(0)
    value = qty * price_series
    portfolio_monthly[name] = value

    #print(f"{name} qty:\n", qty.head())
    #print(f"{name} price_series:\n", price_series.head())
    #print(f"{name} value:\n", value.head())

# 9. Calculate total portfolio value per month
portfolio_monthly["Total"] = portfolio_monthly.sum(axis=1)

# 10. Save or display the result
print(portfolio_monthly)
portfolio_monthly.to_csv("monthly_portfolio_value.csv")