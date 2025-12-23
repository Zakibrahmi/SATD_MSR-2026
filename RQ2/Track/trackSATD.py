import os
import re
import json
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
# Extract file path from blob URL
# -------------------------------------------------------------
def extract_file_path(url: str) -> str | None:
    try:
        after_blob = url.split("/blob/", 1)[1]
        file_part = after_blob.split("/", 1)[1].split("#")[0]
        return file_part.replace("%2F", "/")
    except Exception:
        return None


# -------------------------------------------------------------
# Detect SATD removed vs modified: NEW RULE
# -------------------------------------------------------------
def detect_satd_removed_or_modified(commit_obj, satd_norm):
    """
    Rule-based SATD lifecycle detection:
    - If SATD appears in '-' line AND the next non-header diff line is '+'
      → SATD is MODIFIED
    - If SATD appears in '-' without a following '+'
      → SATD is REMOVED
    """

    if "files" not in commit_obj:
        return False, False, False

    removed = False
    modified = False
    patch_complete = True

    for f in commit_obj["files"]:
        patch = f.get("patch")

        if patch is None:
            patch_complete = False
            continue

        lines = patch.split("\n")

        for i, line in enumerate(lines):

            if line.startswith("@@"):  # skip hunk headers
                continue

            pure = normalize_comment(re.sub(r"^[+\- ]+", "", line))

            # Found SATD in deleted line
            if line.startswith("-") and satd_norm in pure:

                # Look ahead for a '+' that follows in the same hunk
                for j in range(i + 1, len(lines)):
                    next_line = lines[j]

                    if next_line.startswith("@@"):
                        break  # next hunk, stop scanning

                    if next_line.startswith("+"):
                        modified = True
                        removed = False
                        break

                # If no '+' found → removed
                if not modified:
                    removed = True

    return removed, modified, patch_complete


# -------------------------------------------------------------
# Load ALL commits from JSON dataset
# -------------------------------------------------------------
def load_commits(json_dir: str):
    commit_map = {}
    commit_list = []  # also track order

    for fname in os.listdir(json_dir):
        if not fname.endswith(".json"):
            continue

        full_path = os.path.join(json_dir, fname)
        try:
            data = json.load(open(full_path))
        except Exception:
            continue

        if isinstance(data, dict):
            for _, commits in data.items():
                if isinstance(commits, list):
                    for c in commits:
                        sha = c.get("sha")
                        if sha:
                            commit_map[sha] = c
                            commit_list.append(c)

        elif isinstance(data, list):
            for c in data:
                sha = c.get("sha")
                if sha:
                    commit_map[sha] = c
                    commit_list.append(c)

    print(f"Loaded {len(commit_map)} commits total")
    return commit_map, commit_list


# -------------------------------------------------------------
# Main PHASE-1 lifecycle engine
# -------------------------------------------------------------
def track_satd_lifecycle(
    input_excel: str,
    json_dir: str,
    output_excel: str,
    comment_col: str = "comment",
    url_col: str = "url",
    sha_col: str = "sha",
):
    print("\n📘 Loading SATD Excel:", input_excel)
    df = pd.read_excel(input_excel)

    print("📦 Loading JSON commits...")
    commit_map, commit_list = load_commits(json_dir)

    # Sort commits chronologically if JSON contains dates
    # (optional but recommended)
    commit_list = sorted(
        commit_list,
        key=lambda c: c.get("commit", {}).get("author", {}).get("date", "")
    )

    results = []

    for idx, row in df.iterrows():
        comment = str(row[comment_col])
        intro_sha = str(row[sha_col])
        url = str(row[url_col])

        file_path = extract_file_path(url)
        satd_norm = normalize_comment(comment)

        status = "introduced"
        fix_commit = None
        patch_complete = True

        # Find intro commit index
        if intro_sha not in commit_map:
            row_out = row.to_dict()
            row_out.update({
                "file_path": file_path,
                "status": "intro_commit_missing",
                "fix_commit": None,
                "patch_complete": False,
            })
            results.append(row_out)
            continue

        intro_commit = commit_map[intro_sha]

        # Scan forward from intro commit to detect modification/removal
        seen_intro = False

        for commit in commit_list:
            if commit.get("sha") == intro_sha:
                seen_intro = True
                continue

            if not seen_intro:
                continue  # not reached intro yet

            # Only commits touching the same file
            touched_files = {f.get("filename") for f in commit.get("files", [])}

            if file_path not in touched_files:
                continue

            removed, modified, pc = detect_satd_removed_or_modified(commit, satd_norm)

            patch_complete = patch_complete and pc

            if modified:
                status = "modified"
                fix_commit = commit.get("sha")
                break

            if removed:
                status = "removed"
                fix_commit = commit.get("sha")
                break

        # If we reach the end with no mod/remove → SATD survived
        if status == "introduced":
            status = "survived"

        row_out = row.to_dict()
        row_out.update({
            "file_path": file_path,
            "status": status,
            "fix_commit": fix_commit,
            "patch_complete": patch_complete,
        })

        results.append(row_out)

    out_df = pd.DataFrame(results)
    out_df.to_excel(output_excel, index=False)

    print(f"\n✅ PHASE-1 complete! Output written to: {output_excel}")


# -------------------------------------------------------------
# Example Usage
# -------------------------------------------------------------
if __name__ == "__main__":
    track_satd_lifecycle(
        input_excel="test.xlsx",
        json_dir="json",
        output_excel="satd_lifecycle_phase1.xlsx"
    )
