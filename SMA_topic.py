import os
import pandas as pd
from crewai import Agent, Task, Crew, Process
from openai import OpenAI

# =========================================
# ✅ API Keys (replace with your keys)
# =========================================
os.environ["OPENAI_API_KEY"] = "YOUR_OPENAI_KEY"
os.environ["DEEPSEEK_API_KEY"] = "YOUR_DEEPSEEK_KEY"
os.environ["CLAUDE_API_KEY"] = "YOUR_CLAUDE_KEY"

openai_client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
deepseek_client = OpenAI(base_url="https://api.deepseek.com", api_key=os.getenv("DEEPSEEK_API_KEY"))
anthropic_client = OpenAI(base_url="https://api.anthropic.com", api_key=os.getenv("CLAUDE_API_KEY"))

# =========================================
# ✅ SATD Excel Input
# =========================================
df = pd.read_excel("satd_comments.xlsx")
comments = df["comment"].dropna().astype(str).tolist()

# Format comments for prompt
comment_list_text = "\n".join([f"- {c}" for c in comments])

# =========================================
# ✅ SATD Classification Prompt
# =========================================
satd_prompt = f"""
You are classifying Self-Admitted Technical Debt (SATD) for a software engineering research study.

SATD Categories:
["Code","Design","Test","Documentation","Defect",
"Configuration","Compatibility","Build","Requirement",
"Database Access","Security","Unclassifiable"]

Rules:
- Assign a category + subcategory for each comment.
- If uncertain, return "Unclassifiable".
- Output only valid JSON list: 
[
 {{"comment":"...", "category":"...", "subcategory":"..."}},
 {...}
]

Classify these SATD comments:\n{comment_list_text}
"""

# =========================================
# ✅ LLM Agents
# =========================================
gpt_agent = Agent(
    role="GPT-5 Classifier",
    goal="Classify SATD comments",
    llm=openai_client.chat.completions,
    verbose=True
)

deepseek_agent = Agent(
    role="DeepSeek Classifier",
    goal="Classify SATD comments",
    llm=deepseek_client.chat.completions,
    verbose=True
)

claude_agent = Agent(
    role="Claude Classifier",
    goal="Classify SATD comments",
    llm=anthropic_client.chat.completions,
    verbose=True
)

judge_agent = Agent(
    role="Judge Agent",
    goal="Compare SATD outputs and choose best classification",
    llm=openai_client.chat.completions,
    verbose=True
)

# =========================================
# ✅ Tasks for each model
# =========================================
task_gpt = Task(description=satd_prompt, expected_output="JSON SATD", agent=gpt_agent)
task_deepseek = Task(description=satd_prompt, expected_output="JSON SATD", agent=deepseek_agent)
task_claude = Task(description=satd_prompt, expected_output="JSON SATD", agent=claude_agent)

task_judge = Task(
    description="""
Compare SATD classifications from the 3 LLMs. 
Choose the best label for each comment based on:
- Correct category mapping
- Technical reasoning
- SATD taxonomy
Return final JSON list.
""",
    expected_output="Final JSON SATD",
    agent=judge_agent
)

# =========================================
# ✅ Run Crew
# =========================================
crew = Crew(
    agents=[gpt_agent, deepseek_agent, claude_agent, judge_agent],
    tasks=[task_gpt, task_deepseek, task_claude, task_judge],
    process=Process.sequential,
    verbose=True
)

result = crew.run()

# =========================================
# ✅ Convert JSON to dataframe & save Excel
# =========================================
import json

try:
    satd_output = json.loads(result)
except:
    satd_output = eval(result)  # fallback if JSON missing quotes

result_df = pd.DataFrame(satd_output)

final_df = df.copy()
final_df["category"] = result_df["category"]
final_df["subcategory"] = result_df["subcategory"]

final_df.to_excel("satd_classified_output.xlsx", index=False)
print("\n✅ Classification saved to satd_classified_output.xlsx")
