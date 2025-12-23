import pandas as pd
import matplotlib.pyplot as plt

# Load your data
data = {
    "author": ["Copilot", "Cursor agent", "Devin AI"],
    "Code": [15.56, 12.16, 21.11],
    "Compatibility": [8.52, 4.05, 6.67],
    "Defect": [10.37, 4.05, 3.89],
    "Dependency": [5.56, 2.7, 7.78],
    "Design": [19.26, 13.51, 12.22],
    "Documentation": [1.11, 0, 9.44],
    "Infrastructure & Pipeline": [6.3, 10.81, 4.44],
    "Requirement": [25.93, 44.59, 18.89],
    "Security": [1.48, 1.35, 2.78],
    "Test": [4.44, 6.76, 11.67],
    "Unclassified": [1.11, 0, 1.11]
}

df = pd.DataFrame(data)
df = df.set_index("author")

# --------------------------
# Create figure with minimal spacing
# --------------------------
fig, ax = plt.subplots(figsize=(10, 3))

# Plot with maximum bar width (1.0 = no space between bars)
df.plot(kind="barh", stacked=True, ax=ax, width=0.8)

# --------------------------
# Add % labels inside bars
# --------------------------
for i, author in enumerate(df.index):
    cumulative = 0
    for col in df.columns:
        value = df.loc[author, col]
        if value > 0:
            ax.text(
                cumulative + value / 2,  # center of segment
                i,                       # row index
                f"{value:.1f}%",         # percent label
                ha="center",
                va="center",
                fontsize=6,
                color="white"
            )
        cumulative += value

# --------------------------
# Style
# --------------------------
ax.set_xlabel("Percentage (%)")
ax.legend(
    bbox_to_anchor=(1.05, 1),
    loc="upper left",
    fontsize=7,
    title="SATD Topics",
    title_fontsize=8
)

plt.tight_layout()

# --------------------------
# Save as PDF
# --------------------------
plt.savefig("satd_distribution.pdf", format="pdf", dpi=300, bbox_inches="tight")

plt.show()

print("✔ PDF saved with minimal bar spacing + % labels")