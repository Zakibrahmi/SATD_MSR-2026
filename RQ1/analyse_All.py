import pandas as pd
from scipy.stats import kruskal

# ----------------------------------------------------
# 1. Load the unified Excel file
# ----------------------------------------------------
input_path = "./SATD/satd_Quality_Human_Agent.xlsx"   # <-- One file now
df = pd.read_excel(input_path)

# Normalize author values
df["author"] = df["author"].astype(str).str.strip()

# ----------------------------------------------------
# 2. Normalize metrics ONLY for Global Quality Score
# ----------------------------------------------------
to_normalize = [
    "FRE_Readability",
    "GF_Comprehensibility",
    "Technical_Specificity",
    "Comment_Quality_Level"
]

def normalize(series):
    return (series - series.min()) / (series.max() - series.min())

# Compute normalized values
for col in to_normalize:
    df[col + "_norm"] = normalize(df[col])

# Global score = mean of normalized metrics
df["Global_Quality_Score"] = df[
    [
        "FRE_Readability_norm",
        "GF_Comprehensibility_norm",
        "Technical_Specificity_norm",
        "Comment_Quality_Level_norm"
    ]
].mean(axis=1)

# ----------------------------------------------------
# 3. Compute mean metrics per author group
# ----------------------------------------------------
mean_metrics = df.groupby("author")[
    [
        "FRE_Readability",
        "GF_Comprehensibility",
        "Technical_Specificity",
        "Comment_Quality_Level",
        "Global_Quality_Score"
    ]
].mean()

# ----------------------------------------------------
# 4. Kruskal–Wallis p-values across all authors
# ----------------------------------------------------
pvalues = {}
metrics_for_stats = [
    "FRE_Readability",
    "GF_Comprehensibility",
    "Technical_Specificity",
    "Comment_Quality_Level",
    "Global_Quality_Score"
]

for metric in metrics_for_stats:
    groups = [df[df["author"] == author][metric] for author in df["author"].unique()]
    pvalues[metric] = kruskal(*groups).pvalue

pvalue_df = pd.DataFrame.from_dict(pvalues, orient="index", columns=["p-value"])

# ----------------------------------------------------
# 5. Compute CQL distribution (percentage per level)
# ----------------------------------------------------
cql_dist = (
    df.groupby(["author", "Comment_Quality_Level"])
      .size()
      .groupby(level=0)
      .apply(lambda x: 100 * x / x.sum())
      .unstack()
      .fillna(0)
)

cql_dist.columns = ["%Level1", "%Level2", "%Level3"]

# ----------------------------------------------------
# 6. Save everything to Excel
# ----------------------------------------------------
output_path = "./SATD/SATD_Quality_Analysis_Final.xlsx"

with pd.ExcelWriter(output_path, engine="openpyxl") as writer:
    mean_metrics.to_excel(writer, sheet_name="Mean_Metrics")
    cql_dist.to_excel(writer, sheet_name="CQL_Distribution")
    pvalue_df.to_excel(writer, sheet_name="PValues")

print("DONE! File saved to:", output_path)
