
import pandas as pd
import json, os

from comments_extract.build_comments import BuildCommentExtractor
from comments_extract.CommentExtractor import CommentExtractor
from utils.utils import *
import logging as log

from comment_parser import comment_parser
import time
from typing import List
from comments_extract.build_comments import BuildCommentExtractor
from comments_extract.CommentExtractor import CommentExtractor
from git import Repo
from Extractor import CommitAnalyzer



# List of extensions that CANNOT contain SATD
invalid_extensions = {
    # Images
    ".png", ".jpg", ".jpeg", ".gif", ".bmp", ".tiff", ".webp", ".svg", ".ico",

    # Binary docs / office
    ".pdf", ".doc", ".docx", ".xls", ".xlsx", ".ppt", ".pptx",

    # Archives & compressed files
    ".zip", ".7z", ".rar", ".tar", ".gz", ".bz2", ".xz",

    # Audio/Video/Media
    ".mp3", ".wav", ".aac", ".flac", ".ogg",
    ".mp4", ".avi", ".mov", ".mkv", ".webm",

    # Executables / Compiled code
    ".exe", ".dll", ".so", ".dylib", ".class", ".jar", ".wasm",
    ".apk", ".ipa",

    # Binary data & system
    ".bin", ".dat", ".db", ".sqlite", ".pack", ".iso",

    # Fonts
    ".woff", ".woff2", ".eot", ".ttf", ".otf",

    # Design files
    ".psd", ".ai", ".sketch",

    # Misc binary or generated
    ".pyc", ".o", ".obj",
}

# Directories to skip
INVALID_DIRS = {
    "node_modules", "vendor", "dist", "build", "out",
    "target", "bin", ".git", ".idea", ".vscode",
    "__pycache__"
}


def filter_patch_code(diff_text):
    """
    Reconstruct the resulting source code from a git diff by:
      - Removing deleted lines ('-')
      - Keeping context lines
      - Keeping added lines (strip the leading '+')
    Preserve formatting and indentation.
    """
    output_lines = []
    diff_lines = diff_text.splitlines()

    for line in diff_lines:

        # Skip diff metadata lines
        if (line.startswith("+++ ") or line.startswith("--- ") or
            line.startswith("diff ") or line.startswith("index ") or
            line.startswith("@@")):
            continue

        # Skip deleted lines only
        if line.startswith("-"):
            continue

        # Added lines → keep but remove +
        if line.startswith("+"):
            output_lines.append(line[1:])  # Keep original spacing
            continue

        # Context lines → keep as-is
        output_lines.append(line)

    # Join lines as original formatted source
    return "\n".join(output_lines)


def is_valid_file(filename: str):
    # If filename ends with any invalid extension → skip it
    lower = filename.lower()
    return not any(lower.endswith(ext) for ext in invalid_extensions)


def extract_added_only_no_modified(patch: str) -> List[str]:
    """
    Extract ONLY truly added lines (+), excluding modified lines.
    A modified line is detected when a '-' (deleted) line is immediately
    followed by a '+' (added) line.
    """
    lines = patch.split("\n")
    added_only = []
    
    for i, line in enumerate(lines):
        if line.startswith("+") and not line.startswith("+++"):
            
            # Check if previous non-metadata line is a deletion (modified case)
            j = i - 1
            while j >= 0 and lines[j].startswith(("diff ", "index ", "@@", "---", "+++")):
                j -= 1

            if j >= 0 and lines[j].startswith("-"):
                # This is a modified line → SKIP
                continue

            # Otherwise this is a pure added line
            added_only.append(line[1:])  # remove leading '+'

    return added_only

def extract_comment(path: str, path_output: str, authors=None):

    with open(path, 'r', encoding='utf-8') as f:
        data = json.load(f)

    extracted_data = []

    # ----------------------------------------------------
    # Iterate over all tracked filenames and their commits
    # ----------------------------------------------------
    for filename, commits in data.items():

        for commit in commits:

            author_name = commit['commit']['author']['name']
            author_email = commit['commit']['author']['email']

            # Skip non-AI authors if needed
            #if not is_ai_author(author_name, author_email):
            #    continue
            # Skip AI authors if needed
            if is_ai_author(author_name, author_email):
                continue

            extracted_files = []

            # Check if the commit contains files
            if 'files' in commit and commit['files']:

                for file_info in commit['files']:

                    fname = file_info.get('filename', '').lower()

                    # Skip non-code files
                    if not is_valid_file(fname):
                        continue

                    extracted_files.append({
                        'filename': file_info['filename'],
                        'patch': file_info.get('patch', "") or "",
                        'blob_url': file_info['blob_url'],
                        'raw_url': file_info['raw_url'],
                    })

            extracted_data.append({
                'sha': commit['sha'],
                'author': author_name,
                'html_url': commit['html_url'],
                'message': commit['commit']['message'],
                'coauthors': get_coauthors(commit['commit']['message']),
                'files': extracted_files,
                "date": commit['commit']['committer']['date'],
            })

    # =====================================================
    #  PHASE 2 — Extract ONLY INTRODUCED COMMENTS
    # =====================================================
    extractor = CommentExtractor()
    introduced_comments = []

    for com in extracted_data:
        for file in com['files']:

            file_name = file['filename']
            patch = file['patch']

            # Extract comments only from ADDED LINES
           # Extract ONLY pure added lines (NO MODIFIED LINES)
            added_lines_only = extract_added_only_no_modified(patch)
            added_text = "\n".join(added_lines_only)

            # Extract comment text from added lines only
            raw_comments = extractor.extract_comments_form_anyFile(
                file_name,
                filter_patch_code(added_text)
            )

            # Build output structure
            for comment in raw_comments:
                introduced_comments.append({
                    "comment": comment['comment'],
                    "url": file['blob_url'],
                    "sha": com['sha'],
                    "author": com['author'],
                    "coauthors": com['coauthors'],
                    "date": com.get('date', None),
                    "start_line":comment.get('start_line', None)
                })

    # =====================================================
    # Save results to CSV
    # =====================================================
    df = pd.DataFrame(introduced_comments)
    df.to_csv(path_output, index=False, encoding='utf-8')

    print(f"CSV file created with {len(df)} introduced SATD comments.")

if __name__ == "__main__":

    path_input = './dataset/scope/'
    path_output = './RQ2/Track/Human'
    #path_output = './dataset/comments/extracted_comments_urls.csv'

    target_folders = ["Claude_Code",  "Cursor", "OpenAI_Codex","Devin", "Copilot"]
    #agent_authors = ["Claude", "Copilot", "Cursor", "Devin", "OpenAI", "Codex"]
    #target_folders = ["Copilot"]
    for folder in target_folders:
        folder_path = os.path.join(path_input, folder)
        original_file = f"{folder_path}/pr_commit_details.json"
        print(original_file)
        if os.path.exists(original_file):
            new_filename = f"pr_commit_details_{folder}.csv"
            new_file_path = os.path.join(path_output, new_filename)
            extract_comment(original_file, new_file_path)