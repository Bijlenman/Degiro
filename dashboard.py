import dash
from dash import dcc, html, dash_table, Input, Output
import pandas as pd
import re

# Explicitly load only the useful columns
usecols = [0, 3, 4, 5, 8]

df = pd.read_csv("Account.csv",usecols=[0, 3, 4, 5, 8])

# Rename columns
df.columns = ["Date", "Product", "Description","Mutation", "Amount"]

# Fill missing text and drop empty columns where date is empty
df["Description"] = df["Description"].fillna("")
df["Product"] = df["Product"].fillna("")
df = df.dropna(subset=[df.columns[0]])

# Convert dtypes
df["Date"] = pd.to_datetime(df["Date"], format="%d-%m-%Y")
df["Description"] = df["Description"].astype("string")
df["Product"] = df["Product"].astype("category")
df["Amount"] = df["Amount"].str.replace(",",".").astype("float64")

df = df.sort_values("Date", ascending=True)

def deposits_over_time(df):
    # Create a mask to identify rows where "Description" contains the specified strings
    mask = df["Mutation"].str.contains("iDEAL Deposit|iDEAL storting", na = False)

    # Calculate the cumulative sum for the "Amount" column where the mask is True
    # Use this to create a new "Deposits" column, filling NaN for non-matching rows
    df["Deposits"] = df["Amount"].where(mask).cumsum().ffill().fillna(0).astype(int)
    df = df.iloc[:, [0, 5]]  # Date, Deposits
    return df

def transactions(df):
    pattern = r"(\w+)\s+(\d+)\s+@\s+([\d,\.]+)\s+([A-Z]{3})"
    df[["Action", "Quantity", "Price", "Currency"]] = (df["Mutation"].str.extract(pattern))
    df["Quantity"] = pd.to_numeric(df["Quantity"], errors="coerce").astype("Int64")
    df["Price"] = (df["Price"]
                   .str.replace(".", "", regex=False)
                   .str.replace(",",".")
                   .astype(float))
    df["Action"] = df["Action"].astype("category")
    df["Currency"] = df["Currency"].astype("category")
    df = df.dropna(subset=[df.columns[8]])
    return df

deposits_df = deposits_over_time(df)
transactions_df = transactions(df)

app = dash.Dash(__name__) 

app.layout = html.Div(
    children=[
        html.H1(children="Investment Dashboard"),

        # Deposits graph
        html.Div([
            html.H2("Deposits over time"),

            dcc.Graph(
                id="deposits-graph",
                figure={
                    "data": [
                        # --- Main deposits trace ---
                        {
                            "x": deposits_df["Date"],
                            "y": deposits_df["Deposits"],
                            "type": "lines",
                            "name": "Deposits",
                        },
                        # --- Yearly labels trace ---
                        {
                            "x": deposits_df.set_index("Date")["Deposits"]
                                .resample("YS").first().reset_index()["Date"],
                            "y": deposits_df.set_index("Date")["Deposits"]
                                .resample("YS").first().reset_index()["Deposits"],
                            "mode": "markers+text",
                            "text": deposits_df.set_index("Date")["Deposits"]
                                .resample("YS").first().reset_index()["Deposits"]
                                .astype(int),
                            "textposition": "top center",
                            "marker": {"size": 8, "color": "red"},
                            "name": "Yearly Labels"
                        }
                    ],
                    "layout": {
                        "title": "Deposits over years",
                        "xaxis": {"title": "Date"},
                        "yaxis": {"title": "Deposits (€)"}
                    }
                }
            )
        ]),

        html.Hr(),

        # Dropdown + table for products
        html.Div([
            html.H2("Filter Transactions by Product"),
            dcc.Dropdown(
                id="product-dropdown",
                options=[{"label": prod, "value": prod} for prod in transactions_df["Product"].unique()],
                multi=True,
                placeholder="Select product(s)"
            ),
            dash_table.DataTable(
                data=transactions_df.to_dict("records"),
                id="filtered-table",
                columns=[{"name": col, "id": col} for col in transactions_df.columns],
                style_table={'height': '300px', 'overflowY': 'auto'}
            )
        ])
    ]
)


# Callback to update filtered table
@app.callback(
    Output("filtered-table", "data"),
    Input("product-dropdown", "value")
)
def update_table(selected_products):
    if not selected_products:  # nothing selected
        return transactions_df.to_dict("records")
    # Filter df by selection
    filtered_df = transactions_df[transactions_df["Product"].isin(selected_products)]
    return filtered_df.to_dict("records")


if __name__ == "__main__":
    app.run(debug=True)
