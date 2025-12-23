import os
import json
import re
import pandas as pd
import requests
from collections import deque
from collections import defaultdict


# ---------------------------------------------------------
# UTILITIES
# ---------------------------------------------------------

def normalize_comment(c):
    """Normalize comment string for comparison."""
    if not isinstance(c, str):
        return ""
    c = c.lower().strip()
    c = re.sub(r'\s+', ' ', c)
    return c


def extract_file_path(blob_url):
    """
    GitHub blob URLs often contain %2F. We decode them but keep the path string.
    Example:
        https://github.com/org/repo/blob/sha/path/to/file.py
    """
    if "%2F" in blob_url:
        blob_url = blob_url.replace("%2F", "/")
    parts = blob_url.split("/blob/")
    if len(parts) != 2:
        return None
    return parts[1].split("/", 1)[1]


def download_file(raw_url):
    """Download raw file content from GitHub."""
    try:
        r = requests.get(raw_url, timeout=10)
        if r.status_code == 200:
            return r.text
    except:
        pass
    return None


def satd_in_file(text, satd_norm):
    """Check whether normalized SATD text appears in the file."""
    return satd_norm in normalize_comment(text)


def find_line_number_in_file(text, satd_norm):
    """
    Return the FIRST line number where SATD text appears.
    """
    lines = text.split("\n")
    for i, line in enumerate(lines, start=1):
        if satd_norm in normalize_comment(line):
            return i
    return None


def make_blob_url(raw_url, line_number):
    """
    Convert raw_url → blob URL with line anchor.
    """
    if raw_url is None:
        return None
    blob_url = raw_url.replace("/raw/", "/blob/")
    if line_number:
        blob_url += f"#L{line_number}"
    return blob_url


# ---------------------------------------------------------
# LOAD COMMITS FROM MULTIPLE JSON FILES
# ---------------------------------------------------------

def load_commit_list(json_dir):
    """
    Load all commit objects from all JSON files in the dataset.
    Each file contains a list of commits.
    """
    commits = []
    for f in os.listdir(json_dir):
        if not f.endswith(".json"):
            continue
        path = os.path.join(json_dir, f)
        try:
            data = json.load(open(path, "r", encoding="utf-8"))
            for item in data:
                commits.append(item)
        except:
            continue
    return commits


# ---------------------------------------------------------
# BUILD COMMIT GRAPH
# ---------------------------------------------------------

def load_commits(json_dir):
    commit_map = {}
    parent_map = defaultdict(list)

    for fname in os.listdir(json_dir):
        if not fname.endswith(".json"):
            continue

        full_path = os.path.join(json_dir, fname)
        data = json.load(open(full_path, "r"))

        # Case A: {"xxxxx.json": [ ... commits ... ]}
        if isinstance(data, dict) and len(data) == 1:
            # Extract the only value = list of commits
            key = next(iter(data))
            commits = data[key]

        # Case B: direct list of commits
        elif isinstance(data, list):
            commits = data

        else:
            continue

        # Now commits is guaranteed to be a list of commit objects
        for commit in commits:
            sha = commit.get("sha")
            if not sha:
                continue

            commit_map[sha] = commit

            for p in commit.get("parents", []):
                if p.get("sha"):
                    parent_map[sha].append(p["sha"])

    return commit_map, parent_map



# ---------------------------------------------------------
# GET ALL DESCENDANTS OF intro_sha
# ---------------------------------------------------------

def get_descendants(intro_sha, children):
    """
    BFS over commit graph to get ONLY descendants of intro_sha.
    """
    visited = set()
    queue = deque([intro_sha])
    path = []

    while queue:
        sha = queue.popleft()
        if sha in visited:
            continue
        visited.add(sha)
        path.append(sha)

        for child in children.get(sha, []):
            if child not in visited:
                queue.append(child)

    return path


# ---------------------------------------------------------
# FIND LAST VERSION OF FILE BEFORE fix_commit
# ---------------------------------------------------------

def find_last_file_version(commit_map, ancestors, file_path):
    """
    Among commits visited BEFORE fix, find the last version of the file.
    ancestors = list of commit shas BEFORE the fix commit on the path.
    """
    for sha in reversed(ancestors):
        commit = commit_map.get(sha)
        if not commit:
            continue
        for f in commit.get("files", []):
            if f.get("filename") == file_path and f.get("raw_url"):
                return f["raw_url"], sha
    return None, None


# ---------------------------------------------------------
# MAIN PHASE 1 (BRANCH-AWARE)
# ---------------------------------------------------------

def track_satd_lifecycle_branch(
    input_excel,
    json_dir,
    output_excel,
    comment_col="comment",
    url_col="url",
    sha_col="sha"
):

    print("\n🔍 Loading commits...")
    #commit_list = load_commit_list(json_dir)
    commit_map, children = load_commits(json_dir)

    df = pd.read_excel(input_excel)
    results = []

    print("🚀 Starting Branch-Aware SATD Tracking...")

    for _, row in df.iterrows():
        satd_raw = str(row[comment_col])
        satd_norm = normalize_comment(satd_raw)

        intro_sha = str(row[sha_col])
        blob_url = str(row[url_col])
        file_path = extract_file_path(blob_url)

        if intro_sha not in commit_map:
            # Cannot detect lifecycle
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

        # Descendant commits only
        descendants = get_descendants(intro_sha, children)

        introduced_seen = False
        status = "survived"
        fix_sha = None
        fix_date = None
        removed_line = None
        removed_blob_url = None

        ancestors_before_fix = []

        # ---------------------------------------------
        # PROCESS COMMITS IN DESCENDANT PATH
        # ---------------------------------------------
        for sha in descendants:
            commit = commit_map.get(sha)
            if not commit:
                continue

            commit_date = commit["commit"]["author"]["date"]
            files = commit.get("files", [])

            # 1. FILE DELETED → removed
            file_deleted = any(
                f.get("filename") == file_path and f.get("status") == "removed"
                for f in files
            )

            if file_deleted:
                status = "removed"
                fix_sha = sha
                fix_date = commit_date

                prev_raw, _ = find_last_file_version(commit_map, ancestors_before_fix, file_path)
                if prev_raw:
                    prev_text = download_file(prev_raw)
                    if prev_text:
                        removed_line = find_line_number_in_file(prev_text, satd_norm)
                        removed_blob_url = make_blob_url(prev_raw, removed_line)
                break

            # 2. If file not touched → skip
            file_obj = next((f for f in files if f.get("filename") == file_path), None)
            if not file_obj:
                ancestors_before_fix.append(sha)
                continue

            raw_url = file_obj.get("raw_url")
            if not raw_url:
                ancestors_before_fix.append(sha)
                continue

            text = download_file(raw_url)
            if text is None:
                ancestors_before_fix.append(sha)
                continue

            present = satd_in_file(text, satd_norm)

            # First re-detection
            if not introduced_seen:
                if present:
                    introduced_seen = True
                ancestors_before_fix.append(sha)
                continue

            # 3. REMOVED
            if introduced_seen and not present:
                status = "removed"
                fix_sha = sha
                fix_date = commit_date

                prev_raw, _ = find_last_file_version(commit_map, ancestors_before_fix, file_path)
                if prev_raw:
                    prev_text = download_file(prev_raw)
                    if prev_text:
                        removed_line = find_line_number_in_file(prev_text, satd_norm)
                        removed_blob_url = make_blob_url(prev_raw, removed_line)
                break

            # 4. MODIFIED
            if present and satd_norm not in normalize_comment(text):
                status = "modified"
                fix_sha = sha
                fix_date = commit_date
                break

            ancestors_before_fix.append(sha)

        # ---------------------------------------------
        # WRITE RESULT
        # ---------------------------------------------
        row_out = row.to_dict()
        row_out.update({
            "file_path": file_path,
            "status": status,
            "fix_commit": fix_sha,
            "fix_date": fix_date,
            "removed_line": removed_line,
            "removed_blob_url": removed_blob_url,
        })
        results.append(row_out)

    # Save output
    pd.DataFrame(results).to_excel(output_excel, index=False)
    print(f"\n✅ Branch-Aware Phase-1 Complete → {output_excel}")


# ---------------------------------------------------------
# RUN EXAMPLE
# ---------------------------------------------------------
if __name__ == "__main__":
    track_satd_lifecycle_branch(
        input_excel="New_Introduced_satd_with_line_numbers.xlsx",
        json_dir="json",
        output_excel="satd_phase1_branch.xlsx"
    )
