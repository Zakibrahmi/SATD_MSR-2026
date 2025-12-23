import os
import re
import json
import requests
import pandas as pd


# -------------------------------------------------------------
# Normalization
# -------------------------------------------------------------
def normalize_comment(text: str) -> str:
    if not text:
        return ""
    t = text.lower().strip()
    t = re.sub(r"[^a-z0-9]+", " ", t)
    return t.strip()


# -------------------------------------------------------------
# Convert raw_url → blob_url#L<line>
# -------------------------------------------------------------
def make_blob_url(raw_url: str, line_number=None):
    if not raw_url:
        return None

    blob = raw_url.replace("/raw/", "/blob/").replace("%2F", "/")

    if line_number:
        blob = f"{blob}#L{line_number}"

    return blob


# -------------------------------------------------------------
# Extract file path from blob URL
# -------------------------------------------------------------
def extract_file_path(url: str) -> str | None:
    try:
        after_blob = url.split("/blob/", 1)[1]
        file_part = after_blob.split("/", 1)[1].split("#")[0]
        return file_part.replace("%2F", "/")
    except:
        return None


# -------------------------------------------------------------
# Check if SATD exists anywhere in file
# -------------------------------------------------------------
def satd_in_file(file_text: str, satd_norm: str) -> bool:
    return satd_norm in normalize_comment(file_text)


# -------------------------------------------------------------
# Find SATD line number in file content
# -------------------------------------------------------------
def find_line_number_in_file(file_text: str, satd_norm: str):
    for i, line in enumerate(file_text.split("\n"), start=1):
        if satd_norm in normalize_comment(line):
            return i
    return None


# -------------------------------------------------------------
# Download file content from raw_url
# -------------------------------------------------------------
def download_file(raw_url: str):
    try:
        resp = requests.get(raw_url, timeout=10)
        if resp.status_code == 200:
            return resp.text
    except:
        pass
    return None


# -------------------------------------------------------------
# Load commit dataset
# -------------------------------------------------------------
def load_commits(json_dir: str):
    commit_map = {}
    commit_list = []

    for fname in os.listdir(json_dir):
        if fname.endswith(".json"):
            try:
                data = json.load(open(os.path.join(json_dir, fname)))
            except:
                continue

            if isinstance(data, list):
                for c in data:
                    sha = c.get("sha")
                    if sha:
                        commit_map[sha] = c
                        commit_list.append(c)

            elif isinstance(data, dict):
                for _, commits in data.items():
                    if isinstance(commits, list):
                        for c in commits:
                            sha = c.get("sha")
                            if sha:
                                commit_map[sha] = c
                                commit_list.append(c)

    print(f"Loaded {len(commit_list)} commits.")
    return commit_map, commit_list


# -------------------------------------------------------------
# Backward search for file version that still contains SATD
# -------------------------------------------------------------
def find_last_file_version(commit_list, current_index, file_path):
    for i in range(current_index - 1, -1, -1):
        c = commit_list[i]
        for f in c.get("files", []):
            if f.get("filename") == file_path and f.get("raw_url"):
                return f.get("raw_url"), c.get("sha")
    return None, None


# -------------------------------------------------------------
# MAIN PHASE 1 TRACKING ENGINE
# -------------------------------------------------------------
def track_satd_lifecycle(
    input_excel: str,
    json_dir: str,
    output_excel: str,
    comment_col="comment",
    url_col="url",
    sha_col="sha",
):

    df = pd.read_excel(input_excel)

    commit_map, commit_list = load_commits(json_dir)

    commit_list = sorted(
        commit_list,
        key=lambda c: c.get("commit", {}).get("author", {}).get("date", "")
    )

    results = []

    for _, row in df.iterrows():
        comment = str(row[comment_col])
        intro_sha = str(row[sha_col])
        url = str(row[url_col])

        file_path = extract_file_path(url)
        satd_norm = normalize_comment(comment)

        status = "introduced"
        fix_commit = None
        fix_date = None
        removed_line = None
        removed_blob_url = None

        if intro_sha not in commit_map:
            # Cannot track lifecycle
            row_out = row.to_dict()
            row_out.update({
                "file_path": file_path,
                "status": "intro_missing",
                "fix_commit": None,
                "fix_date": None,
                "removed_line": None,
                "removed_blob_url": None,
            })
            results.append(row_out)
            continue

        #Index of the commit that introduced the SATD in the commit_list
        intro_index = next(
            (i for i, c in enumerate(commit_list) if c.get("sha") == intro_sha),
            None
        )
        if intro_index is None:
            continue

        introduced = False

        # ---------------------------------------------------------
        # PROCESS FUTURE COMMITS
        # ---------------------------------------------------------
        for idx in range(intro_index, len(commit_list)):

            commit = commit_list[idx]
            sha = commit.get("sha")
            date = commit.get("commit", {}).get("author", {}).get("date")
            files = commit.get("files", [])

            # Check if file is deleted in this commit
            file_deleted = any(
                f.get("filename") == file_path and f.get("status") == "removed"
                for f in files
            )

            # File deletion IS removal
            if file_deleted:
                status = "removed"
                fix_commit = sha
                fix_date = date

                # Find last version for line number
                prev_raw, prev_sha = find_last_file_version(commit_list, idx, file_path)
                if prev_raw:
                    prev_text = download_file(prev_raw)
                    if prev_text:
                        removed_line = find_line_number_in_file(prev_text, satd_norm)
                        removed_blob_url = make_blob_url(prev_raw, removed_line)

                break

            # If commit doesn't touch file → skip
            file_obj = next((f for f in files if f.get("filename") == file_path), None)
            if not file_obj:
                continue  # FIX 2: skip commits not touching the file

            raw_url = file_obj.get("raw_url")
            if not raw_url:
                continue

            text = download_file(raw_url)
            if text is None:
                continue

            satd_present = satd_in_file(text, satd_norm)

            # First appearance after intro
            if not introduced:
                if satd_present:
                    introduced = True
                continue

            # --------------------------
            # SATD REMOVED
            # --------------------------
            if introduced and not satd_present:

                status = "removed"
                fix_commit = sha
                fix_date = date

                prev_raw, prev_sha = find_last_file_version(commit_list, idx, file_path)
                if prev_raw:
                    prev_text = download_file(prev_raw)
                    if prev_text:
                        removed_line = find_line_number_in_file(prev_text, satd_norm)
                        removed_blob_url = make_blob_url(prev_raw, removed_line)
                break

            # --------------------------
            # SATD MODIFIED
            # --------------------------
            if satd_present:
                if satd_norm not in normalize_comment(text):
                    status = "modified"
                    fix_commit = sha
                    fix_date = date
                    break

        # If still introduced → survived
        if status == "introduced":
            status = "survived"

        row_out = row.to_dict()
        row_out.update({
            "file_path": file_path,
            "status": status,
            "fix_commit": fix_commit,
            "fix_date": fix_date,
            "removed_line": removed_line,
            "removed_blob_url": removed_blob_url,
        })

        results.append(row_out)

    pd.DataFrame(results).to_excel(output_excel, index=False)
    print(f"\n✅ Phase-1 Complete → {output_excel}")




if __name__ == "__main__":
    track_satd_lifecycle(
        input_excel="Introduced_satd_Human_Final_lines.xlsx",
        json_dir="json",
        output_excel="satd_phase1_results_Human.xlsx"
    )
