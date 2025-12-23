import re
import json
import os
from collections import defaultdict
import pandas as pd


# ----------------------------------------
# Normalize SATD text
# ----------------------------------------
def normalize_comment(text):
    if not isinstance(text, str):
        return ""
    t = text.lower().strip()
    t = re.sub(r"[^a-z0-9]+", " ", t)
    return t.strip()


# ----------------------------------------
# Load all review comments from directory
# structured like:
#   { "PRID.json": [ { review_comment }, ... ] }
# ----------------------------------------
def load_review_comments(json_reviews_dir):
    pr_comments = defaultdict(list)

    for fname in os.listdir(json_reviews_dir):
        if not fname.endswith(".json"):
            continue

        with open(os.path.join(json_reviews_dir, fname), "r", encoding="utf-8") as f:
            data = json.load(f)

        # Case 1: file structure is {"PRID.json": [...] }
        if isinstance(data, dict):
            for _, comments in data.items():
                if isinstance(comments, list):
                    for c in comments:
                        pr_url = c.get("pull_request_url", "")
                        m = re.search(r"/pulls?/(\d+)", pr_url)
                        if m:
                            pr_comments[int(m.group(1))].append(c)

        # Case 2: file is directly a list
        elif isinstance(data, list):
            for c in data:
                pr_url = c.get("pull_request_url", "")
                m = re.search(r"/pulls?/(\d+)", pr_url)
                if m:
                    pr_comments[int(m.group(1))].append(c)

    return pr_comments


# ----------------------------------------
# Check whether a review comment is related
# to the SATD instance.
# ----------------------------------------
def is_comment_related_to_satd(comment_obj, satd_norm, satd_intro_line):
    body_norm = normalize_comment(comment_obj.get("body", ""))
    diff_hunk = comment_obj.get("diff_hunk", "")
    original_line = comment_obj.get("original_position")

    # Rule 1 — Same line
    if isinstance(original_line, int) and satd_intro_line == original_line:
        return True

    # Rule 2 — ±3 line region
    if isinstance(original_line, int) and satd_intro_line:
        if abs(original_line - satd_intro_line) <= 3:
            return True

    # Rule 3 — text similarity
    if satd_norm in body_norm:
        return True

    satd_tokens = set(satd_norm.split())
    body_tokens = set(body_norm.split())

    if satd_tokens and len(satd_tokens & body_tokens) / len(satd_tokens) >= 0.5:
        return True

    # Rule 4 — diff hunk contains the SATD region
    if f"-{satd_intro_line}" in diff_hunk or f"+{satd_intro_line}" in diff_hunk:
        return True

    return False


# ----------------------------------------------------
# MAIN FUNCTION: Extract Reviewer-Aware Metrics Only
# ----------------------------------------------------
def compute_reviewer_metrics_for_satd(
        satd_comment: str,
        satd_file_path: str,
        satd_intro_blob_url: str,
        satd_intro_line: int,
        json_reviews_dir: str
):
    """
    Returns reviewer-related SATD metrics ONLY:
    - Number of related review comments
    - Number of review threads
    - Number of change requests

    Input arguments:
    - satd_comment: raw SATD text
    - satd_file_path: file where SATD resides
    - satd_intro_blob_url: GitHub blob URL used to extract PR number
    - satd_intro_line: line where SATD appears (optional but improves accuracy)
    - json_reviews_dir: directory of review comments JSON files
    """

    # Normalize SATD
    satd_norm = normalize_comment(satd_comment)

    # Extract PR number from blob URL
    pr_match = re.search(r"/pull/(\d+)", satd_intro_blob_url)
    pr_number = int(pr_match.group(1)) if pr_match else None

    if pr_number is None:
        return {
            "review_comments_related": 0,
            "review_threads_related": 0,
            "review_change_requests": 0,
        }

    # Load all review comments
    review_map = load_review_comments(json_reviews_dir)

    if pr_number not in review_map:
        return {
            "review_comments_related": 0,
            "review_threads_related": 0,
            "review_change_requests": 0,
        }

    # ---------------------------------------------------
    # Compute metrics
    # ---------------------------------------------------
    related_comments = 0
    related_threads = set()
    change_requests = 0

    for com in review_map[pr_number]:

        # Comment must be on same file
        if com.get("path") != satd_file_path:
            continue

        # Determine if the comment is SATD-related
        if is_comment_related_to_satd(com, satd_norm, satd_intro_line):
            related_comments += 1

            # REAL thread ID from dataset
            thread_id = com.get("pull_request_review_id")
            if thread_id:
                related_threads.add(thread_id)

            # Comments requesting action
            body = (com.get("body") or "").lower()
            if any(k in body for k in ["fix", "change", "should", "why", "update", "remove"]):
                change_requests += 1

    return {
        "review_comments_related": related_comments,
        "review_threads_related": len(related_threads),
        "review_change_requests": change_requests,
    }

if __name__ == "__main__":
    metrics = compute_reviewer_metrics_for_satd(
    satd_comment="TODO: handle missing config",
    satd_file_path="src/api/config.py",
    satd_intro_blob_url="https://github.com/org/repo/pull/123/files#diff-abc",
    satd_intro_line=48,
    json_reviews_dir="reviews_json"
)

print(metrics)
