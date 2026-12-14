"""Build a downloadable Excel report from the analysis results."""

from __future__ import annotations

import io

import pandas as pd

from .scraper import PageData


def _rows(items: list) -> pd.DataFrame:
    return pd.DataFrame({"Item": items or ["-"]})


def build_excel(page: PageData, analysis: dict, comparison: dict | None = None) -> bytes:
    overview = pd.DataFrame(
        [
            ("URL", page.url),
            ("SEO score", analysis.get("seo_score")),
            ("Summary", analysis.get("summary")),
            ("Primary keyword", analysis.get("primary_keyword")),
            ("Current title", page.title),
            ("Optimised title", analysis.get("optimised_title")),
            ("Current meta description", page.meta_description),
            ("Optimised meta description", analysis.get("optimised_meta_description")),
            ("Word count", page.word_count),
            ("Images missing alt text", f"{page.images_missing_alt} / {page.images_total}"),
            ("Internal links", page.internal_links),
            ("External links", page.external_links),
        ],
        columns=["Metric", "Value"],
    )

    buffer = io.BytesIO()
    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        overview.to_excel(writer, sheet_name="Overview", index=False)
        _rows(analysis.get("suggested_keywords")).to_excel(writer, sheet_name="Keywords", index=False)
        _rows(analysis.get("missing_keywords")).to_excel(writer, sheet_name="Missing Keywords", index=False)
        _rows(analysis.get("recommendations")).to_excel(writer, sheet_name="Recommendations", index=False)
        issues = (analysis.get("heading_issues") or []) + (analysis.get("content_issues") or [])
        _rows(issues).to_excel(writer, sheet_name="Issues", index=False)
        if comparison:
            for key, sheet in [
                ("content_gaps", "Content Gaps"),
                ("keyword_gaps", "Keyword Gaps"),
                ("action_plan", "Action Plan"),
            ]:
                _rows(comparison.get(key)).to_excel(writer, sheet_name=sheet, index=False)

        for ws in writer.sheets.values():
            from openpyxl.styles import Font, PatternFill
            for row in ws.iter_rows():
                for cell in row:
                    if isinstance(cell.value, str) and cell.value.lstrip().startswith(('=', '+', '-', '@')):
                        cell.value = "'" + cell.value
                        cell.data_type = 's'
            for cell in ws[1]:
                cell.font = Font(bold=True, color='FFFFFF')
                cell.fill = PatternFill('solid', fgColor='155E75')
            ws.freeze_panes = 'A2'
            ws.auto_filter.ref = ws.dimensions
            for col in ws.columns:
                width = max(len(str(c.value or "")) for c in col)
                ws.column_dimensions[col[0].column_letter].width = min(max(width + 2, 12), 90)
    return buffer.getvalue()
