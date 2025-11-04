import csv
import requests

input_file = "repositories.csv"         # your input CSV
output_file = "available_repos.csv"  # output CSV with only existing repos

def repo_exists(repo_name):
    """Check if repo exists via HTTP (no GitHub API token needed)"""
    url = f"https://github.com/{repo_name}"
    try:
        r = requests.get(url, timeout=5)
        return r.status_code == 200
    except Exception as e:
        print(f"Error checking {repo_name}: {e}")
        return False

available = []

# Read input CSV
with open(input_file, newline='', encoding="utf-8") as infile:
    reader = csv.DictReader(infile)
    for row in reader:
        repo = row["name"].strip()
        lang = row["language"].strip()
        
        print(f"Checking: {repo} ...")
        if repo_exists(repo):
            print(f"✅ Exists: {repo}")
            available.append({"name": repo, "language": lang})
        else:
            print(f"❌ Not available: {repo}")

# Write output CSV
with open(output_file, "w", newline='', encoding="utf-8") as outfile:
    writer = csv.DictWriter(outfile, fieldnames=["name", "language"])
    writer.writeheader()
    writer.writerows(available)

print(f"\n✅ Done! Available repos saved to: {output_file}")
