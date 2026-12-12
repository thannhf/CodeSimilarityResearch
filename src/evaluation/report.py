"""III.9: table export (CSV, LaTeX, Markdown) and the results summary."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

LATEX_ESCAPES = {"&": r"\&", "%": r"\%", "_": r"\_", "#": r"\#", "$": r"\$"}


def _escape(text: str) -> str:
    return "".join(LATEX_ESCAPES.get(char, char) for char in text)


def _format(value, digits: int) -> str:
    if isinstance(value, float):
        return "" if pd.isna(value) else f"{value:.{digits}f}"
    return str(value)


def to_latex(table: pd.DataFrame, caption: str, label: str, digits: int = 3) -> str:
    columns = "l" * table.select_dtypes(exclude="number").shape[1] + "r" * table.select_dtypes("number").shape[1]
    ordered = pd.concat([table.select_dtypes(exclude="number"), table.select_dtypes("number")], axis=1)
    lines = [r"\begin{table}[ht]", r"\centering", rf"\caption{{{_escape(caption)}}}", rf"\label{{{label}}}",
             rf"\begin{{tabular}}{{{columns}}}", r"\hline",
             " & ".join(_escape(str(c)) for c in ordered.columns) + r" \\", r"\hline"]
    for _, row in ordered.iterrows():
        lines.append(" & ".join(_escape(_format(v, digits)) for v in row) + r" \\")
    lines += [r"\hline", r"\end{tabular}", r"\end{table}", ""]
    return "\n".join(lines)


def to_markdown(table: pd.DataFrame, digits: int = 3) -> str:
    header = "| " + " | ".join(map(str, table.columns)) + " |"
    divider = "| " + " | ".join("---" for _ in table.columns) + " |"
    body = ["| " + " | ".join(_format(v, digits) for v in row) + " |" for row in table.itertuples(index=False)]
    return "\n".join([header, divider, *body])


def save_table(table: pd.DataFrame, directory: Path, name: str, caption: str) -> None:
    """Write name.csv and name.tex so the same numbers feed spreadsheets and the paper."""
    directory.mkdir(parents=True, exist_ok=True)
    table.to_csv(directory / f"{name}.csv", index=False, float_format="%.6g")
    (directory / f"{name}.tex").write_text(to_latex(table, caption, f"tab:{name}"), encoding="utf-8")
