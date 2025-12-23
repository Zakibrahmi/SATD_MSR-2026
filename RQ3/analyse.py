import pandas as pd
import re

def satd_topic_distribution(
        path,
        sheet_name=None,
        index_col=None,
        normalize="lower",
        output="satd_topic_distribution.xlsx"
    ):
    """
    Compute SATD Topic distribution per author (case-insensitive + cleaned)
    and save results into an Excel file (Counts + Percentages).
    """

    # -------------------------
    # Load dataset
    # -------------------------
    if path.endswith(".csv"):
        df = pd.read_csv(path)
    else:
        df = pd.read_excel(path, sheet_name=sheet_name, index_col=index_col)

    # -------------------------
    # Ensure required columns
    # -------------------------
    required = ["author", "Topic"]
    for col in required:
        if col not in df.columns:
            raise ValueError(f"Missing required column: {col}")

    # -------------------------
    # Helper normalization function
    # -------------------------
    def clean_text(x):
        if pd.isna(x):
            return x

        x = str(x)

        # Trim whitespace
        x = x.strip()

        # Remove invisible Unicode characters
        x = re.sub(r"[\u200b\u200c\u200d\uFEFF]", "", x)

        # Replace multiple spaces with a single space
        x = re.sub(r"\s+", " ", x)

        # Apply case normalization
        if normalize == "lower":
            return x.lower()
        elif normalize == "upper":
            return x.upper()
        elif normalize == "title":
            return x.title()

        return x

    # -------------------------
    # Apply cleaning
    # -------------------------
    df["author"] = df["author"].apply(clean_text)
    df["Topic"] = df["Topic"].apply(clean_text)

    # -------------------------
    # Use only TOPIC as category
    # -------------------------
    df["Category"] = df["Topic"]

    # -------------------------
    # Compute counts per author
    # -------------------------
    df_counts = df.groupby(["author", "Category"]).size().unstack(fill_value=0)

    # -------------------------
    # Compute percentages
    # -------------------------
    df_percent = df_counts.div(df_counts.sum(axis=1), axis=0) * 100

    # -------------------------
    # Save results into Excel
    # -------------------------
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        df_counts.to_excel(writer, sheet_name="Counts")
        df_percent.round(2).to_excel(writer, sheet_name="Percentages")

    print(f"\n✔ Results successfully saved: {output}\n")
    return df_counts, df_percent




import pandas as pd
import re

def clean_sheet_name(name):
    """
    Clean author names for Excel sheet titles.
    Removes invalid characters: : \ / ? * [ ]
    Truncates to 31 characters (Excel limit).
    """
    name = re.sub(r'[:\\/*?\[\]]', '_', name)   # replace invalid chars
    return name[:31]                             # Excel limit


def subtopic_percentage_by_agent(
        input_file,
        sheet_name=None,
        output_file="SubTopic_By_Agent.xlsx"
    ):
    """
    Computes % distribution of Sub-Topics inside selected Topics for each agent.
    Required columns: 'author', 'Topic', 'Sub-Topic'
    """

    # Load Excel file
    df = pd.read_excel(input_file, sheet_name=sheet_name)

    # Normalize column names just in case
    df.columns = df.columns.str.strip()
    print(df.columns)
    # Ensure required columns exist
    if not {"author", "Topic", "Sub-Topic"}.issubset(df.columns):
        raise ValueError("Input file must contain 'author', 'Topic', 'Sub-Topic' columns")

    # -----------------------------------------
    # Normalize text (handle small/capital)
    # -----------------------------------------
    def norm(x):
        return str(x).strip().lower()

    df["author"] = df["author"].apply(norm)
    df["Topic"] = df["Topic"].apply(norm)
    df["Sub-Topic"] = df["Sub-Topic"].apply(norm)

    # -----------------------------------------
    # Keep ONLY selected topics
    # -----------------------------------------
    allowed_topics = {
        "requirement",
        "code",
        "design",
        "dependency",
        "infrastructure and pipeline",
        "defect",
        "documentation"
    }

    df = df[df["Topic"].isin(allowed_topics)]

    # -----------------------------------------
    # Excel writer
    # -----------------------------------------
    writer = pd.ExcelWriter(output_file, engine="openpyxl")

    # -----------------------------------------
    # Process each agent
    # -----------------------------------------
    for agent in df["author"].unique():

        df_agent = df[df["author"] == agent]

        # If agent name has invalid Excel characters
        sheet = clean_sheet_name(agent)

        # Pivot (counts)
        pivot_counts = pd.pivot_table(
            df_agent,
            index="Topic",
            columns="Sub-Topic",
            aggfunc="size",
            fill_value=0
        )

        # Percentages per Topic
        pivot_percent = pivot_counts.div(pivot_counts.sum(axis=1), axis=0) * 100

        # Save to sheet
        pivot_percent.to_excel(writer, sheet_name=sheet)

    writer.close()
    print(f"✔ Excel file created: {output_file}")
# --------------------------
# Example usage
# --------------------------
if __name__ == "__main__":
    subtopic_percentage_by_agent(
        input_file="Final_Agent_SATDs_Classification_10-12-2025.xlsx",     # your file here
        sheet_name=0,                     # or the sheet name
        output_file="SATD_SubTopic_By_Agent.xlsx"
    )
"""
if __name__ == "__main__":
    counts, perc = satd_topic_distribution(
        path="Final_Agent_SATDs_Classification_10-12-2025.xlsx",
        sheet_name="Sheet1",
        normalize="lower",
        output="SATD_Topic_Distribution.xlsx"
    )

    print("\n=== COUNTS ===")
    print(counts)

    print("\n=== PERCENTAGES ===")
    print(perc.round(2))
"""