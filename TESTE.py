import pandas as pd

# Sample DataFrames
df1 = pd.DataFrame({
    'id': [1, 2, 3],
    'value': ['A', 'B', 'C'],
    
})

df2 = pd.DataFrame({
    'id': [2, 3, 4],
    'value': ['B', 'C_updated', 'D']
})

print("DataFrame 1:")
print(df1)

print("\nDataFrame 2:")
print(df2)

# 1. Find rows not present in each other
merged = pd.merge(df1, df2, on='id', how='outer', indicator=True)
differences = merged[merged['_merge'] != 'both']
print("Rows not present in each other:")
print(differences)

# 2. Find rows with updates
# Here we assume 'id' is the identifier for updates
updated_rows = df1.merge(df2, on='id', suffixes=('_banco', '_modulacao'))
updates = updated_rows[updated_rows['value_banco'] != updated_rows['value_modulacao']]
print("\nUpdated rows:")
print(updates)
