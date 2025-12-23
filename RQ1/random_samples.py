import pandas as pd

def sample_satd_without_fix(
        file_path: str,
        n: int,
        comment_column: str = "comment",
        drop_duplicates_on: str = None,   # or "comment" to enforce unique comments
        output_file: str = None           # optional: save to Excel
    ):
    """
    Extract n samples from an Excel file:
    - Removes rows where comment contains the word "fix" (case-insensitive)
    - Ensures no redundancy (duplicates removed)
    - Returns full rows with all columns

    Parameters
    ----------
    file_path : str
        Path to the Excel file.
    n : int
        Number of samples to extract.
    comment_column : str
        Column containing SATD comments.
    drop_duplicates_on : str or None
        Column name to enforce uniqueness (e.g., "comment").
        If None → remove duplicate rows entirely.
    output_file : str or None
        If provided, results will be saved to an Excel file.

    Returns
    -------
    pd.DataFrame
        DataFrame containing the sampled rows.
    """

    # -------------------------------
    # 1. Load Excel
    # -------------------------------
    df = pd.read_excel(file_path)

    # Normalize comment column to string
    df[comment_column] = df[comment_column].astype(str)

    # -------------------------------
    # 2. Remove comments containing "fix" (case-insensitive)
    # -------------------------------
    df = df[~df[comment_column].str.contains(r"\bfix\b", case=False, na=False)]

    # -------------------------------
    # 3. Remove duplicates
    # -------------------------------
    if drop_duplicates_on:
        df = df.drop_duplicates(subset=[drop_duplicates_on])
    else:
        df = df.drop_duplicates()

    # -------------------------------
    # 4. Sample n rows without replacement
    # -------------------------------
    if len(df) < n:
        raise ValueError(f"Not enough rows ({len(df)}) to sample {n} unique values.")

    sample_df = df.sample(n=n, replace=False, random_state=42)

    # -------------------------------
    # 5. Save if requested
    # -------------------------------
    if output_file:
        sample_df.to_excel(output_file, index=False)
        print(f"Sample saved to: {output_file}")

    return sample_df
if __name__ == "__main__":
    sample = sample_satd_without_fix(
    file_path="./SATD/SATD_Human.xlsx",
     n=300,
    comment_column="comment",
    drop_duplicates_on="comment",
    output_file="./SATD/SATD_Human_300.xlsx"
)
