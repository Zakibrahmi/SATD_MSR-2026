import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

import numpy as np
import matplotlib.pyplot as plt
from scipy.interpolate import make_interp_spline
plt.rcParams.update({
    "font.size": 12,
    "font.weight": "bold",
    "text.color": "black",
    "axes.edgecolor": "black",
    "axes.linewidth": 1.5,
})

def fre_category(score):
        if pd.isna(score):
            return "Unknown"
        if score >= 90: return "Very Easy"
        elif score >= 80: return "Easy"
        elif score >= 70: return "Fairly Easy"
        elif score >= 60: return "Standard"
        elif score >= 50: return "Fairly Difficult"
        elif score >= 30: return "Difficult"
        else: return "Very Difficult"



def plot_fre_radar2(input_excel: str, output_file: str = "radar.eps"):
    """
    Reads SATD quality data, maps FRE scores to readability categories,
    computes per-author distributions, and generates a radar chart with
    distribution values labeled for clarity.
    """

    # ==========================================================
    # 1. LOAD DATA
    # ==========================================================
    df = pd.read_excel(input_excel)
    df["author"] = df["author"].astype(str).str.strip()

    # ==========================================================
    # 2. MAP FRE SCORE → CATEGORY
    # ==========================================================
    df["FRE_Category"] = df["FRE_Readability"].apply(fre_category)

    # ==========================================================
    # 3. DISTRIBUTION PER AUTHOR (percentages)
    # ==========================================================
    dist = (
        df.groupby(["author", "FRE_Category"]).size()
          .groupby(level=0)
          .apply(lambda x: x / x.sum())
          .unstack()
          .fillna(0)
    )

    # Fix index (if Excel inserts tuple)
    dist.index = dist.index.map(lambda x: x[0] if isinstance(x, tuple) else x)

    # ==========================================================
    # 4. RADAR SETUP
    # ==========================================================
    categories = dist.columns.tolist()
    N = len(categories)

    angles = np.linspace(0, 2 * np.pi, N, endpoint=False).tolist()
    angles += angles[:1]  # close loop

    fig = plt.figure(figsize=(8, 8))
    ax = plt.subplot(111, polar=True)

    # ==========================================================
    # 5. PLOT EACH AUTHOR + LABEL DISTRIBUTION VALUES
    # ==========================================================
    for agent in dist.index:
        values = dist.loc[agent].tolist()
        values += values[:1]  # close loop

        # Plot the radar polygon
        ax.plot(angles, values, linewidth=2, label=agent)
        ax.fill(angles, values, alpha=0.15)

        # Add value labels (percent format)
        for angle, value in zip(angles, values):
            ax.text(
                angle,
                value + 0.03,           # slight offset outward
                f"{value*100:.1f}%",    # show as percentage
                ha="center",
                va="center",
                fontsize=7,
                color="black"
            )

    # ==========================================================
    # 6. AXIS & STYLE
    # ==========================================================
    ax.set_xticks(angles[:-1])
    ax.set_xticklabels(categories, fontsize=8)

    # Optional: radial ticks (0–100%)
    ax.set_yticks([0.2, 0.4, 0.6, 0.8])
    ax.set_yticklabels(["20%", "40%", "60%", "80%"], fontsize=7)

    # Cleaner radial label style
    ax.set_ylim(0, 1)

    # ==========================================================
    # 7. EXPORT
    # ==========================================================
    plt.legend(loc="upper right", bbox_to_anchor=(1.3, 1.1), fontsize=12)
    plt.savefig(output_file, format="eps", dpi=300, bbox_inches="tight")
    plt.tight_layout()
    plt.show()

    return dist  # return distribution for debugging or reuse

def plot_fre_radar(input_excel: str, output_file: str = "radar.eps"):
    """
    Clean radar chart of SATD readability distribution.
    - No interior text labels.
    - Only percentage rings that are actually used.
    - Matches exactly the look in the provided example.
    """

    # ----------------------------------------------------------
    # 1. LOAD DATA
    # ----------------------------------------------------------
    df = pd.read_excel(input_excel)
    df["author"] = df["author"].astype(str).str.strip()
    df["FRE_Category"] = df["FRE_Readability"].apply(fre_category)

    # ----------------------------------------------------------
    # 2. DISTRIBUTION PER AUTHOR
    # ----------------------------------------------------------
    dist = (
        df.groupby(["author", "FRE_Category"]).size()
          .groupby(level=0)
          .apply(lambda x: x / x.sum())
          .unstack()
          .fillna(0)
    )

    dist.index = dist.index.map(lambda x: x if isinstance(x, str) else x[0])

    # Ordered category labels
    categories = [
        "Very Easy", "Easy", "Fairly Easy", "Standard",
        "Fairly Difficult", "Difficult", "Very Difficult"
    ]

    categories = [c for c in categories if c in dist.columns]
    dist = dist[categories]

    N = len(categories)

    # ----------------------------------------------------------
    # 3. RADAR GEOMETRY
    # ----------------------------------------------------------
    angles = np.linspace(0, 2*np.pi, N, endpoint=False)
    angles = np.append(angles, angles[0])

    fig = plt.figure(figsize=(7, 7))
    ax = plt.subplot(111, polar=True)

    # ----------------------------------------------------------
    # 4. AUTO-DETERMINE RADIAL TICKS BASED ON MAX %
    # ----------------------------------------------------------
    max_val = dist.max().max()

    ticks = [0]   # always include 0%
    labels = ["0%"]

    if max_val >= 0.20:
        ticks.append(0.20)
        labels.append("20%")
    if max_val >= 0.40:
        ticks.append(0.40)
        labels.append("40%")
    if max_val >= 0.60:
        ticks.append(0.60)
        labels.append("60%")
    if max_val >= 0.80:
        ticks.append(0.80)
        labels.append("80%")
    if max_val >= 1.00:
        ticks.append(1.00)
        labels.append("100%")

    ax.set_ylim(0, max_val + 0.05)
    ax.set_yticks(ticks)
    ax.set_yticklabels(labels, fontsize=8)

    ax.yaxis.grid(True, linestyle="--", linewidth=0.5)
    ax.xaxis.grid(True, linestyle="--", linewidth=0.5)

    # ----------------------------------------------------------
    # 5. CATEGORY LABELS
    # ----------------------------------------------------------
    ax.set_xticks(angles[:-1])
    ax.set_xticklabels(categories, fontsize=10)

    # ----------------------------------------------------------
    # 6. PLOT EACH AUTHOR (NO TEXT INSIDE)
    # ----------------------------------------------------------
    colors = ["#1f77b4", "#2ca02c", "#ff7f0e", "#d62728"]

    for i, author in enumerate(dist.index):
        values = dist.loc[author].tolist()
        values.append(values[0])

        ax.plot(angles, values, linewidth=2, color=colors[i], label=author)
        ax.fill(angles, values, alpha=0.15, color=colors[i])

    # ----------------------------------------------------------
    # 7. SAVE + LEGEND
    # ----------------------------------------------------------
    plt.legend(loc="upper right", bbox_to_anchor=(1.25, 1.1), fontsize=11)
    plt.tight_layout()
    plt.savefig(output_file, format="pdf", dpi=300, bbox_inches="tight")
    plt.show()

    return dist



def plot_fre_radar_smooth(input_excel: str,
                          output_file: str = "radar_smooth.eps",
                          logical_order=[
                              "Very Easy",
                              "Easy",
                              "Fairly Easy",
                              "Standard",
                              "Fairly Difficult",
                              "Difficult",
                              "Very Difficult"
                          ]):

    # ==========================================================
    # 1. LOAD DATA
    # ==========================================================
    df = pd.read_excel(input_excel)
    df["author"] = df["author"].astype(str).str.strip()
    df["FRE_Category"] = df["FRE_Readability"].apply(fre_category)

    # ==========================================================
    # 2. DISTRIBUTION PER AUTHOR
    # ==========================================================
    dist = (
        df.groupby(["author", "FRE_Category"]).size()
          .groupby(level=0)
          .apply(lambda x: x / x.sum())
          .unstack()
          .fillna(0)
    )

    dist.index = dist.index.map(lambda x: x[0] if isinstance(x, tuple) else x)

    ordered_cols = [c for c in logical_order if c in dist.columns]
    dist = dist[ordered_cols]

    # ==========================================================
    # 3. RADAR GEOMETRY
    # ==========================================================
    categories = dist.columns.tolist()
    N = len(categories)

    angles = np.linspace(0, 2*np.pi, N, endpoint=False)
    angles = np.append(angles, angles[0])

    fig = plt.figure(figsize=(9, 9))
    ax = plt.subplot(111, polar=True)

    # Smooth function: moving average to soften edges
    def smooth_curve(values, pts=40):
        values = np.array(values)
        theta = np.linspace(0, 2*np.pi, len(values))
        theta_dense = np.linspace(0, 2*np.pi, pts)
        values_interp = np.interp(theta_dense, theta, values)
        # Apply gentle smoothing
        for _ in range(2):
            values_interp = (np.roll(values_interp,1) + values_interp + np.roll(values_interp,-1))/3
        return theta_dense, values_interp

    # ==========================================================
    # 4. PLOT EACH AUTHOR (SMOOTHED)
    # ==========================================================
    for agent in dist.index:
        values = dist.loc[agent].tolist()
        values.append(values[0])  # loop closure

        theta_dense, values_smooth = smooth_curve(values)

        ax.plot(theta_dense, values_smooth, linewidth=2, label=agent)
        ax.fill(theta_dense, values_smooth, alpha=0.15)

        # Labels for exact values
        for ang, val in zip(angles, values):
            ax.text(
                ang,
                val + 0.03,
                f"{val*100:.1f}%",
                ha="center",
                va="center",
                fontsize=7
            )

    # ==========================================================
    # 5. STYLE
    # ==========================================================
    ax.set_xticks(angles[:-1])
    ax.set_xticklabels(categories, fontsize=9)

    ax.set_ylim(0, 1)
    ax.set_yticks([0.2, 0.4, 0.6, 0.8])
    ax.set_yticklabels(["20%", "40%", "60%", "80%"], fontsize=8)

    plt.legend(loc="upper right", bbox_to_anchor=(1.3, 1.1), fontsize=9)

    plt.tight_layout()
    plt.savefig(output_file, format="eps", dpi=300, bbox_inches="tight")
    plt.show()

    return dist

def compute_category_distribution(input_excel: str, 
                                  score_column: str = "FRE_Readability",
                                  category_column: str = "Category",
                                  category_function=None):
    """
    Computes the category distribution of SATD quality scores per author.
    
    Parameters
    ----------
    input_excel : str
        Path to the Excel file with at least columns: 'author' and score_column.
    
    score_column : str
        Name of the column containing numeric scores (e.g., FRE, GFI, TS).
    
    category_column : str
        Name of the new column that will store the mapped categories.
    
    category_function : callable
        A function that maps numeric scores → categorical labels.
        Example: fre_category(score)
    
    Returns
    -------
    pd.DataFrame :
        A dataframe giving the normalized distribution of categories per author.
    """

    # ==========================================================
    # 1. LOAD DATA
    # ==========================================================
    df = pd.read_excel(input_excel)
    df["author"] = df["author"].astype(str).str.strip()

    if category_function is None:
        raise ValueError("You must provide a category_function(score)")

    # ==========================================================
    # 2. MAP SCORE → CATEGORY
    # ==========================================================
    df[category_column] = df[score_column].apply(category_function)

    # ==========================================================
    # 3. COMPUTE DISTRIBUTION PER AUTHOR
    # ==========================================================
    dist = (
        df.groupby(["author", category_column]).size()
          .groupby(level=0)
          .apply(lambda x: x / x.sum())
          .unstack()
          .fillna(0)
    )

    # Fix tuple index (if needed due to Excel name formatting)
    dist.index = dist.index.map(lambda x: x[0] if isinstance(x, tuple) else x)
    dist.index = dist.index.astype(str)

    return dist


def plot_stacked_percentage_bars_from_df(
        df,
        output_file="stacked_bar.eps",
        category_order=[
            "Very Easy",
            "Easy",
            "Fairly Easy",
            "Standard",
            "Fairly Difficult",
            "Difficult",
            "Very Difficult"
        ]):

    """
    Plots a stacked percentage bar chart from a DataFrame containing
    category distributions per author, with categories ordered logically.

    Parameters
    ----------
    df : pd.DataFrame
        Row index = authors
        Columns = categories
        Values = proportions (0 to 1)

    output_file : str
        EPS file name (e.g., "plot.eps")

    category_order : list
        Ordered list of categories (logical progression)
    """

    # ==========================================================
    # 1. CLEAN & REORDER COLUMNS
    # ==========================================================
    df.index = df.index.astype(str).str.strip()  # clean author names

    # Only keep categories present in df (avoid KeyErrors)
    ordered_cols = [c for c in category_order if c in df.columns]

    # Reorder DataFrame
    df = df[ordered_cols]

    # Normalize rows (should sum to 1)
    df_norm = df.div(df.sum(axis=1), axis=0)

    # ==========================================================
    # 2. PLOT STACKED 100% BAR CHART
    # ==========================================================
    plt.figure(figsize=(10, 5))

    bottom = None
    colors = plt.cm.tab20.colors  # categorical palette

    for i, col in enumerate(df_norm.columns):
        plt.bar(
            df_norm.index,
            df_norm[col],
            bottom=bottom,
            label=col,
            color=colors[i]
        )
        bottom = df_norm[col] if bottom is None else bottom + df_norm[col]

    # Add percentage labels inside segments
    for author in df_norm.index:
        running_total = 0
        for col in df_norm.columns:
            value = df_norm.loc[author, col]
            if value > 0.02:  # show labels only for >2%
                plt.text(
                    author,
                    running_total + value / 2,
                    f"{value*100:.1f}%",
                    ha="center",
                    va="center",
                    color="white",
                    fontsize=7  # smaller font for better readability
                )
            running_total += value

    plt.ylabel("Percentage (%)")
    #plt.title("Category Distribution per Author", fontsize=12)

    # Reduce font for category labels
    plt.xticks(rotation=45, fontsize=8)

    # Legend at the right
    plt.legend(
        title="Category",
        bbox_to_anchor=(1.05, 1),
        loc="upper left",
        fontsize=8,
        title_fontsize=9
    )

    plt.tight_layout()

    # ==========================================================
    # 3. SAVE TO EPS
    # ==========================================================
    plt.savefig(output_file, format="pdf", dpi=300, bbox_inches="tight")
    plt.show()

    return df_norm


if __name__ == "__main__":
    #dist = plot_fre_radar("satd_Quality_Human_Agent.xlsx", "readability_radar.eps")
    """
    df = pd.DataFrame({
        "Difficult": [0.21, 0.23, 0.17, 0.21],
        "Easy": [0.10, 0.05, 0.07, 0.064],
        "Fairly Difficult": [0.08, 0.12, 0.18, 0.12],
        "Fairly Easy": [0.13, 0.12, 0.14, 0.14],
        "Standard": [0.14, 0.15, 0.10, 0.154],
        "Very Difficult": [0.29, 0.31, 0.32, 0.29],
        "Very Easy": [0.05, 0.02, 0.02, 0.027]
    }, index=["Copilot", "Cursor Agent", "Devin AI", "Human"])

    plot_stacked_percentage_bars_from_df(df, "FRE_stacked.eps")
    """
res= plot_fre_radar(
    input_excel="./SATD/satd_Quality_Human_Agent.xlsx",
    output_file="radar_final.pdf"
)
print(res)