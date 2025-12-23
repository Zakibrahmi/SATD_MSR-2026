#pip install textstat spacy sentence-transformers openai numpy
#python -m spacy download en_core_web_sm

import pandas as pd
import textstat
#import spacy
from openai import OpenAI
from huggingface_hub import InferenceClient
from dotenv import load_dotenv
load_dotenv()
# -------------------------------
# Load spaCy model
# -------------------------------
#nlp = spacy.load("en_core_web_sm")
# Example: Qwen 2.5 7B Instruct
client = InferenceClient("Qwen/Qwen2.5-7B-Instruct")

# -------------------------------
# Initialize OpenAI client
# -------------------------------
#client = OpenAI(api_key="YOUR_API_KEY")


# ============================================
# 1) Compute Readability (FRE)
# ============================================
def compute_readability_fre(text: str):
    try:
        return textstat.flesch_reading_ease(text)
    except:
        return None


# ============================================
# 2) Compute Comprehensibility (Gunning Fog)
# ============================================
def compute_gunning_fog(text: str):
    try:
        return textstat.gunning_fog(text)
    except:
        return None



# ======================================================
# 1) Technical Specificity (0–1)
# ======================================================
def compute_technical_specificity(text: str):

    prompt = f"""
You are evaluating the technical specificity of a Self-Admitted Technical Debt (SATD) comment.

Technical specificity reflects how precisely the comment identifies:
1. the problem,
2. the relevant technical components or context,
3. and the required action or fix.

Follow these rules strictly:

**Score Guide:**
- **0.0 - 0.2 (Very Low Specificity):**
  - Generic TODOs or vague statements.
  - No technical context or actionable hint.
  - Examples: "TODO fix", "Optimize this", "Needs cleanup".

- **0.21 - 0.5 (Low to Medium Specificity):**
  - Identifies the issue at a high level.
  - Mentions some components or context.
  - Provides partial guidance but NOT actionable steps.
  - Examples: "Make cache work (update daily / restore on PR)",
              "Fix duplicated logic between modules".

- **0.51 – 0.8 (High Specificity):**
  - Clearly identifies the problem and where it occurs.
  - Provides concrete hints but not full instructions.
  - Examples: "Refactor validation in function X to remove duplication",
              "Move cache initialization to BuildStep::prepare()".

- **0.81 – 1.0 (Very High Specificity):**
  - Very clear and actionable repair guidance.
  - Specifies what to change, where, and how.
  - Examples:
      "Remove deprecated call to API X and replace with Y in utils/cache.go",
      "Extract retry logic into retryRequest() within network_handler.py".

Important:
- If the comment mentions only desired behavior but NOT specific code-level steps → score must stay below 0.6.
- Do NOT infer or invent technical details that the comment did not mention.

Now evaluate the following SATD comment:

Comment: "{text}"

Give ONLY a numeric value between 0 and 1.
Do not output anything else.
"""
    response = client.chat.completions.create(
        model="Qwen/Qwen2.5-7B-Instruct",
        messages=[{"role": "user", "content": prompt}],
        max_tokens=10,
        temperature=0.0,
    )

    try:
        score = float(response.choices[0].message["content"].strip())
        return max(0, min(score, 1))
    except:
        return None


# ======================================================
# 2) Comment Quality Level (1, 2, or 3)
# ======================================================
def compute_cql(text: str):

    prompt = f"""

You are evaluating the Comment Quality Level of a Self-Admitted Technical Debt (SATD) comment.
A SATD comment is classified into 3 levels based on how much actionable repair guidance
it provides.

Decision Rules:
- If the comment does NOT explain the problem, the location, or the intended fix → Level 1.
- If the comment describes the issue or context but does NOT provide a concrete fix → Level 2.
- If the comment gives explicit instructions, steps, or actionable repair guidance → Level 3.

Level definitions and examples:

Level 1 (very low quality):
- Vague or generic TODOs.
- Mentions a problem but provides no explanation or repair hints.
Examples:
  - "TODO: optimize this"
  - "Fix later"
  - "Cleanup needed"
  - "Refactor this" (with no further detail)

Level 2 (medium quality):
- Explains the issue or what is wrong.
- Mentions related components or context.
- BUT does not give clear steps on how to fix it.
Examples:
  - "Cache sometimes returns stale entries; needs investigation."
  - "This logic is duplicated across modules and should be consolidated."
  - "Make cache work (update daily / restore on PR)" (high-level, not actionable)

Level 3 (high quality):
- Provides specific repair instructions or detailed actionable guidance.
- Tells exactly what needs to be done or how the fix should work.
Examples:
  - "Remove deprecated API X and replace with Y in file Z."
  - "Refactor this function by extracting the validation logic into validateInput()."
  - "Fix cache by running daily update on main and restoring key 'build_cache' before each PR."

Now classify the following SATD comment:

Comment: "{text}"

Answer ONLY with 1, 2, or 3.
"""


    response = client.chat.completions.create(
        model="Qwen/Qwen2.5-7B-Instruct",
        messages=[{"role": "user", "content": prompt}],
        max_tokens=5,
        temperature=0.0,
    )

    try:
        level = int(response.choices[0].message["content"].strip())
        if level in [1, 2, 3]:
            return level
    except:
        pass

    return None

# ============================================
# Main Script
# ============================================
def evaluate_satd_excel(input_excel, output_excel):
    # Load dataset
    df = pd.read_excel(input_excel)

    # Ensure column exists
    if "comment" not in df.columns:
        raise ValueError("Excel file must contain a 'comment' column")

    # Compute metrics
    df["FRE_Readability"] = df["comment"].astype(str).apply(compute_readability_fre)
    df["GF_Comprehensibility"] = df["comment"].astype(str).apply(compute_gunning_fog)
    df["Technical_Specificity"] = df["comment"].astype(str).apply(compute_technical_specificity)
    df["Comment_Quality_Level"] = df["comment"].astype(str).apply(compute_cql)

    # Save results
    df.to_excel(output_excel, index=False)
    print(f"Done! Metrics saved to {output_excel}")


# ============================================
# Run Evaluation
# ============================================
if __name__ == "__main__":
    evaluate_satd_excel(
        input_excel="./SATD/SATD_Agent_Human.xlsx",
        output_excel="./SATD/satd_Quality_Human_Agent.xlsx"
    )
