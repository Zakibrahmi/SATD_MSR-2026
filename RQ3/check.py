import pandas as pd

new_file = "Final_Agent_SATDs_2025-12-05.xlsx"
old_file = "satd_classified_Agent_2025-12-04_OLD.xlsx"

df_new = pd.read_excel(new_file)
df_old = pd.read_excel(old_file)

df_new.columns = df_new.columns.str.strip().str.lower()
df_old.columns = df_old.columns.str.strip().str.lower()

# ------------------------------------
# AUTO-DETECT TOPIC AND SUBTOPIC COLUMNS
# ------------------------------------
topic_column = None
subtopic_column = None

for col in df_old.columns:
    if "topic" in col and "sub" not in col:
        topic_column = col
    if "sub" in col and "topic" in col:
        subtopic_column = col

print("Detected topic column:", topic_column)
print("Detected sub-topic column:", subtopic_column)

# Key column
key_column = "comment"

df_merged = df_new.merge(
    df_old[[key_column, topic_column, subtopic_column]],
    on=key_column,
    how="left"
)

df_merged.to_excel("Final_Agent_SATDs_2025-12-05_Updated.xlsx", index=False)

print("Merge completed.")
