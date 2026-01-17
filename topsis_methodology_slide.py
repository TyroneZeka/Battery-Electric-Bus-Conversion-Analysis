import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
import numpy as np

fig = plt.figure(figsize=(20, 14))

# Main title
fig.suptitle('TOPSIS Methodology: Multi-Criteria Decision-Making Framework', 
             fontsize=22, fontweight='bold', y=0.98)

# Create 3x2 grid for the 5 steps + summary
gs = fig.add_gridspec(3, 2, hspace=0.45, wspace=0.35, 
                       left=0.08, right=0.95, top=0.93, bottom=0.05)

# ============================================================================
# STEP 1: Decision Matrix
# ============================================================================
ax1 = fig.add_subplot(gs[0, 0])
ax1.axis('off')

step1_title = "STEP 1: Decision Matrix"
ax1.text(0.5, 0.95, step1_title, ha='center', va='top', fontsize=14, fontweight='bold',
         transform=ax1.transAxes, bbox=dict(boxstyle='round,pad=0.8', 
         facecolor='#3498db', edgecolor='black', linewidth=2, alpha=0.9), color='white')

# Create a sample decision matrix visualization
decision_data = np.array([
    ['Route 1', '450', '8.2', '45', '65%'],
    ['Route 2', '380', '6.5', '30', '72%'],
    ['Route 3', '520', '9.1', '65', '48%'],
    ['Route N', '...', '...', '...', '...']
])

# Draw matrix
cell_height = 0.15
cell_width = 0.18
y_start = 0.70

# Header
headers = ['Route', 'Daily\nRidership', 'Avg\nDistance', 'Elevation\nGain', 'Equity\nIndex']
for i, header in enumerate(headers):
    rect = FancyBboxPatch((0.05 + i*cell_width, y_start), cell_width, cell_height,
                           boxstyle="round,pad=0.01", 
                           edgecolor='black', facecolor='#ecf0f1', linewidth=2,
                           transform=ax1.transAxes)
    ax1.add_patch(rect)
    ax1.text(0.05 + i*cell_width + cell_width/2, y_start + cell_height/2, header,
            ha='center', va='center', fontsize=9, fontweight='bold', transform=ax1.transAxes)

# Data rows
for row_idx, row_data in enumerate(decision_data):
    y_pos = y_start - (row_idx + 1) * cell_height
    for col_idx, value in enumerate(row_data):
        rect = FancyBboxPatch((0.05 + col_idx*cell_width, y_pos), cell_width, cell_height,
                               boxstyle="round,pad=0.01",
                               edgecolor='gray', facecolor='white' if row_idx < 3 else '#f0f0f0', 
                               linewidth=1, transform=ax1.transAxes)
        ax1.add_patch(rect)
        ax1.text(0.05 + col_idx*cell_width + cell_width/2, y_pos + cell_height/2, value,
                ha='center', va='center', fontsize=8, transform=ax1.transAxes)

ax1.text(0.5, 0.05, 'M routes × N criteria', ha='center', va='bottom', 
        fontsize=10, style='italic', transform=ax1.transAxes,
        bbox=dict(boxstyle='round,pad=0.5', facecolor='#fff9e6', alpha=0.8))

# ============================================================================
# STEP 2: Vector Normalization
# ============================================================================
ax2 = fig.add_subplot(gs[0, 1])
ax2.axis('off')

step2_title = "STEP 2: Vector Normalization"
ax2.text(0.5, 0.95, step2_title, ha='center', va='top', fontsize=14, fontweight='bold',
         transform=ax2.transAxes, bbox=dict(boxstyle='round,pad=0.8',
         facecolor='#e74c3c', edgecolor='black', linewidth=2, alpha=0.9), color='white')

# Formula
formula_text = r"$n_{ij} = \frac{x_{ij}}{\sqrt{\sum_{i=1}^{m} x_{ij}^{2}}}$"
ax2.text(0.5, 0.75, formula_text, ha='center', va='center', fontsize=16, 
        transform=ax2.transAxes, bbox=dict(boxstyle='round,pad=1', 
        facecolor='#ecf0f1', edgecolor='black', linewidth=2))

# Explanation
explanation = ("Normalize each column by dividing by\n"
              "the Euclidean norm (magnitude) of that column\n\n"
              "Purpose: Scale all criteria to [0,1] range\n"
              "Impact: Makes different units comparable")
ax2.text(0.5, 0.35, explanation, ha='center', va='center', fontsize=10,
        transform=ax2.transAxes, style='italic',
        bbox=dict(boxstyle='round,pad=0.8', facecolor='#fff9e6', alpha=0.8))

# ============================================================================
# STEP 3: Apply Weights
# ============================================================================
ax3 = fig.add_subplot(gs[1, 0])
ax3.axis('off')

step3_title = "STEP 3: Apply Weights & Criteria Types"
ax3.text(0.5, 0.95, step3_title, ha='center', va='top', fontsize=14, fontweight='bold',
         transform=ax3.transAxes, bbox=dict(boxstyle='round,pad=0.8',
         facecolor='#27ae60', edgecolor='black', linewidth=2, alpha=0.9), color='white')

# Weighted formula
weighted_formula = r"$v_{ij} = w_j \times n_{ij}$"
ax3.text(0.5, 0.80, weighted_formula, ha='center', va='center', fontsize=16,
        transform=ax3.transAxes, bbox=dict(boxstyle='round,pad=1',
        facecolor='#ecf0f1', edgecolor='black', linewidth=2))

# Weights for our criteria
criteria_info = [
    ('Daily Ridership', '30%', 'Benefit (↑)', '#3498db'),
    ('Avg Distance', '25%', 'Cost (↓)', '#e74c3c'),
    ('Elevation Gain', '25%', 'Cost (↓)', '#e74c3c'),
    ('Equity Index', '20%', 'Benefit (↑)', '#3498db'),
]

y_pos = 0.65
for criterion, weight, criterion_type, color in criteria_info:
    # Weight box
    rect = FancyBboxPatch((0.05, y_pos - 0.08), 0.9, 0.12,
                          boxstyle="round,pad=0.01",
                          edgecolor='black', facecolor=color, linewidth=2,
                          transform=ax3.transAxes, alpha=0.3)
    ax3.add_patch(rect)
    
    ax3.text(0.10, y_pos - 0.02, criterion, ha='left', va='center', 
            fontsize=10, fontweight='bold', transform=ax3.transAxes)
    ax3.text(0.75, y_pos - 0.02, f"{weight}", ha='center', va='center',
            fontsize=11, fontweight='bold', transform=ax3.transAxes,
            bbox=dict(boxstyle='round,pad=0.3', facecolor=color, alpha=0.8))
    ax3.text(0.90, y_pos - 0.02, criterion_type, ha='right', va='center',
            fontsize=9, style='italic', transform=ax3.transAxes)
    
    y_pos -= 0.15

# ============================================================================
# STEP 4: Ideal Solutions
# ============================================================================
ax4 = fig.add_subplot(gs[1, 1])
ax4.axis('off')

step4_title = "STEP 4: Ideal & Negative-Ideal Solutions"
ax4.text(0.5, 0.95, step4_title, ha='center', va='top', fontsize=14, fontweight='bold',
         transform=ax4.transAxes, bbox=dict(boxstyle='round,pad=0.8',
         facecolor='#f39c12', edgecolor='black', linewidth=2, alpha=0.9), color='white')

# Ideal solution
ax4.text(0.25, 0.80, "Ideal Solution (A*)", ha='center', va='center', 
        fontsize=11, fontweight='bold', transform=ax4.transAxes,
        bbox=dict(boxstyle='round,pad=0.6', facecolor='#2ecc71', alpha=0.8, linewidth=2))

ideal_text = ("Best values for each criterion:\n"
             "• MAX for benefit criteria\n"
             "• MIN for cost criteria")
ax4.text(0.25, 0.55, ideal_text, ha='center', va='center', fontsize=9,
        transform=ax4.transAxes, bbox=dict(boxstyle='round,pad=0.5', 
        facecolor='#ecf0f1', alpha=0.8))

# Negative-ideal solution
ax4.text(0.75, 0.80, "Negative-Ideal Solution (A⁻)", ha='center', va='center',
        fontsize=11, fontweight='bold', transform=ax4.transAxes,
        bbox=dict(boxstyle='round,pad=0.6', facecolor='#e74c3c', alpha=0.8, linewidth=2))

neg_ideal_text = ("Worst values for each criterion:\n"
                 "• MIN for benefit criteria\n"
                 "• MAX for cost criteria")
ax4.text(0.75, 0.55, neg_ideal_text, ha='center', va='center', fontsize=9,
        transform=ax4.transAxes, bbox=dict(boxstyle='round,pad=0.5',
        facecolor='#ecf0f1', alpha=0.8))

# Arrow showing concept
arrow = FancyArrowPatch((0.35, 0.70), (0.65, 0.70),
                       arrowstyle='<->', mutation_scale=30, linewidth=3,
                       color='black', transform=ax4.transAxes)
ax4.add_patch(arrow)

ax4.text(0.5, 0.73, "Distance Metric", ha='center', va='bottom', fontsize=10,
        fontweight='bold', transform=ax4.transAxes)

# ============================================================================
# STEP 5: Calculate Distances & TOPSIS Score
# ============================================================================
ax5 = fig.add_subplot(gs[2, :])
ax5.axis('off')

step5_title = "STEP 5: Calculate Distances & TOPSIS Score"
ax5.text(0.5, 0.95, step5_title, ha='center', va='top', fontsize=14, fontweight='bold',
         transform=ax5.transAxes, bbox=dict(boxstyle='round,pad=0.8',
         facecolor='#9b59b6', edgecolor='black', linewidth=2, alpha=0.9), color='white')

# Three formulas in a row
formula_positions = [0.17, 0.5, 0.83]
formulas = [
    (r"$D^+ = \sqrt{\sum_{j=1}^{n} (v_{ij} - v_j^*)^2}$", "Distance to Ideal"),
    (r"$D^- = \sqrt{\sum_{j=1}^{n} (v_{ij} - v_j^-)^2}$", "Distance to Neg-Ideal"),
    (r"$S_i = \frac{D_i^-}{D_i^+ + D_i^-}$", "TOPSIS Score [0,1]")
]

for x_pos, (formula, label) in zip(formula_positions, formulas):
    ax5.text(x_pos, 0.75, formula, ha='center', va='center', fontsize=14,
            transform=ax5.transAxes, bbox=dict(boxstyle='round,pad=0.8',
            facecolor='#ecf0f1', edgecolor='black', linewidth=2))
    ax5.text(x_pos, 0.55, label, ha='center', va='center', fontsize=10,
            fontweight='bold', transform=ax5.transAxes, style='italic')

# Ranking interpretation
ax5.text(0.5, 0.35, "Ranking Interpretation", ha='center', va='top', fontsize=12,
        fontweight='bold', transform=ax5.transAxes)

ranking_text = ("Score = 1 → Perfect (closest to ideal)")
ax5.text(0.5, 0.28, ranking_text, ha='center', va='top', fontsize=10,
        transform=ax5.transAxes, bbox=dict(boxstyle='round,pad=0.5',
        facecolor='#2ecc71', alpha=0.7, linewidth=2))

ranking_text2 = ("Score = 0 → Worst (closest to negative-ideal)")
ax5.text(0.5, 0.18, ranking_text2, ha='center', va='top', fontsize=10,
        transform=ax5.transAxes, bbox=dict(boxstyle='round,pad=0.5',
        facecolor='#e74c3c', alpha=0.7, linewidth=2))

ranking_text3 = ("Routes are ranked by TOPSIS score (highest to lowest)")
ax5.text(0.5, 0.08, ranking_text3, ha='center', va='top', fontsize=10,
        transform=ax5.transAxes, style='italic',
        bbox=dict(boxstyle='round,pad=0.5', facecolor='#fff9e6', alpha=0.8))

plt.savefig('topsis_methodology_slide.png', dpi=300, bbox_inches='tight', facecolor='white')
print("✓ TOPSIS Methodology slide saved as 'topsis_methodology_slide.png'")
plt.show()

# Print summary
print("\n" + "=" * 80)
print("TOPSIS METHODOLOGY - PRESENTATION SUMMARY")
print("=" * 80)
print("\nKey Points to Highlight:\n")
print("1. DECISION MATRIX (M×N)")
print("   - M routes (194 total)")
print("   - N criteria (4 in base model, 5 with GHG)")
print("")
print("2. VECTOR NORMALIZATION")
print("   - Scales values to [0,1] range")
print("   - Makes different units comparable (km vs trips vs meters)")
print("")
print("3. WEIGHTING")
print("   - Reflects decision-maker priorities")
print("   - For BEB: Ridership (30%) > Distance (25%) = Elevation (25%) > Equity (20%)")
print("   - Can adjust weights for sensitivity analysis")
print("")
print("4. IDEAL SOLUTIONS")
print("   - Ideal: Best possible outcome for all criteria")
print("   - Negative-Ideal: Worst possible outcome for all criteria")
print("")
print("5. DISTANCE & RANKING")
print("   - Calculates Euclidean distance from each route to both solutions")
print("   - TOPSIS Score = relative proximity to ideal solution")
print("   - Routes ranked by score (highest = best priority)")
print("\n" + "=" * 80)
