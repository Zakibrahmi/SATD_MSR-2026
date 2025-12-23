import pandas as pd

# ---------------------------------------------------------
# Load Excel file
# ---------------------------------------------------------
df = pd.read_excel("Agent_Human_Quality.xlsx")

# Ensure clean author column
df["author"] = df["author"].astype(str).str.strip()

# ---------------------------------------------------------
# 1) Count levels per author
# ---------------------------------------------------------
counts = (
    df.groupby(["author", "Comment_Quality_Level"])
      .size()
      .unstack(fill_value=0)
)

# Rename columns for clarity
counts.columns = ["Level1_Count", "Level2_Count", "Level3_Count"]

# ---------------------------------------------------------
# 2) Percent distribution per author
# ---------------------------------------------------------
percent = counts.div(counts.sum(axis=1), axis=0) * 100
percent.columns = ["%Level1", "%Level2", "%Level3"]

# ---------------------------------------------------------
# 3) Combine both tables
# ---------------------------------------------------------
result = pd.concat([counts, percent], axis=1)

# ---------------------------------------------------------
# Display result
# ---------------------------------------------------------
print(result)

# ---------------------------------------------------------
# Save to Excel
# ---------------------------------------------------------
result.to_excel("CQL_Counts_and_Percentages.xlsx", index=True)

print("\nSaved to CQL_Counts_and_Percentages.xlsx")
