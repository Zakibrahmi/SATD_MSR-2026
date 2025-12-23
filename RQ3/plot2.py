import pandas as pd
import matplotlib.pyplot as plt

# -------------------------
# Your SATD percentage data
# -------------------------
data = {
    "author": ["Claude", "Copilot", "Cursor agent", "Devin AI"],
    "code": [0, 15.56, 12.16, 21.11],
    "compatibility": [0, 8.52, 4.05, 6.67],
    "defect": [50, 10.37, 4.05, 3.89],
    "dependency": [0, 5.56, 2.7, 7.78],
    "design": [0, 19.26, 13.51, 12.22],
    "documentation": [0, 1.11, 0, 9.44],
    "infrastructure and pipeline": [0, 6.3, 10.81, 4.44],
    "process": [0, 0.37, 0, 0],
    "requirement": [50, 25.93, 44.59, 18.89],
    "security": [0, 1.48, 1.35, 2.78],
    "test": [0, 4.44, 6.76, 11.67],
    "uncalssified": [0, 1.11, 0, 1.11]
}

df = pd.DataFrame(data)
df = df.set_index("author")

# -------------------------
# Function to create pie chart
# -------------------------
def plot_pie_for_author(author, values):
    plt.figure(figsize=(5, 5))

    # Remove categories with zero %
    values = values[values > 0]

    labels = [f"{topic} ({val:.1f}%)" for topic, val in zip(values.index, values)]

    plt.pie(
        values,
        labels=labels,
        autopct="",       # do not show % inside the slices
        startangle=90
    )

    plt.title(f"SATD Topic Distribution – {author}", fontsize=12)

    plt.tight_layout()
    plt.savefig(f"pie_{author.replace(' ', '_')}.png", dpi=300)
    plt.show()


# -------------------------
# Generate pie charts for all authors
# -------------------------
for author in df.index:
    plot_pie_for_author(author, df.loc[author])
