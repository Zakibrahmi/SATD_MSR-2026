
import pandas as pd

def compute_satd_survival(path_to_excel,
                          status_col="status",
                          author_col="author",
                          removed_labels=None,
                          survived_labels=None):
    """
    Compute the number of removed and survived SATD instances per agent.

    Parameters
    ----------
    path_to_excel : str
        Path to the Excel file.
    status_col : str
        Name of the column containing SATD status.
    author_col : str
        Name of the column containing the agent/author.
    removed_labels : list
        List of status values considered as removed/resolved.
    survived_labels : list
        List of status values considered as survived/unresolved.

    Returns
    -------
    pd.DataFrame
        Summary table with counts and removal rate.
    """
    
    # Default labels if none provided
    if removed_labels is None:
        removed_labels = ["removed", "resolved", "fixed"]
    if survived_labels is None:
        survived_labels = ["survived", "unresolved", "open"]

    # Load file
    df = pd.read_excel(path_to_excel)
    df.columns = df.columns.str.lower().str.strip()

    # Normalize values
    df[status_col] = df[status_col].astype(str).str.lower().str.strip()
    df[author_col] = df[author_col].astype(str).str.strip()

    results = []

    # Group by agent/author
    for agent, group in df.groupby(author_col):
        removed = group[group[status_col].isin(removed_labels)].shape[0]
        survived = group[group[status_col].isin(survived_labels)].shape[0]

        total = removed + survived

        results.append({
            "Agent": agent,
            "Removed_SATD": removed,
            "Survived_SATD": survived,
            "Total": total,
            "Removal_Rate": removed / total if total > 0 else 0
        })

    return pd.DataFrame(results)

import matplotlib.pyplot as plt
import seaborn as sns
import pandas as pd

def plot_effort_vs_survivability(agents, effort, removal_rate,
                                 add_regression=True,
                                 save_png=None,
                                 save_pdf=None):
    """
    Plot the relationship between remediation effort and SATD removal rate.

    Parameters
    ----------
    agents : list of str
        Names of agents (["Copilot", "Cursor Agent", "Devin AI"])
    effort : list of float
        Mean remediation effort per agent
    removal_rate : list of float
        SATD removal rate per agent
    add_regression : bool
        If True, add a regression line using seaborn
    save_png : str or None
        Path to save PNG file (e.g., "plot.png")
    save_pdf : str or None
        Path to save PDF file (e.g., "plot.pdf")

    Returns
    -------
    None
    """

    df = pd.DataFrame({
        "Agent": agents,
        "Effort": effort,
        "RemovalRate": removal_rate
    })

    plt.figure(figsize=(8,6))

    if add_regression:
        sns.regplot(
            data=df,
            x="Effort",
            y="RemovalRate",
            scatter_kws={"s":200, "color":"royalblue"},
            line_kws={"color":"red", "linewidth":2}
        )
    else:
        plt.scatter(df["Effort"], df["RemovalRate"], s=200, color="royalblue")

    # Add point labels
    for i in range(len(df)):
        plt.text(df["Effort"][i] + 0.05,
                 df["RemovalRate"][i],
                 df["Agent"][i],
                 fontsize=12)

    plt.xlabel("Mean remediation effort (hours)")
    plt.ylabel("SATD removal rate")
    #plt.title("Relation Between Remediation Effort and SATD Survivability")
    plt.grid(True, linestyle="--", alpha=0.5)

    # Save PNG
    if save_png:
        plt.savefig(save_png, dpi=300, bbox_inches="tight")
        print(f"PNG saved as: {save_png}")

    # Save PDF
    if save_pdf:
        plt.savefig(save_pdf, format="pdf", bbox_inches="tight")
        print(f"PDF saved as: {save_pdf}")

    plt.show()


# ----------------------------------
# Example usage:
# ----------------------------------

agents = ["Copilot", "Cursor Agent", "Devin AI"]
effort = [0.133611111, 2.022222222, 2.405]
removal_rate = [0.637, 0.270, 0.340]

plot_effort_vs_survivability(
    agents,
    effort,
    removal_rate,
    add_regression=True,
    save_png="effort_vs_survivability.png",
    save_pdf="effort_vs_survivability.pdf"
)


# ----------------------------------
# Example usage with your real data:
# ----------------------------------

agents = ["Copilot", "Cursor Agent", "Devin AI"]
effort = [0.133611111, 2.022222222, 2.405]
removal_rate = [0.637, 0.270, 0.340]

plot_effort_vs_survivability(agents, effort, removal_rate, add_regression=True)
"""

# -------------------------------
# Example usage
# -------------------------------
summary = compute_satd_survival("satd_track_Agent.xlsx")
print(summary)

# Save to Excel
summary.to_excel("satd_removed_survived_summary.xlsx", index=False)
print("Saved to satd_removed_survived_summary.xlsx")
"""