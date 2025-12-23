import pandas as pd
import re

def normalize_comment(text: str) -> str:
    """Normalize text to detect duplicates reliably."""
    if not isinstance(text, str):
        return ""
    t = text.lower().strip()
    t = re.sub(r"[^a-z0-9]+", " ", t)  # keep only alphanumeric chars
    return t.strip()


def clean_satd_excel(input_excel: str, output_excel: str,
                     comment_col: str = "comment"):
    """
    Removes:
      - duplicate SATD comments (normalized)
      - any comment containing 'fix' in any form

    Saves cleaned file to output_excel.
    """

    # Load Excel
    df = pd.read_excel(input_excel)

    if comment_col not in df.columns:
        raise ValueError(f"Column '{comment_col}' does not exist in file.")

    # Make a working copy
    df["comment_norm"] = df[comment_col].apply(normalize_comment)

    # --------------------------------------
    # 1️⃣ Remove rows where comment includes "fix"
    # --------------------------------------
    df = df[~df["comment_norm"].str.contains(r"\bfix\b", regex=True)]

    # --------------------------------------
    # 2️⃣ Remove duplicates based on normalized comment
    # --------------------------------------
    df = df.drop_duplicates(subset=["comment_norm"], keep="first")

    # Remove helper column
    df = df.drop(columns=["comment_norm"])

    # Save cleaned file
    df.to_excel(output_excel, index=False)
    print(f"✔ Cleaning complete → saved to {output_excel}")


# Example usage:
clean_satd_excel("./Human/SATD_Human_Introduced.xlsx", "cleaned_satd.xlsx")
