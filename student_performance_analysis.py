"""Analyze student performance from a CSV file."""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Sequence

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


IDENTIFIER_COLUMNS = {"Student_ID", "Name"}
GRADE_THRESHOLDS = (
    (90, "A"),
    (80, "B"),
    (70, "C"),
    (60, "D"),
)


def load_student_data(csv_path: Path | str) -> tuple[pd.DataFrame, list[str]]:
    """Load CSV data and identify subject score columns."""
    path = Path(csv_path)
    if not path.is_file():
        raise FileNotFoundError(f"CSV file not found: {path}")

    data = pd.read_csv(path)
    if data.empty:
        raise ValueError("The CSV file contains no student records.")

    missing_identifier_columns = IDENTIFIER_COLUMNS - set(data.columns)
    if missing_identifier_columns:
        missing = ", ".join(sorted(missing_identifier_columns))
        raise ValueError(f"Missing required column(s): {missing}")

    subject_columns = [
        column
        for column in data.columns
        if column not in IDENTIFIER_COLUMNS
    ]
    if not subject_columns:
        raise ValueError("The CSV file must contain at least one subject score column.")

    for column in subject_columns:
        raw_values = data[column]
        converted_values = pd.to_numeric(raw_values, errors="coerce")
        invalid_count = int(
            (converted_values.isna() & raw_values.notna()).sum()
        )
        if invalid_count:
            raise ValueError(
                f"Column '{column}' contains {invalid_count} invalid score(s)."
            )
        data[column] = converted_values

    return data, subject_columns


def calculate_grades(average_scores: pd.Series) -> pd.Series:
    """Convert average scores into letter grades."""
    grades = pd.Series("N/A", index=average_scores.index, dtype="object")
    valid_scores = average_scores.notna()
    valid_averages = average_scores.loc[valid_scores]
    grades.loc[valid_scores] = np.select(
        [
            valid_averages >= threshold
            for threshold, _ in GRADE_THRESHOLDS
        ],
        [grade for _, grade in GRADE_THRESHOLDS],
        default="F",
    )
    return grades


def analyze_students(
    data: pd.DataFrame, subject_columns: Sequence[str]
) -> tuple[pd.DataFrame, pd.DataFrame, dict[str, object]]:
    """Calculate averages, grades, missing-value counts, and insights."""
    scores = data.loc[:, subject_columns].to_numpy(dtype=float)
    valid_counts = np.sum(~np.isnan(scores), axis=1)
    averages = np.divide(
        np.nansum(scores, axis=1),
        valid_counts,
        out=np.full(len(data), np.nan),
        where=valid_counts != 0,
    )
    averages = pd.Series(averages, index=data.index, name="Average")

    report = data.copy()
    report["Average"] = averages.round(2)
    report["Grade"] = calculate_grades(averages)

    missing_values = data.loc[:, subject_columns].isna().sum().to_frame(
        name="Missing Count"
    )
    missing_values["Missing %"] = (
        missing_values["Missing Count"] / len(data) * 100
    ).round(2)

    valid_averages = averages.dropna()
    subject_averages = data.loc[:, subject_columns].mean()
    insights: dict[str, object] = {
        "student_count": len(data),
        "subject_count": len(subject_columns),
        "missing_score_count": int(data.loc[:, subject_columns].isna().sum().sum()),
        "average_score": float(valid_averages.mean()) if not valid_averages.empty else None,
        "top_student": (
            data.loc[valid_averages.idxmax(), "Name"] if not valid_averages.empty else None
        ),
        "top_score": (
            float(valid_averages.max()) if not valid_averages.empty else None
        ),
        "strongest_subject": (
            subject_averages.idxmax() if subject_averages.notna().any() else None
        ),
        "strongest_subject_average": (
            float(subject_averages.max()) if subject_averages.notna().any() else None
        ),
        "lowest_subject": (
            subject_averages.idxmin() if subject_averages.notna().any() else None
        ),
        "lowest_subject_average": (
            float(subject_averages.min()) if subject_averages.notna().any() else None
        ),
        "students_below_60": int((valid_averages < 60).sum()),
    }
    return report, missing_values, insights


def create_charts(
    report: pd.DataFrame,
    subject_columns: Sequence[str],
    missing_values: pd.DataFrame,
    output_dir: Path,
) -> None:
    """Create and save basic performance charts."""
    output_dir.mkdir(parents=True, exist_ok=True)

    valid_averages = report["Average"].dropna()
    if not valid_averages.empty:
        fig, axis = plt.subplots(figsize=(8, 5))
        axis.hist(valid_averages, bins=min(10, len(valid_averages)), color="#2A7F62")
        axis.set_title("Distribution of Student Averages")
        axis.set_xlabel("Average score")
        axis.set_ylabel("Number of students")
        fig.tight_layout()
        fig.savefig(output_dir / "average_distribution.png", dpi=150)
        plt.close(fig)

    subject_averages = report.loc[:, subject_columns].mean()
    fig, axis = plt.subplots(figsize=(8, 5))
    axis.bar(subject_averages.index, subject_averages.values, color="#3B82F6")
    axis.set_title("Average Score by Subject")
    axis.set_xlabel("Subject")
    axis.set_ylabel("Average score")
    axis.tick_params(axis="x", rotation=30)
    fig.tight_layout()
    fig.savefig(output_dir / "subject_averages.png", dpi=150)
    plt.close(fig)

    fig, axis = plt.subplots(figsize=(8, 5))
    axis.bar(
        missing_values.index,
        missing_values["Missing Count"],
        color="#F59E0B",
    )
    axis.set_title("Missing Scores by Subject")
    axis.set_xlabel("Subject")
    axis.set_ylabel("Missing score count")
    axis.tick_params(axis="x", rotation=30)
    fig.tight_layout()
    fig.savefig(output_dir / "missing_values.png", dpi=150)
    plt.close(fig)


def build_summary(insights: dict[str, object], missing_values: pd.DataFrame) -> str:
    """Build a readable text summary of the analysis."""
    average_score = insights["average_score"]
    average_text = "N/A" if average_score is None else f"{average_score:.2f}"
    top_student = insights["top_student"] or "N/A"
    top_score = insights["top_score"]
    top_score_text = "N/A" if top_score is None else f"{top_score:.2f}"

    lines = [
        "STUDENT PERFORMANCE SUMMARY",
        "=" * 28,
        f"Students analyzed: {insights['student_count']}",
        f"Subjects analyzed: {insights['subject_count']}",
        f"Overall average: {average_text}",
        f"Top student: {top_student} ({top_score_text})",
        (
            f"Strongest subject: {insights['strongest_subject']} "
            f"({insights['strongest_subject_average']:.2f})"
            if insights["strongest_subject"] is not None
            else "Strongest subject: N/A"
        ),
        (
            f"Lowest subject: {insights['lowest_subject']} "
            f"({insights['lowest_subject_average']:.2f})"
            if insights["lowest_subject"] is not None
            else "Lowest subject: N/A"
        ),
        f"Students below 60: {insights['students_below_60']}",
        f"Missing scores: {insights['missing_score_count']}",
        "",
        "MISSING VALUES BY SUBJECT",
        "-" * 24,
    ]
    for subject, row in missing_values.iterrows():
        lines.append(
            f"{subject}: {int(row['Missing Count'])} missing "
            f"({row['Missing %']:.2f}%)"
        )
    return "\n".join(lines)


def run_analysis(csv_path: Path | str, output_dir: Path | str) -> Path:
    """Run the complete analysis and write reports and charts."""
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    data, subject_columns = load_student_data(csv_path)
    report, missing_values, insights = analyze_students(data, subject_columns)

    report.to_csv(output_path / "student_report.csv", index=False)
    missing_values.to_csv(output_path / "missing_values.csv")
    create_charts(report, subject_columns, missing_values, output_path)

    summary = build_summary(insights, missing_values)
    (output_path / "summary.txt").write_text(summary + "\n", encoding="utf-8")
    print(summary)
    print(f"\nReports and charts saved in: {output_path.resolve()}")
    return output_path


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Analyze student performance from a CSV file."
    )
    parser.add_argument(
        "--input",
        type=Path,
        default=Path("student_scores.csv"),
        help="CSV input file (default: student_scores.csv)",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("output"),
        help="Directory for reports and charts (default: output)",
    )
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> int:
    args = parse_args(argv)
    try:
        run_analysis(args.input, args.output)
    except (FileNotFoundError, ValueError) as error:
        print(f"Error: {error}")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
