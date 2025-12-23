import pandas as pd
import requests
import re
from difflib import SequenceMatcher


# ----------------------------------------------------------
# Helpers: normalization and similarity
# ----------------------------------------------------------

def clean_for_similarity(text: str) -> str:
    """Light cleaning for similarity comparison (lowercase + single spaces)."""
    if text is None:
        return ""
    text = text.strip().lower()
    # collapse whitespace
    text = re.sub(r"\s+", " ", text)
    return text


def similarity(a: str, b: str) -> float:
    """Return a similarity ratio between 0 and 1."""
    return SequenceMatcher(None, a, b).ratio()


# ----------------------------------------------------------
# Convert GitHub BLOB URL → RAW URL
# ----------------------------------------------------------

def blob_to_raw(blob_url: str) -> str:
    """
    Convert GitHub blob URL to raw URL.
    Example:
      blob: https://github.com/org/repo/blob/sha/path/file.ts
      raw : https://raw.githubusercontent.com/org/repo/sha/path/file.ts
    """
    raw = blob_url.replace("github.com", "raw.githubusercontent.com")
    raw = raw.replace("/blob/", "/")
    # strip any fragment like #L123
    raw = raw.split("#")[0]
    return raw


# ----------------------------------------------------------
# Find the *best* matching line in the raw file
# ----------------------------------------------------------

def find_line_in_raw_file(blob_url: str, satd_text: str, min_similarity: float = 0.65) -> int | None:
    """
    Download the file using the blob URL and search for the SATD inside it.
    Instead of stopping at the first match, compute similarity with *all* lines
    and return the line with the highest similarity above a threshold.
    """
    raw_url = blob_to_raw(blob_url)

    try:
        resp = requests.get(raw_url)
        if resp.status_code != 200:
            print(f"[WARN] Cannot download raw file ({resp.status_code}): {raw_url}")
            return None
        content = resp.text
    except Exception as e:
        print(f"[ERROR] Failed to fetch raw file: {e}")
        return None

    satd_clean = clean_for_similarity(satd_text)
    if not satd_clean:
        return None

    best_ratio = 0.0
    best_line_no = None

    for i, line in enumerate(content.split("\n"), start=1):
        # skip empty/near-empty lines
        if not line.strip():
            continue

        line_clean = clean_for_similarity(line)
        if not line_clean:
            continue

        # compute similarity
        ratio = similarity(satd_clean, line_clean)

        # keep best match
        if ratio > best_ratio:
            best_ratio = ratio
            best_line_no = i

    # only accept if the best match is good enough
    if best_ratio >= min_similarity:
        # print(f"[DEBUG] Best match sim={best_ratio:.2f} at line {best_line_no}")
        return best_line_no

    return None


# ----------------------------------------------------------
# Extract file path (optional metadata, URL unchanged)
# ----------------------------------------------------------

def extract_file_path_from_blob(url: str) -> str | None:
    """
    Extract just the file path from a GitHub blob URL, minimally decoding %2F → /.
    Example:
      https://github.com/org/repo/blob/sha/src%2Fapi%2Ffile.ts#L10
      → src/api/file.ts
    """
    try:
        after_blob = url.split("/blob/", 1)[1]          # "sha/src%2Fapi%2Ffile.ts#L10"
        file_part = after_blob.split("/", 1)[1]         # "src%2Fapi%2Ffile.ts#L10"
        file_part = file_part.split("#")[0]             # "src%2Fapi%2Ffile.ts"
        file_path = file_part.replace("%2F", "/")
        return file_path
    except Exception:
        return None


# ----------------------------------------------------------
# Main Pipeline: Excel in → Excel out (with line_number + updated URL)
# ----------------------------------------------------------

def annotate_satd_excel_with_line_numbers(
    input_excel: str,
    output_excel: str,
    comment_col: str = "comment",
    url_col: str = "url"
):
    """
    Reads an Excel file containing SATD (with at least columns: comment, url),
    computes the *most likely* line number for each SATD by downloading the
    raw file from GitHub and doing best-line similarity matching, and outputs
    a new Excel with:

      - all original columns
      - file_path
      - line_number
      - url updated with #L<line_number> (if found)
    """

    print(f"Loading Excel: {input_excel}")
    df = pd.read_excel(input_excel)

    out_rows = []

    for idx, row in df.iterrows():
        comment = str(row[comment_col]).strip()
        url = str(row[url_col]).strip()

        # optional: get file path (for your own analysis)
        file_path = extract_file_path_from_blob(url)

        line_no = find_line_in_raw_file(url, comment)

        updated_url = url
        if line_no is not None:
            if "#L" in updated_url:
                updated_url = re.sub(r"#L\d+", f"#L{line_no}", updated_url)
            else:
                updated_url = f"{updated_url}#L{line_no}"

        new_row = row.to_dict()
        #new_row["file_path"] = file_path
        new_row["line_number"] = line_no
        new_row["url"] = updated_url

        out_rows.append(new_row)

    out_df = pd.DataFrame(out_rows)
    out_df.to_excel(output_excel, index=False)
    print(f"✅ DONE — saved to {output_excel}")

import os
import re
import json
import requests
import pandas as pd
from difflib import SequenceMatcher


# ---------------------------------------------------------
# NORMALIZATION + SIMILARITY
# ---------------------------------------------------------

def clean_for_similarity(text: str) -> str:
    if not text:
        return ""
    text = text.strip().lower()
    text = re.sub(r"\s+", " ", text)
    return text

def similarity(a: str, b: str) -> float:
    return SequenceMatcher(None, a, b).ratio()


# ---------------------------------------------------------
# BEST MATCH IN RAW FILE
# ---------------------------------------------------------

def best_line_from_raw(raw_url: str, satd_text: str, threshold: float = 0.65):
    """Download the file via raw_url and find the best similarity match."""
    try:
        resp = requests.get(raw_url, timeout=10)
        if resp.status_code != 200:
            return None
        content = resp.text
    except Exception:
        return None

    satd_norm = clean_for_similarity(satd_text)

    best_ratio = 0
    best_line = None

    for i, line in enumerate(content.split("\n"), start=1):
        if not line.strip():
            continue

        norm = clean_for_similarity(line)
        if not norm:
            continue

        ratio = similarity(satd_norm, norm)
        if ratio > best_ratio:
            best_ratio = ratio
            best_line = i

    return best_line if best_ratio >= threshold else None


# ---------------------------------------------------------
# FALLBACK: BEST MATCH INSIDE PATCH
# ---------------------------------------------------------

def best_line_from_patch(patch: str, satd_text: str, threshold=0.65):
    """If raw_url missing, extract best line using patch similarity."""
    if not patch:
        return None

    satd_norm = clean_for_similarity(satd_text)

    hunk_line = None
    best_ratio = 0
    best_line = None

    for line in patch.split("\n"):

        # Detect hunk headers
        if line.startswith("@@"):
            m = re.search(r"\+(\d+)", line)
            if m:
                hunk_line = int(m.group(1))
            continue

        if hunk_line is None:
            continue

        clean_line = re.sub(r"^[+\- ]+", "", line)
        norm = clean_for_similarity(clean_line)
        if not norm:
            continue

        ratio = similarity(satd_norm, norm)

        if ratio > best_ratio:
            best_ratio = ratio
            best_line = hunk_line

        # increment for added/context lines
        if line.startswith("+") or line.startswith(" "):
            hunk_line += 1

    return best_line if best_ratio >= threshold else None


# ---------------------------------------------------------
# LOAD ALL COMMITS FROM JSON FILES
# ---------------------------------------------------------

def load_commits(json_dir: str):
    commit_map = {}

    for fname in os.listdir(json_dir):
        if not fname.endswith(".json"):
            continue

        path = os.path.join(json_dir, fname)
        try:
            data = json.load(open(path))
        except Exception:
            continue

        # JSON can be {file: [commits]} or just [commits]
        if isinstance(data, dict):
            for _, commits in data.items():
                if isinstance(commits, list):
                    for c in commits:
                        sha = c.get("sha")
                        if sha:
                            commit_map[sha] = c
        elif isinstance(data, list):
            for c in data:
                sha = c.get("sha")
                if sha:
                    commit_map[sha] = c

    print(f"Loaded {len(commit_map)} commits.")
    return commit_map


# ---------------------------------------------------------
# MAIN: EXCEL → EXCEL WITH CORRECT LINE NUMBERS
# ---------------------------------------------------------

def annotate_satd_from_json(
    input_excel: str,
    json_dir: str,
    output_excel: str,
    comment_col="comment",
    url_col="url",
    sha_col="sha"
):
    df = pd.read_excel(input_excel)
    commit_map = load_commits(json_dir)
    rows_out = []

    for _, row in df.iterrows():
        comment = str(row[comment_col])
        url = str(row[url_col])
        sha = str(row[sha_col])

        # default output
        file_path = None
        line_no = None

        # extract file path from blob URL (%2F → /)
        try:
            after_blob = url.split("/blob/", 1)[1]
            file_path = after_blob.split("/", 1)[1].split("#")[0].replace("%2F", "/")
        except:
            pass

        commit = commit_map.get(sha)

        if commit and "files" in commit:
            for f in commit["files"]:
                if f.get("filename") != file_path:
                    continue

                # 1) Try RAW FILE first
                raw_url = f.get("raw_url")
                if raw_url:
                    line_no = best_line_from_raw(raw_url, comment)
                    if line_no:
                        break

                # 2) Fallback to patch
                patch = f.get("patch")
                if patch:
                    line_no = best_line_from_patch(patch, comment)
                    if line_no:
                        break

        # Update URL with line number
        new_url = url
        if line_no:
            if "#L" in new_url:
                new_url = re.sub(r"#L\d+", f"#L{line_no}", new_url)
            else:
                new_url = f"{new_url}#L{line_no}"

        new_row = row.to_dict()
        new_row["file_path"] = file_path
        new_row["line_number"] = line_no
        new_row["url"] = new_url

        rows_out.append(new_row)

    out_df = pd.DataFrame(rows_out)
    out_df.to_excel(output_excel, index=False)
    print(f"✅ Saved to {output_excel}")


# ---------------------------------------------------------
# USAGE
# ---------------------------------------------------------



# ----------------------------------------------------------
# Example Usage
# ----------------------------------------------------------

if __name__ == "__main__":
    #annotate_satd_excel_with_line_numbers(
    #    input_excel="New_Introduced_sampled_satd_74.xlsx",
    #    output_excel="satd_with_line_numbers.xlsx"
    #)
   
    annotate_satd_from_json(
        input_excel="Introduced_satd_Human_Final.xlsx",
        json_dir="json",
        output_excel="Introduced_satd_Human_Final_with_line_numbers.xlsx"
    )
