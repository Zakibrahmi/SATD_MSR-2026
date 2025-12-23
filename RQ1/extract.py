import pandas as pd

import pandas as pd
import re

def sample_satd_by_agent(
        input_file: str,
        output_file: str,
        sheet_name: str = "SADT",
        author_col: str = "author",
        comment_col: str = "comment",
        n: int = 100,
        random_seed: int = 42
    ):
    """
    Samples exactly N unique comments per agent from an Excel file.
    Near-duplicate SATD comments (differences in spacing, line breaks, or casing)
    are removed using comment normalization.
    """

    # --- Load Excel ---
    df = pd.read_excel(input_file, sheet_name=sheet_name)

    # --- Validate required columns ---
    if author_col not in df.columns or comment_col not in df.columns:
        raise ValueError(f"Columns '{author_col}' and/or '{comment_col}' were not found.")

    # --- Drop missing values ---
    df = df.dropna(subset=[author_col, comment_col])

    # --- Normalize comments to detect duplicates ---
    def normalize(text: str) -> str:
        text = text.strip().lower()                              # remove leading/trailing spaces + lowercase
        text = re.sub(r"\s+", " ", text)                         # collapse multiple spaces/newlines
        text = text.replace("\t", " ")                           # remove tabs
        return text

    df["comment_norm"] = df[comment_col].apply(normalize)

    # --- Remove duplicate comments using normalized text ---
    df = df.drop_duplicates(subset=["author", "comment_norm"])

    # --- Sample per agent ---
    sampled_dfs = []
    for agent, group in df.groupby(author_col):
        if len(group) < n:
            print(f"[WARNING] Agent '{agent}' has only {len(group)} unique comments (< {n}). Skipping.")
            continue

        sampled = group.sample(n=n, random_state=random_seed)
        sampled_dfs.append(sampled)

    # --- Combine samples ---
    if not sampled_dfs:
        raise ValueError("No agent had enough unique SATD comments to sample.")

    final_df = pd.concat(sampled_dfs, ignore_index=True)

    # --- Save output ---
    final_df.to_excel(output_file, index=False)
    print(f"Saved sample file: {output_file}")



# ----------------------------
# Example usage
# ----------------------------
if __name__ == "__main__":
    sample_satd_by_agent(
        input_file="./SATD/Final_Agent_SATDs_2025-12-14.xlsx",
        output_file="./SATD/sampled_satd_83.xlsx",
        sheet_name="SATD",
        author_col="author",
        comment_col="comment",
        n=83  # your sample size
    )
