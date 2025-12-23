import urllib.parse
from pydriller import Repository
from difflib import SequenceMatcher
import re

def parse_blob_url(blob_url):
    """
    Extract repo URL, commit hash, and file path from a GitHub blob link.
    """
    parts = blob_url.split("/blob/")
    repo_part = parts[0]                      # https://github.com/org/repo
    repo_url = repo_part + ".git"

    commit_hash, file_path_encoded = parts[1].split("/", 1)
    file_path = urllib.parse.unquote(file_path_encoded)

    return repo_url, commit_hash, file_path


def detect_comment_origin_from_blob(blob_url, comment_text, similarity_threshold=0.85):
    """
    Determine whether a comment from a blob link is NEW, MODIFIED, or EXISTING.
    """

    repo_url, commit_hash, file_path = parse_blob_url(blob_url)

    print("\nParsed:")
    print("Repo:", repo_url)
    print("Commit:", commit_hash)
    print("File:", file_path)
    print("Comment Text:", comment_text)

    found_exact = False
    found_similar = False
    best_match = None
    best_score = 0

    # Traverse all earlier commits that touched this file
    for commit in Repository(repo_url, filepath=file_path, to_commit=commit_hash).traverse_commits():

        for m in commit.modified_files:
            if m.new_path != file_path:
                continue

            before = m.source_code_before
            if before is None:
                continue

            # EXACT match
            if comment_text.strip() in before:
                return "EXISTING_COMMENT", commit.hash

            # FUZZY match: detect modified comments
            for line in before.splitlines():
                score = SequenceMatcher(None, line.strip(), comment_text.strip()).ratio()
                if score > best_score:
                    best_score = score
                    best_match = line

                if score >= similarity_threshold:
                    return "MODIFIED_COMMENT", {
                        "previous_comment": line,
                        "previous_commit": commit.hash,
                        "similarity": score
                    }

    # If nothing found in the entire history:
    return "NEW_COMMENT", None
if __name__ == "__main__":

    blob = "https://github.com/microsoft/FluidFramework/blob/5434235ecf4b6f9c042223f4ffe3551aab7ccb25/common%2Fbuild%2Feslint-config-fluid%2Fscripts%2Fprint-v9-configs.js"
    comment = "* Script to print ESLint v9 configurations"

    result = detect_comment_origin_from_blob(blob, comment)
    print(result)
