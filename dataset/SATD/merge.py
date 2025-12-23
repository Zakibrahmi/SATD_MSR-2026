import pandas as pd
import re

# --- Input file names ---
agent_file = "./patchs/Agent/autres/All_SATD_comments_Agent.xlsx"
main_file = "./patchs/Agent/autres/All_SATD_comments.xlsx"
output_file = "./patchs/Agent/autres/All_SATD_comments_Agent_with_Coauthors.xlsx"

# --- Normalize and clean 'comment' text for reliable matching ---
def normalize_comment(s):
    if isinstance(s, str):
        s = s.lower().strip()
        s = re.sub(r'\s+', ' ', s)
        return s
    return s

# --- Load Excel files ---
df_agent = pd.read_excel(agent_file, sheet_name="SATD")
df_main = pd.read_excel(main_file, sheet_name="SATD")

# --- Clean comment column ---
df_agent["comment_clean"] = df_agent["comment"].apply(normalize_comment)
df_main["comment_clean"] = df_main["comment"].apply(normalize_comment)

# --- Merge on cleaned comment ---
merged_df = df_agent.merge(
    df_main[["comment_clean", "coauthors"]],
    on="comment_clean",
    how="left",
    suffixes=("", "_from_main")
)

# --- Update or create coauthors ---
if "coauthors" in df_agent.columns:
    merged_df["coauthors"] = merged_df["coauthors"].combine_first(merged_df["coauthors_from_main"])
else:
    merged_df["coauthors"] = merged_df["coauthors_from_main"]

# --- Drop helper columns ---
merged_df.drop(columns=["comment_clean", "coauthors_from_main"], inplace=True, errors="ignore")

# --- Save result ---
merged_df.to_excel(output_file, index=False)

# --- Report ---
matched = merged_df["coauthors"].notna().sum()
total = len(merged_df)
print(f"✅ Merge complete! Saved as: {output_file}")
print(f"📊 Matched coauthors for {matched}/{total} comments ({matched/total:.1%}).")
