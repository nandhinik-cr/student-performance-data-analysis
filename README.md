# Student Performance Data Analysis

A Python application that loads student scores from CSV, calculates averages and
grades, identifies missing values, creates charts, and writes a concise summary.

## Project features

- Loads and validates a CSV dataset
- Calculates each student's average and letter grade
- Handles missing scores without dropping the student
- Reports missing values by subject
- Creates average-distribution, subject-average, and missing-value charts
- Saves a detailed CSV report and a text summary

## Dataset format

The CSV must contain `Student_ID` and `Name` columns plus at least one subject
score column:

```csv
Student_ID,Name,Math,Science,English
S001,Aarav Sharma,92,88,85
S002,Diya Patel,76,82,79
```

Blank score cells are treated as missing values. The sample file,
`student_scores.csv`, includes missing values for demonstration.

## Setup

```powershell
py -m pip install -r requirements.txt
```

## Run

```powershell
py student_performance_analysis.py --input student_scores.csv --output output
```

The output directory contains:

- `student_report.csv` - all student records with average and grade
- `missing_values.csv` - missing counts and percentages by subject
- `summary.txt` - key findings
- `average_distribution.png`
- `subject_averages.png`
- `missing_values.png`

## Test

```powershell
py -m unittest -v
```
