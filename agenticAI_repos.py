import requests
import csv
import time
import datetime

# ============================================================
# CONFIGURATION
# ============================================================

GITHUB_TOKEN = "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"

MIN_STARS = 100              # minimum stars
MAX_RESULTS = 1000            # total repos to collect
SLEEP_TIME = 2               # polite delay
MONTHS_ACTIVE = 6            # activity threshold

headers = {
    "Authorization": f"Bearer {GITHUB_TOKEN}",
    "Accept": "application/vnd.github.v3+json"
}

session = requests.Session()
session.headers.update(headers)

framework_batches = [

    # 🔥 Major Agent Frameworks (Core of Phase 1)
    ["crewai", "crew ai", "crew-ai"],
    ["langchain", "lang chain"],
    ["autogen", "auto gen", "autogenstudio"],
    ["semantic-kernel", "semantic kernel", "ms semantic kernel"],
    ["llamaindex", "llama index"],
    ["google adk", "ai agent toolkit", "google ai agent toolkit"],
    ["metagpt"],
    ["babyagi"],
    ["adalflow"],
    ["lightrag"],
    ["voyager"],
    ["agenta"],

    # 🧠 LLM Agent Development (generic but important)
    ["llm agent", "llm agents", "llm-based agent"],
    ["llm application", "llm app"],
    ["agentic ai", "ai agent framework"]
]

# Exclue framewrok official repos
excluded_repos = {
    "langchain-ai/langchain",
    "crewAI/crewai",
    "microsoft/semantic-kernel",
    "AutogenAI/autogen",
    "llamaindex/llamaindex",
    "meta-llama/llama",
    "google-deepmind/magenta",
    "google/adk-python",
    "agno-agi/agno"    
}

def get_creation_date(repo):
    """
    Extract and return the project creation date (UTC) from the repo info.
    """
    return repo.get("created_at", "")

def get_contributor_count(owner, repo):
    """
    Return the total number of contributors for the repository.
    Uses GitHub's pagination to detect the total count efficiently.
    """
    url = f"https://api.github.com/repos/{owner}/{repo}/contributors?per_page=1&anon=1"
    r = session.get(url)

    if r.status_code != 200:
        return 0

    # If the "Link" header exists, extract the last page number
    if "Link" in r.headers:
        for link in r.headers["Link"].split(","):
            if 'rel="last"' in link:
                try:
                    last_page = int(link.split("&page=")[1].split(">")[0])
                    return last_page
                except:
                    pass

    # Fallback when only 1 contributor exists or Link missing
    data = r.json()
    return len(data)

# ============================================================
# STEP 1 — Build Search Query
# ============================================================

def build_query(keywords):
    terms = " OR ".join(f'"{k}"' for k in keywords)
    return f"({terms}) in:file,readme topic:ai"

# ============================================================
# STEP 2 — Search Repositories
# ============================================================

def search_repos(query, page=1):
    url = (
        f"https://api.github.com/search/repositories"
        f"?q={query}&sort=stars&order=desc&per_page=50&page={page}"
    )

    r = session.get(url)
    if r.status_code == 403 and "X-RateLimit-Reset" in r.headers:
        reset_time = int(r.headers["X-RateLimit-Reset"])
        wait_time = max(reset_time - int(time.time()), 0) + 5
        print(f"⏳ Rate limited. Waiting {wait_time}s...")
        time.sleep(wait_time)
        return search_repos(query, page)

    if r.status_code == 422:
        print(f"⚠ Query too complex, skipping: {query}")
        return {"items": []}

    r.raise_for_status()
    return r.json()

# ============================================================
# STEP 3 — Get Commit Count (Approx.)
# ============================================================

def get_commit_count(owner, repo):
    url = f"https://api.github.com/repos/{owner}/{repo}/commits?per_page=1"
    r = session.get(url)

    if "Link" in r.headers:
        for link in r.headers["Link"].split(","):
            if 'rel="last"' in link:
                try:
                    return int(link.split("&page=")[1].split(">")[0])
                except:
                    pass

    return len(r.json())

# ============================================================
# STEP 4 — Determine if Repo Active (Main branch)
# ============================================================

def is_active(repo):
    """
    Returns True if the default branch was updated within last N months.
    """
    default_branch = repo.get("default_branch", "main")
    owner = repo["owner"]["login"]
    name = repo["name"]

    # Fetch branch info
    branch_url = f"https://api.github.com/repos/{owner}/{name}/branches/{default_branch}"
    r = session.get(branch_url)

    if r.status_code != 200:
        return False

    branch_info = r.json()
    commit = branch_info.get("commit", {})
    commit_sha = commit.get("sha")
    if not commit_sha:
        return False

    commit_url = f"https://api.github.com/repos/{owner}/{name}/commits/{commit_sha}"
    commit_info = session.get(commit_url).json()

    try:
        commit_date = commit_info["commit"]["committer"]["date"]
    except:
        return False

    commit_dt = datetime.datetime.strptime(commit_date, "%Y-%m-%dT%H:%M:%SZ")
    age_threshold = datetime.datetime.utcnow() - datetime.timedelta(days=30 * MONTHS_ACTIVE)

    return commit_dt >= age_threshold

# ============================================================
# STEP 5 — Collect Repo Metadata
# ============================================================

def collect_repo_metadata(repo):
    owner = repo["owner"]["login"]
    name = repo["name"]

    return {
        "name": repo["full_name"],
        "language": repo.get("language"),
        "stars": repo["stargazers_count"],
        "commits": get_commit_count(owner, name),
        "contributors": get_contributor_count(owner, name),  
        "url": repo["html_url"],
        "description": repo.get("description", ""),
        "created_at": repo.get("created_at", ""),
        "last_update": repo["updated_at"]
    }


# ============================================================
# STEP 6 — Run the Entire Pipeline
# ============================================================

def run_pipeline():
    results = []
    total = 0

    print("\n🔍 Searching for Agentic-AI based projects...\n")

    for batch in framework_batches:
        query = build_query(batch)
        print(f"\n📦 Batch: {batch}")
        print(f"   → Query: {query}")

        page = 1
        while True:
            data = search_repos(query, page)
            items = data.get("items", [])

            if not items:
                break

            for repo in items:
                if total >= MAX_RESULTS:
                    break

                full_name = repo["full_name"].lower()
                stars = repo["stargazers_count"]

                # Skip excluded + low stars
                if full_name in excluded_repos or stars < MIN_STARS:
                    continue

                # Check activity
                if not is_active(repo):
                    print(f"⛔ Skipping inactive repo: {full_name}")
                    continue

                info = collect_repo_metadata(repo)
                results.append(info)

                total += 1
                print(f"✅ {total}. {repo['full_name']} ({stars}⭐)")

                time.sleep(1)

            if total >= MAX_RESULTS or len(items) < 50:
                break

            page += 1
            time.sleep(SLEEP_TIME)

        if total >= MAX_RESULTS:
            break

    return results

# ============================================================
# STEP 7 — Save Output
# ============================================================

def save_results(results, filename="agentic_ai_projects_active.csv"):

    fieldnames = [
    "name", "language", "stars", "commits",
    "contributors", "url", "description",
    "created_at", "last_update"
    ]


    with open(filename, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(results)

    print(f"\n🎉 Saved {len(results)} active repositories to {filename}")

# ============================================================
# EXECUTE
# ============================================================

if __name__ == "__main__":
    repos = run_pipeline()
    save_results(repos)
