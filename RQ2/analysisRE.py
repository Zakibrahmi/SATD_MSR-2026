import pandas as pd
import numpy as np
from scipy.stats import kruskal

# ------------------------------------------
# Summary statistics for a single agent
# ------------------------------------------
def summary_for_agent(df, agent, metrics):
    rows = []

    # Filter rows for the given agent
    df_agent = df[df["author"] == agent]

    for metric in metrics:
        data = df_agent[metric].dropna()

        if len(data) == 0:
            continue

        rows.append({
            "Metric": metric,
            "Min": data.min(),
            "Q1": data.quantile(0.25),
            "Median": data.median(),
            "Mean": data.mean(),
            "Q3": data.quantile(0.75),
            "Max": data.max()
        })

    return pd.DataFrame(rows)


# ------------------------------------------
# MAIN SCRIPT
# ------------------------------------------
df = pd.read_excel("./Track/satd_phase2_effort_Agent.xlsx")

# Normalize column names
df.columns = df.columns.str.lower().str.strip()

# Agents present in the dataset
agents = df["author"].unique().tolist()
print("Detected agents:", agents)

# Remediation metrics
metrics = [
    "time_to_resolution_hours",
    "files_changed_fix_commit",
    "loc_added_fix_commit",
    "loc_deleted_fix_commit",
    "commits_touching_file_until_fix"
]

# ------------------------------------------
# Compute Kruskal–Wallis for each metric
# ------------------------------------------
kruskal_rows = []

for metric in metrics:
    groups = [df[df["author"] == agent][metric].dropna() for agent in agents]

    # Only test if we have ≥ 2 non-empty groups
    valid_groups = [g for g in groups if len(g) > 0]

    if len(valid_groups) >= 2:
        H, p = kruskal(*valid_groups)
    else:
        H, p = np.nan, np.nan

    kruskal_rows.append({
        "Metric": metric,
        "H-statistic": H,
        "p-value": p
    })

kruskal_df = pd.DataFrame(kruskal_rows)


# ------------------------------------------
# SAVE EVERYTHING TO EXCEL
# ------------------------------------------
output_file = "agent_summary_and_pvalues.xlsx"

with pd.ExcelWriter(output_file, engine="xlsxwriter") as writer:

    # One sheet per agent
    for agent in agents:
        agent_df = summary_for_agent(df, agent, metrics)
        agent_df.to_excel(writer, sheet_name=str(agent), index=False)

    # One sheet for p-values
    kruskal_df.to_excel(writer, sheet_name="P_values", index=False)

print("\nSaved Excel file:", output_file)
