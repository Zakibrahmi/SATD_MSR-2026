import pandas as pd
import os
import json
from datetime import datetime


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

    commit_map = load_commits(json_dir)

    results = []

    for _, row in df2.iterrows():
        intro_sha = row["sha"]
        fix_sha = row["fix_commit"]
        file_path = row["file_path"]
        blod_link_intro= row["url"]

        if pd.isna(fix_sha) or fix_sha not in commit_map:
            continue

        intro_commit = commit_map.get(intro_sha)
        fix_commit = commit_map.get(fix_sha)

        if not intro_commit or not fix_commit:
            continue

        intro_date = parse_date(intro_commit["commit"]["author"]["date"])
        fix_date = parse_date(fix_commit["commit"]["author"]["date"])

        # --- PHASE 2.1: TIME TO RESOLUTION ---
        ttr_hours = (fix_date - intro_date).total_seconds() / 3600.0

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
             "url": blod_link_intro, 
            "intro_sha": intro_sha,
            "fix_sha": fix_sha,
            "file_path": file_path,
            "status": row["status"],
            "intro_date": intro_date,
            "fix_date": fix_date,
            "time_to_resolution_hours": ttr_hours,
            "files_changed_fix_commit": files_changed,
            "loc_added_fix_commit": loc_added,
            "loc_deleted_fix_commit": loc_deleted,
            "commits_touching_file_until_fix": commits_to_fix,
            "author":row["author"],
        })

    out = pd.DataFrame(results)
    
    final_df = remove_timezone_from_dates(out)
    final_df.to_excel(output_excel, index=False)

    print(f"Phase 2 complete → {output_excel}")

def remove_timezone_from_dates(df):
    for col in df.columns:
        if df[col].dtype == object:
            try:
                df[col] = pd.to_datetime(
                    df[col],
                    format="%Y-%m-%dT%H:%M:%SZ",
                    utc=True
                ).dt.tz_localize(None)
            except Exception:
                # Column is not a datetime → leave unchanged
                pass

        elif pd.api.types.is_datetime64_any_dtype(df[col]):
            df[col] = df[col].dt.tz_localize(None)

    return df


if __name__ == "__main__":
    phase2_remediation_effort(
        phase1_excel="Introduced_satd_Human_Final_lines.xlsx",
        json_dir="json",
        output_excel="satd_phase2_effort_Human.xlsx"
    )