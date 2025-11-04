import json, os
import pandas as pd
from comments_extract.build_comments import BuildCommentExtractor
from comments_extract.CommentExtractor import CommentExtractor
from utils.utils import *
# Read and extract data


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
    Extract only added and modified code/comment lines from a git diff.
    - Keep lines starting with '+'
    - Skip diff metadata and deleted lines
    """
    added_lines = []
    diff_lines = diff_text.splitlines()

    for i, line in enumerate(diff_lines):
        print(line)
        print(line.startswith("+++"))
        # skip metadata
        if (line.startswith("+++") or line.startswith("---") or
            line.startswith("diff ") or line.startswith("index ") or
            line.startswith("@@")):
            print(f"Skipping metadata line: {line}")
            continue

        # Modified line: '-' followed by '+'
        if line.startswith('-') and i+1 < len(diff_lines) and diff_lines[i+1].startswith('+'):
            # skip, the next + line will be captured normally
            continue

        # Added line (real new code/comment, ignore '+++ b/file')
        if line.startswith('+') and not line.startswith('+++'):
            clean = line[1:].strip()
            if clean:  # avoid empty additions
                added_lines.append(clean)

    return added_lines

def is_valid_file(filename: str):
    # If filename ends with any invalid extension → skip it
    lower = filename.lower()
    return not any(lower.endswith(ext) for ext in invalid_extensions)

def extarct_comment(path:str, path_output:str, authors=None):
    
    with open(path, 'r') as f:
        data = json.load(f)
    
    extracted_data = []
    for filename, commits in list(data.items())[:100]:
       
        for commit in commits[:100]:
            author_name = commit['commit']['author']['name']
        
            # Only include if author contains any agent keyword
            #if not any(keyword.lower() in author_name.lower() for keyword in agent_keywords):
            #    continue  # Skip if no agent keyword found
            extracted_files = []
           
            # Check if 'files' key exists and has data
            if 'files' in commit and commit['files']:
                for file_info in commit['files']:
                    filename = file_info.get('filename', '').lower()

        # Skip files with invalid (non-code) extensions
                    if not is_valid_file(filename):
                        continue
                    extracted_files.append({
                        'filename': file_info['filename'],
                        'raw_url': file_info['raw_url'],
                        "patch": file_info["patch"],
                        #'blod_url': file_info['blob_url']
                    })
            extracted_data.append({
                'sha': commit['sha'],
                'author': commit['commit']['author']['name'],
                'html_url': commit['html_url'],
                'message':commit['commit']['message'],
                'coauthors':get_ai_coauthors(commit['commit']['message']), # Array of co-authors
                'files': extracted_files
            })
          
    extractor = CommentExtractor()
    comment_urls = []   
    
    for com in extracted_data:
        print(len(com['files']))   
        for file in com['files']:
            file_name = file['filename']
            raw_url = file['raw_url']
            try:
                source_code= get_file_content(raw_url)
            except:
                source_code= None

            if source_code is None:
                continue
            raw = extractor.extract_comments_form_anyFile(file_name, get_file_content(raw_url))
            for comment in raw:
                comment_urls.append({'sha': com['sha'],"comment":comment['comment'], 'url':create_github_comment_url(file['blod_url'],start_line=comment['start_line'], end_line=comment['end_line']), 'author':com['author']} )
        
        # Create DataFrame
    df = pd.DataFrame(comment_urls)

    # Save to CSV
    df.to_csv(path_output, index=False, encoding='utf-8')

    print(f"CSV file created with {len(df)} entries")
    print("Columns:", df.columns.tolist())
  
if __name__ == "__main__":

    path_input = './dataset/scope/'
    #path_output = './dataset/comments/extracted_comments_urls.csv'

    #target_folders = ["Claude_Code", "Copilot", "Cursor", "Devin", "OpenAI_Codex"]
    #agent_authors = ["Claude", "Copilot", "Cursor", "Devin", "OpenAI", "Codex"]
    target_folders = ["Devin"]
    for folder in target_folders:
        folder_path = os.path.join(path_input, folder)
        original_file = f"{folder_path}/pr_commit_details.json"
        print(original_file)
        if os.path.exists(original_file):
            new_filename = f"pr_commit_details_{folder}.csv"
            new_file_path = os.path.join(path_input, new_filename)
            extarct_comment(original_file, new_file_path)