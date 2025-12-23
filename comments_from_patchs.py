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
        #output_lines.append(line)

    # Join lines as original formatted source
    return "\n".join(output_lines)


def is_valid_file(filename: str):
    # If filename ends with any invalid extension → skip it
    lower = filename.lower()
    return not any(lower.endswith(ext) for ext in invalid_extensions)

def extarct_comment(path:str, path_output:str, authors=None):
    
    with open(path, 'r') as f:
        data = json.load(f)
    
    extracted_data = []
    
    for filename, commits in list(data.items()):
        print(len(commits))
        s=0
        for commit in commits:
           
            author_name = commit['commit']['author']['name']
            auhor_email = commit['commit']['author']['email']
            if not is_ai_author(author_name, auhor_email):
                continue
           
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
                        'patch': file_info.get('patch', "") or "",
                        'blod_url': file_info['blob_url']
                    })
            extracted_data.append({
                'sha': commit['sha'],
                'author': commit['commit']['author']['name'],
                'html_url': commit['html_url'],
                'message':commit['commit']['message'],
                'coauthors':get_coauthors(commit['commit']['message']), # Array of co-authors
                'files': extracted_files
            })
          
    extractor = CommentExtractor()
    comment_urls = []   
    
    for com in extracted_data:
           
        for file in com['files']:
            file_name = file['filename']
            patch = file['patch']
           
            raw = extractor.extract_comments_form_anyFile(file_name, filter_patch_code(patch))
            for comment in raw:
                comment_urls.append({"comment":comment['comment'], 'url': file['blod_url'],'sha': com['sha'], 'author':com['author'], 'coauthors':com['coauthors']} )
            
        # Create DataFrame
    df = pd.DataFrame(comment_urls)

    # Save to CSV
    df.to_csv(path_output, index=False, encoding='utf-8')

    print(f"CSV file created with {len(df)} entries")
    #print("Columns:", df.columns.tolist())
  
if __name__ == "__main__":
   

    patch = "@@ -3,6 +3,7 @@\ncontext\n-old line\n+new line\n+// comment\n"

    print(filter_patch_code(patch))
    """
    path_input = './dataset/scope/'
    #path_output = './dataset/comments/patchs/Agent/autre2'
    path_output = './RQ1/comments/'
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
            extarct_comment(original_file, new_file_path)
    """