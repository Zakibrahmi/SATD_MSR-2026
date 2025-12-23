import pandas as pd
import numpy as np

# ==========================================
# LOAD DATA
# ==========================================
df = pd.read_excel("SATD_Quality.xlsx") 
df["author"] = df["author"].astype(str)

# Ensure numeric columns
for col in ["FRE_Readability", "GF_Comprehensibility", "Technical_Specificity", "Comment_Quality_Level"]:
    df[col] = pd.to_numeric(df[col], errors="coerce")

# ==========================================
# 1. PER-AGENT SUMMARY STATISTICS (TABLE)
# ==========================================
agent_stats = df.groupby("author").agg({
    "FRE_Readability": "mean",
    "GF_Comprehensibility": "mean",
    "Technical_Specificity": "mean",
    "Comment_Quality_Level": "mean"
}).round(3)


# ==========================================
# 2. CQL DISTRIBUTION BY AGENT (TABLE)
# ==========================================
cql_dist = (
    df.groupby(["author", "Comment_Quality_Level"]).size()
    .groupby(level=0)
    .apply(lambda x: 100 * x / x.sum())
    .unstack(fill_value=0)
    .round(2)
)

cql_dist.columns = ["%Level1", "%Level2", "%Level3"]


# ==========================================
# 3. GLOBAL SATD QUALITY SCORE
# ==========================================

# Normalize readability (higher = better)
df["FRE_norm"] = (df["FRE_Readability"] - df["FRE_Readability"].min()) / \
                 (df["FRE_Readability"].max() - df["FRE_Readability"].min())

# Normalize FOG (lower = better)
df["FOG_norm"] = 1 - (
    (df["GF_Comprehensibility"] - df["GF_Comprehensibility"].min()) /
    (df["GF_Comprehensibility"].max() - df["GF_Comprehensibility"].min())
)

# Normalize CQL
df["CQL_norm"] = (df["Comment_Quality_Level"] - 1) / 2

# Technical specificity already normalized
df["Spec_norm"] = df["Technical_Specificity"]

# Global SATD quality score
df["Global_SATD_Quality"] = df[["FRE_norm", "FOG_norm", "Spec_norm", "CQL_norm"]].mean(axis=1)

global_scores = df.groupby("author")["Global_SATD_Quality"].mean().round(3)


# ==========================================
# 4. EXPORT RESULTS TO EXCEL
# ==========================================
output_file = "satd_quality_analysis.xlsx"

with pd.ExcelWriter(output_file, engine="xlsxwriter") as writer:
    agent_stats.to_excel(writer, sheet_name="PerAgent_Stats")
    cql_dist.to_excel(writer, sheet_name="CQL_Distribution")
    global_scores.to_excel(writer, sheet_name="Global_Quality_Score")

    # Save full dataset with normalized fields
    df.to_excel(writer, sheet_name="Full_Normalized_Data", index=False)

print(f"✔ Results saved to: {output_file}")
