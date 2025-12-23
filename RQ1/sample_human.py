import pandas as pd

# ----------------------------------------
# Configuration
# ----------------------------------------

file_path = "Human.xlsx"
sheet_name = "SATDs"

# Developers to extract
target_authors = [
    "CHAMI Rachid",
    "IkedaNoritaka",
    "Jarred Sumner",
    "Hector Hernandez",
    "Evan Forbes",
    "Axionize",
    "morizon"
]

sample_size = 320   # number of SATD to sample

# ----------------------------------------
# Load Excel file
# ----------------------------------------
df = pd.read_excel(file_path, sheet_name=sheet_name)

# Ensure author column is clean
df["author"] = df["author"].astype(str).str.strip()

# ----------------------------------------
# Filter SATD for these developers
# ----------------------------------------
filtered_df = df[df["author"].isin(target_authors)]

# Check dataset size
total_available = len(filtered_df)
print(f"Total SATD available from selected developers: {total_available}")

if total_available < sample_size:
    raise ValueError(
        f"Not enough SATD to sample {sample_size}. "
        f"Only {total_available} available."
    )

# ----------------------------------------
# Random sample of 320 SATDs
# ----------------------------------------
sampled_df = filtered_df.sample(n=sample_size, random_state=42)

# ----------------------------------------
# Save output
# ----------------------------------------
sampled_df.to_excel("samples_Human_SATD.xlsx", index=False)

print("Done! Saved: Selected_320_Human_SATD.xlsx")
