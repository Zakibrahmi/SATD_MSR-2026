import pandas as pd
import os
import json
from datetime import datetime


def load_commit_jsons(json_dir):
    """Load all commit JSON files into a dict {sha → commit_object}."""
    commit_map = {}
    for filename in os.listdir(json_dir):
        if not filename.endswith(".json"):
            continue
        path = os.path.join(json_dir, filename)
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)

        # file may contain a list or a dict
        if isinstance(data, list):
            for c in data:
                commit_map[c["sha"]] = c
        elif isinstance(data, dict):
            commit_map[data["sha"]] = data

    return commit_map


def parse_date(d):
    return datetime.fromisoformat(d.replace("Z", "+00:00"))


def phase2_remediation_effort(
        phase1_excel="satd_phase1_results.xlsx",
        json_dir="json_commits",
        output_excel="satd_phase2_effort.xlsx"
):
    df = pd.read_excel(phase1_excel)

    # consider SATD that were removed or modified
    df2 = df[df["status"].isin(["removed", "modified"])].copy()

    commit_map = load_commit_jsons(json_dir)

    results = []

    for _, row in df2.iterrows():
        intro_sha = row["sha"]
        fix_sha = row["fix_commit"]
        file_path = row["file_path"]

        if pd.isna(fix_sha) or fix_sha not in commit_map:
            continue

        intro_commit = commit_map.get(intro_sha)
        fix_commit = commit_map.get(fix_sha)

        if not intro_commit or not fix_commit:
            continue

        intro_date = parse_date(intro_commit["commit"]["author"]["date"])
        fix_date = parse_date(fix_commit["commit"]["author"]["date"])

        # --- PHASE 2.1: TIME TO RESOLUTION ---
        ttr_days = (fix_date - intro_date).days

        # --- PHASE 2.2: FILES CHANGED + LOC MODIFIED (fix commit only) ---
        files_changed = len(fix_commit.get("files", []))
        loc_added = fix_commit.get("stats", {}).get("additions", 0)
        loc_deleted = fix_commit.get("stats", {}).get("deletions", 0)

        # --- PHASE 2.3: Number of commits that touched the file before fix ---
        commits_to_fix = 0
        for sha, c in commit_map.items():
            c_date = parse_date(c["commit"]["author"]["date"])
            if intro_date < c_date <= fix_date:
                for f in c.get("files", []):
                    if f.get("filename") == file_path:
                        commits_to_fix += 1
                        break

        results.append({
            "comment": row["comment"],
            "intro_sha": intro_sha,
            "fix_sha": fix_sha,
            "file_path": file_path,
            "status": row["status"],
            "intro_date": intro_date,
            "fix_date": fix_date,
            "time_to_resolution_days": ttr_days,
            "files_changed_fix_commit": files_changed,
            "loc_added_fix_commit": loc_added,
            "loc_deleted_fix_commit": loc_deleted,
            "commits_touching_file_until_fix": commits_to_fix,
        })

    out = pd.DataFrame(results)
    out.to_excel(output_excel, index=False)
    print(f"Phase 2 complete → {output_excel}")

if __name__ == "__main__":
    phase2_remediation_effort(
        phase1_excel="satd_Track_Agent.xlsx",
        json_dir="json",
        output_excel="satd_phase2_effort.xlsx"
    )