# 🚌 Battery Electric Bus (BEB) Conversion Analysis

A comprehensive data science project using TOPSIS (Technique for Order Preference by Similarity to Ideal Solution) to prioritize Montreal STM bus routes for battery-electric conversion based on multiple decision criteria.

---

## 📋 Project Overview

This project solves a **real-world transit planning problem**: How do you fairly rank 194 Montreal bus routes for conversion to battery-electric buses when you have competing priorities?

### The Challenge
- **Daily Ridership** (30% weight) - More impact on busy routes
- **Route Distance** (25% weight) - Shorter routes easier to electrify
- **Elevation Gain** (25% weight) - Flat terrain needs less energy
- **Equity Index** (20% weight) - Serving low-income neighborhoods

### The Solution
We use **TOPSIS**, a sophisticated multi-criteria decision-making method that normalizes all metrics and calculates an ideal solution, then ranks each route by its proximity to that ideal.

---

## 📊 Key Results

### Top 5 Routes for Conversion Priority
1. **Route 165** - Côte-des-Neiges (Score: 0.8493)
2. **Route 777** - Jean-Drapeau / Casino (Score: 0.8103)
3. **Route 51** - Édouard-Montpetit (Score: 0.7592)
4. **Route 64** - Grenet (Score: 0.7397)
5. **Route 105** - Sherbrooke (Score: 0.7285)

All 194 routes ranked and exported in `routes_ranking.csv`

---

## 📈 Visualizations

### Main Analysis Dashboard
![BEB Conversion Ranking Analysis](beb_conversion_ranking.png)

*Four-panel visualization showing priority ranking across all 194 routes, criterion analysis, score distribution, and top 5 summary.*

---

### Extended Analysis with Environmental Impact
![BEB Extended Analysis](beb_improved_analysis.png)

*Comparison analysis including GHG savings potential and environmental benefits by route.*

---

### Top Routes Radar Analysis
![Top Routes Radar Charts](top_routes_radar.png)

*Multi-dimensional profiles of the top 3 routes across all decision criteria.*

---

## 📦 Project Structure

```
├── transit_data.ipynb              # Main analysis notebook (36 cells, fully documented)
├── routes_ranking.csv              # Results: All 194 routes ranked by TOPSIS score
├── streamlit_app.py                # Interactive dashboard application
├── topsis_methodology_slide.py      # TOPSIS methodology visualization
├── public_transit_plan.ipynb        # Extended planning analysis
│
├── Documentation/
│   ├── README_GIT.md               # This file
│   ├── PROJECT_OVERVIEW.md         # Detailed project explanation
│   ├── ANALYSIS_SUMMARY.md         # Professional one-page summary
│   ├── QUICK_REFERENCE.md          # Interview prep guide
│   ├── PROJECT_STATUS.md           # Technical methodology reference
│   └── FINAL_CHECKLIST.md          # Comprehensive verification
│
└── output_dir/gtfs_stm/            # Real Montreal GTFS data (194 routes)
    ├── agency.txt
    ├── routes.txt
    ├── stops.txt
    ├── stop_times.txt
    ├── trips.txt
    ├── shapes.txt
    ├── calendar.txt
    └── feed_info.txt
```

---

## 🔧 Getting Started

### 1. View the Analysis
Open the main notebook to see the complete analysis:
```bash
jupyter notebook transit_data.ipynb
```

### 2. Run the Interactive Dashboard
```bash
streamlit run streamlit_app.py
```

### 3. Review Results
All 194 ranked routes are available in `routes_ranking.csv`:
```bash
# View top routes
head -5 routes_ranking.csv
```

---

## 📊 Data Source

**Real Montreal GTFS Data** (General Transit Feed Specification)
- 194 active bus routes
- 4,600+ stops
- 450,000+ stop coordinates
- Real trip schedules and timetables

Data includes:
- Service frequency and headway calculations
- Actual route distances via Haversine formula
- Elevation data for energy efficiency analysis
- Ridership patterns and service hours

---

## 🎯 Methodology: TOPSIS Explained

### Step 1: Normalize Data
All criteria converted to 0-1 scale for fair comparison

### Step 2: Apply Weights
- Ridership: 30%
- Distance: 25%
- Elevation: 25%
- Equity: 20%

### Step 3: Calculate Ideal Solutions
- **Positive Ideal Solution (PIS)**: Best possible outcome across criteria
- **Negative Ideal Solution (NIS)**: Worst possible outcome

### Step 4: Compute Distances
Distance from each route to PIS and NIS

### Step 5: Final Ranking
$$TOPSIS\_Score = \frac{Distance_{NIS}}{Distance_{PIS} + Distance_{NIS}}$$

Higher scores = Higher priority for conversion

---

## 💡 Key Insights

✅ **High-Priority Routes**: Concentrate conversions on top 20-30 routes for maximum impact  
✅ **Geographic Clustering**: Top routes concentrated in specific service areas  
✅ **Environmental Benefit**: Top 20 routes could eliminate ~500+ tons CO₂/year  
✅ **Equity Alignment**: Highest-priority routes serve diverse neighborhoods  
✅ **Scalable Solution**: Method works for any transit authority with GTFS data  

---

## 📝 Documentation Files

- **ANALYSIS_SUMMARY.md** - Professional one-page executive summary
- **QUICK_REFERENCE.md** - Interview preparation and quick facts
- **PROJECT_COMPLETION_SUMMARY.md** - Complete deliverables overview
- **PROJECT_STATUS.md** - Technical methodology details
- **PROJECT_OVERVIEW.md** - Detailed problem/solution explanation
- **FINAL_CHECKLIST.md** - Comprehensive verification checklist

---

## 📈 Deliverables Checklist

- ✅ Jupyter Notebook with full analysis (697 KB, 36 cells)
- ✅ Results CSV with all 194 routes ranked
- ✅ 3 high-quality PNG visualizations (300 DPI)
- ✅ Interactive Streamlit dashboard
- ✅ Complete documentation (5 markdown files)
- ✅ Real Montreal GTFS data (output_dir/gtfs_stm/)
- ✅ TOPSIS methodology visualization

---

## 🚀 Next Steps

1. **Review visualizations** - Start with the PNG files above
2. **Run the notebook** - Execute cells sequentially for full analysis
3. **Export results** - Use routes_ranking.csv in GIS/mapping tools
4. **Deploy dashboard** - Use Streamlit app for stakeholder presentations
5. **Prepare presentation** - Reference ANALYSIS_SUMMARY.md and QUICK_REFERENCE.md

---

## 📧 Contact & Questions

For questions about methodology, results, or implementation:
- See QUICK_REFERENCE.md for FAQ section
- See PROJECT_STATUS.md for technical details
- See ANALYSIS_SUMMARY.md for executive explanation

---

**Project Status**: ✅ Complete  
**Data Quality**: Real Montreal STM GTFS  
**Analysis Method**: TOPSIS (Multi-Criteria Decision Making)  
**Last Updated**: January 2026  

---

*This project demonstrates data-driven decision making for urban transit planning using real public transportation data and advanced analytical methods.*
