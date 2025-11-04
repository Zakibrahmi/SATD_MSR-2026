import re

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



if __name__ == "__main__":
    # Example diff text
    
    diff = """
--- a/app.py
+++ b/app.py
@@ -0,0 +1,5 @@
+def add(x, y):
+    # TODO: handle negative numbers
+    return x + y

-def old_function():
-    pass
+def new_function():
+    print("Hello")
"""

    print(filter_patch_code(diff))
