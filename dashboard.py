import dash
from dash import dcc
from dash import html
import pandas as pd

df = pd.read_csv("Account.csv",
                 decimal=",")
df = df.iloc[::-1]  # Reverse the df
df = df.iloc[:, [0, 3, 5, 7, 8]]
df.columns = ["Date", "Product", "Description", "Mutation", "Amount"]
df["Description"] = df["Description"].fillna("")
df["Date"] = pd.to_datetime(df["Date"], format="%d-%m-%Y")
df["Product"] = df["Product"].astype(str)

# Create a mask to identify rows where "Description" contains the specified strings
mask = df["Description"].str.contains("iDEAL Deposit|iDEAL starting", na = False) & ~df["Date"].isna()

# Calculate the cumulative sum for the "Amount" column where the mask is True
# Use this to create a new "Deposits" column, filling NaN for non-matching rows
df["Deposits"] = df["Amount"].where(mask).cumsum().ffill().fillna(0).astype(int)
print(df[df["Date"].isna()])

df = df.iloc[:, [0, 5]]  # Date, Deposits


app = dash.Dash(__name__) 

app.layout = html.Div(
    children=[
        html.H1(children="Deposits",),
        html.P(children="Show deposits"),
        dcc.Graph(
            figure={
                "data": [
                    {
                        "x": df["Date"],
                        "y": df["Deposits"],
                        "type": "lines",
                    },
                ],
                "layout": {"title:": "Deposits over years"}
            }
        )     
    ]
)

if __name__ == "__main__":
    app.run(debug=True)
