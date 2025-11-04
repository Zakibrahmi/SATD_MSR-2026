import json
import os
import re
import os
import json
from glob import glob


# Data structure: repo -> { url, commits: [ {sha, author} ] }
repo_data = {}

# Extract owner/repo from commit URL
def extract_repo_from_url(url):
    # Example: https://github.com/halo-dev/halo/commit/xxx
    match = re.search(r"github\.com/([^/]+/[^/]+)/commit", url)
    return match.group(1) if match else None

# extarct repos for each agent (fron scope dataset)
def extract_repos_from_commits(path_input, target_folders):
    path_input = './scope/'
        #path_output = './dataset/comments/extracted_comments_urls.csv'

        #target_folders = ["Claude_Code", "Copilot", "Cursor", "Devin", "OpenAI_Codex"]
        #agent_authors = ["Claude", "Copilot", "Cursor", "Devin", "OpenAI", "Codex"]
    target_folders = target_folders = ["Claude_Code", "Copilot", "Cursor", "Devin", "OpenAI_Codex"]
    for folder in target_folders:
        folder_path = os.path.join(path_input, folder)
        original_file = f"{folder_path}/pr_commits.json"
    
        if not os.path.exists(original_file):
            continue

        file_path = f"pr_commit_{folder}.csv"
        #new_file_path = os.path.join(path_input, file_path)
    
        with open(original_file, "r", encoding="utf-8") as f:
            data = json.load(f)

        # JSON file contains a key name and list of commits
        # Example: { "3272405225.json": [ ... commits ... ] }
        for commit_list in data.values():
            print(f"Processing {len(commit_list)} commits...")
            for commit in commit_list:

                commit_url = commit.get("html_url")
                repo_name = extract_repo_from_url(commit_url)

                if not repo_name:
                    continue

                # Commit info
                sha = commit.get("sha")

                # Prefer GitHub login (real contributor), fallback to commit author name
                author = None
                if commit.get("author") and commit["author"].get("login"):
                    author = commit["author"]["login"]
                else:
                    author = commit["commit"]["author"]["name"]

                # Initialize if repo not seen before
                if repo_name not in repo_data:
                    repo_data[repo_name] = {
                        "url": f"https://github.com/{repo_name}",
                        "commits": []
                    }

                repo_data[repo_name]["commits"].append({
                    "sha": sha,
                    "author": author,
                    "commit_url": commit_url
                })
        # Save final dataset
        output_file = f"./repos_from_commits/repos_{folder}.json"
        with open(output_file, "w", encoding="utf-8") as out:
            json.dump(repo_data, out, indent=2)

        print(f"🎉 Done! Final dataset saved to {output_file}")


def is_agent_author(author, agent_keywords):
        """Return True if author string matches known AI agent signatures."""
        if not author:
            return False
        author = author.lower()
        return any(key in author for key in agent_keywords)
# merge all extracted repos

def merge_all_repos(input_folder="./repos_from_commits", output_file="./repos_from_commits/merged_repos.json"):
    """
    Scan repo JSON files and return only repositories with at least
    one commit authored by an AI agent. Save results as a JSON list.
    """

    # known agent identifiers (expandable)
    agent_keywords = {
        "copilot", "copilot-swe-agent", "github-copilot",
        "cursor", "cursor-ai", "cursorbot",
        "claude", "claude-code", "anthropic",
        "devin", "devin-ai",
        "openai", "openai-codex",
        "dependabot", "dependabot[bot]",
        "swe-agent", "autogen",
        "ai", "bot"
    }
  

    valid_repos = set()
    print(input_folder)
    for filepath in glob(os.path.join(input_folder, "*.json")):
        print(f"📂 Processing: {filepath}")
        
        with open(filepath, "r", encoding="utf-8") as f:
            data = json.load(f)

        # data format: { "owner/repo": {url, commits:[{sha,author,...}] } }
        for repo_name, info in data.items():
            commits = info.get("commits", [])
            
            # check if any commit was authored by AI agent
            if any(is_agent_author(commit.get("author"), agent_keywords=agent_keywords) for commit in commits):
                valid_repos.add(repo_name)

    
    # Convert set → sorted list (remove redundancy automatically)
    valid_repos = sorted(valid_repos)
    # save to JSON file
    with open(output_file, "w", encoding="utf-8") as out:
        json.dump(valid_repos, out, indent=2)

    print(f"\n✅ {len(valid_repos)} agent-authored repos saved to {output_file}")
    
    return valid_repos

import json
import pandas as pd

def build_final_agent_repo_csv(
    merged_file="./repos_from_commits/merged_repos.json",
    hf_parquet_file="hf://datasets/hao-li/AIDev/repository.parquet",
    available_repos_csv="available_repos.csv",
    output_csv="final_agent_repos.csv"
):
    """
    Build final CSV of agent-authored repos including metadata from HuggingFace parquet.
    Filters based on availability list.
    
    Output CSV columns: repo, language, stars
    """

    # --- Load merged AI repos list ---
    with open(merged_file, "r") as f:
        merged_repos = set(json.load(f))

    print(f"📦 Loaded {len(merged_repos)} agent-tagged repos")

    # --- Load parquet dataset from HuggingFace ---
    print(f"📥 Loading HF dataset: {hf_parquet_file}")
    df_parquet = pd.read_parquet(hf_parquet_file)

    # Standardize column name
    df_parquet.rename(columns={"full_name": "repo"}, inplace=True)

    # --- Load available repos CSV ---
    print(f"📑 Loading available repos: {available_repos_csv}")
    df_available = pd.read_csv(available_repos_csv)
    df_available.rename(columns={"name": "repo"}, inplace=True)

    # --- Filter Step 1: repo exists in merged list ---
    df = df_parquet[df_parquet["repo"].isin(merged_repos)]

    print(f"🔍 Found {len(df)} repos in HF dataset that match merged list")

    # --- Filter Step 2: repo exists in available_repos.csv ---
    df = df.merge(df_available[["repo"]], on="repo", how="inner")

    print(f"✅ {len(df)} repos are also in available_repos.csv")

    # --- Select final metadata ---
    df_final = df[["repo", "language", "stars"]].drop_duplicates()

    # --- Save output ---
    df_final.to_csv(output_csv, index=False)

    print(f"🎯 Final dataset saved → {output_csv}")
    print(f"📊 Total repos in output: {len(df_final)}")

    return df_final

def extract_top10_from_each_file_to_csv(
    json_file_list,
    repo_meta_csv="final_available_agent_repos.csv",
    output_csv="top10_all_files_flat.csv",
    top_k=10
):
    # AI agent identifiers
    agent_keywords = {
        "copilot", "copilot-swe-agent", "github-copilot",
        "cursor", "cursor-ai", "cursorbot",
        "claude", "claude-code", "anthropic",
        "devin", "devin-ai",
        "openai", "openai-codex",
        "dependabot", "dependabot[bot]",
        "swe-agent", "autogen",
        "ai", "bot"
    }

    def is_agent(author):
        """Return True if author/login contains agent keyword."""
        if not author:
            return False
        a = author.lower()
        return any(k in a for k in agent_keywords)

    # Load repo metadata
    df_meta = pd.read_csv(repo_meta_csv)

    # list for final flat table
    records = []

    for file in json_file_list:
        print(f"\n📂 Processing {file}")

        try:
            with open(file, "r", encoding="utf-8") as f:
                data = json.load(f)
        except Exception as e:
            print(f"❌ Cannot read {file}: {e}")
            continue

        repo_commit_counts = {}

        # Count AI-authored commits per repo in this JSON file
        for repo, info in data.items():
            commits = info.get("commits", [])
            ai_count = sum(is_agent(c.get("author")) for c in commits)
            if ai_count > 0:
                repo_commit_counts[repo] = ai_count

        if not repo_commit_counts:
            print("⚠️ No AI repos found in this file")
            continue

        repos = list(repo_commit_counts.keys())

        # Filter metadata for these repos
        df_sel = df_meta[df_meta["repo"].isin(repos)].copy()
        if df_sel.empty:
            print("⚠️ Metadata not found for repos")
            continue

        # Add commit counts
        df_sel["commits"] = df_sel["repo"].map(repo_commit_counts)

        # Sort by stars, take top-K
        df_top = df_sel.sort_values(by="stars", ascending=False).head(top_k)

        # Append to final list
        for _, row in df_top.iterrows():
            records.append({
                "repo": row["repo"],
                "stars": int(row["stars"]),
                "language": row["language"],
                "commits": int(row["commits"])
            })

        print(f"✅ Selected {len(df_top)} repos from {file}")

    # Convert to DataFrame and save as CSV
    df_out = pd.DataFrame(records)
    df_out.to_csv(output_csv, index=False)

    print(f"\n🎯 Final CSV saved → {output_csv}")
    print(f"📌 Total repos exported: {len(df_out)}")

    return df_out

if __name__ == "__main__":
    
    """"
    repos = merge_all_repos(
    input_folder="./repos_from_commits",
    output_file="./repos_from_commits/merged_repos.json"
    )

    print("\nFinal repos:", repos)
    """
    files = glob("./repos_from_commits/*.json")

    extract_top10_from_each_file_to_csv(
    json_file_list=files,
    output_csv="final_top5_repos.csv",
    top_k=5
   )


