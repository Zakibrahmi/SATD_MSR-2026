import pandas as pd

# Path to your Excel file
file_path = "./patchs/Agent/All_SATD_comments_Agent.xlsx"

# Load the specific sheet
df = pd.read_excel(file_path, sheet_name="SATD")

# Ensure columns exist
if "author" not in df.columns or "comment" not in df.columns:
    raise ValueError("The Excel sheet must contain 'author' and 'comment' columns.")

# Drop rows where either author or comment is missing
df = df.dropna(subset=["author", "comment"])

# Count the number of comments per author
comment_counts = df.groupby("author")["comment"].count().reset_index()

# Rename columns for clarity
comment_counts.columns = ["Author", "Number_of_Comments"]

# Sort by number of comments descending
comment_counts = comment_counts.sort_values(by="Number_of_Comments", ascending=False)

# Display result
print(comment_counts)

# Optionally save to new Excel or CSV file
comment_counts.to_excel("./patchs/Agent/ai_author_SATD_counts.xlsx", index=False)
# Or: comment_counts.to_csv("author_comment_counts.csv", index=False)
