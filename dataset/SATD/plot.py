import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

# --- 1. Data Entry ---
# Data extracted from the image (Topic and Number)
data = {
    'Topic': [
        'code', 'design', 'requirement', 'test', 'compatibility', 
        'configuration', 'defect', 'dependency', 'documentation', 
        'infrastructure and pipeline', 'security', 'build', 
        'database access', 'unclassified'
    ],
    'Number': [
        143, 110, 109, 61, 45, 
        37, 35, 34, 28, 25, 
        20, 15, 6, 6
    ]
}

df = pd.DataFrame(data)

# Sort the data from highest number to lowest for better visualization
df_sorted = df.sort_values(by='Number', ascending=False)

# --- 2. Plotting the Bar Chart ---
# Use Seaborn for better default aesthetics
sns.set_style("whitegrid")

plt.figure(figsize=(12, 7)) # Set the size of the plot

# Create the bar chart
ax = sns.barplot(
    x='Number', 
    y='Topic', 
    data=df_sorted, 
    palette='viridis' # A nice color palette
)

# --- 3. Customizations ---

# Add the count labels next to each bar
for index, value in enumerate(df_sorted['Number']):
    ax.text(value + 1, index, str(value), color='black', va='center')

# Set Title and Labels
plt.title('Distribution of Self-Admitted Technical Debt (SATD) Topics', fontsize=16)
plt.xlabel('Number of SATD Instances', fontsize=12)
plt.ylabel('SATD Topic Category', fontsize=12)

# Adjust plot limits for labels
plt.xlim(0, max(df_sorted['Number']) * 1.1)

# Ensure the layout is tight to prevent labels from being cut off
plt.tight_layout()

# Display the plot
plt.show()