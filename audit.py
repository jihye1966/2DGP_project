"""Generate a Korean HTML development report from the current Git history."""

from collections import Counter
from datetime import date, datetime, timedelta
from pathlib import Path
import subprocess


ROOT = Path(__file__).resolve().parent
REPORT_PATH = ROOT / "git-audit-report.html"


def read_commit_dates() -> Counter[date]:
    result = subprocess.run(
        ["git", "log", "--format=%cI", "HEAD"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    dates = [
        datetime.fromisoformat(value).date()
        for value in result.stdout.splitlines()
        if value
    ]
    if not dates:
        raise RuntimeError("No commits were found in the current HEAD history.")
    return Counter(dates)


def build_chart(commit_counts: Counter[date], days: list[date]) -> str:
    width = 1120
    height = 390
    left = 60
    right = 18
    top = 34
    bottom = 56
    plot_width = width - left - right
    plot_height = height - top - bottom
    slot_width = plot_width / len(days)
    bar_width = min(22, slot_width * 0.62)
    maximum_count = max(commit_counts.values())
    chart_max = max(4, ((maximum_count + 3) // 4) * 4)
    elements = []

    for tick in range(5):
        value = round(chart_max * tick / 4)
        y = top + plot_height - plot_height * tick / 4
        elements.append(
            f'<line x1="{left}" y1="{y:.1f}" x2="{width - right}" '
            f'y2="{y:.1f}" class="grid"/>'
            f'<text x="{left - 12}" y="{y + 4:.1f}" class="axis" '
            f'text-anchor="end">{value}</text>'
        )

    for index, day in enumerate(days):
        count = commit_counts.get(day, 0)
        x = left + index * slot_width + (slot_width - bar_width) / 2
        bar_height = plot_height * count / chart_max
        y = top + plot_height - bar_height
        elements.append(
            f'<rect x="{x:.1f}" y="{y:.1f}" width="{bar_width:.1f}" '
            f'height="{bar_height:.1f}" rx="5" class="bar"/>'
        )
        if index % 3 == 0 or index == len(days) - 1:
            elements.append(
                f'<text x="{x + bar_width / 2:.1f}" '
                f'y="{top + plot_height + 27}" class="date-label" '
                f'text-anchor="middle">{day.month}/{day.day}</text>'
            )

    return (
        f'<svg viewBox="0 0 {width} {height}" role="img" '
        f'aria-label="날짜별 커밋 횟수 막대그래프">'
        + "".join(elements)
        + "</svg>"
    )


def build_report(commit_counts: Counter[date]) -> str:
    first_day = min(commit_counts)
    last_day = max(commit_counts)
    elapsed_days = (last_day - first_day).days
    calendar_days = elapsed_days + 1
    total_commits = sum(commit_counts.values())
    days = [
        first_day + timedelta(days=offset)
        for offset in range(calendar_days)
    ]
    chart = build_chart(commit_counts, days)

    return f"""<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Git 개발 통계 보고서</title>
<style>
  :root {{
    color-scheme: light;
    --ink: #17233c;
    --muted: #6f7d93;
  }}
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0;
    background: #f3f6fb;
    color: var(--ink);
    font-family: "Segoe UI", "Malgun Gothic", "Apple SD Gothic Neo", sans-serif;
    -webkit-font-smoothing: antialiased;
  }}
  .page {{ max-width: 1180px; margin: 0 auto; padding: 46px 32px 38px; }}
  .hero {{
    position: relative; overflow: hidden; border-radius: 22px;
    padding: 36px 42px; color: white;
    background: linear-gradient(118deg, #172b50 0%, #244b85 58%, #3479b7 100%);
    box-shadow: 0 16px 38px #1c3e7021;
  }}
  .hero:after {{
    content: ""; position: absolute; width: 330px; height: 330px; border-radius: 50%;
    right: -80px; top: -190px; border: 1px solid #ffffff25;
    box-shadow: 0 0 0 35px #ffffff0c, 0 0 0 72px #ffffff09;
  }}
  .eyebrow {{ font-size: 12px; letter-spacing: .16em; font-weight: 700; opacity: .76; }}
  h1 {{ margin: 12px 0 10px; font-size: 34px; letter-spacing: -.04em; }}
  .metrics {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 14px; margin: 18px 0; }}
  .metric, .card {{
    background: white; border: 1px solid #eaf0f7; border-radius: 16px;
    box-shadow: 0 5px 18px #203b6410;
  }}
  .metric {{ min-height: 112px; padding: 19px 21px; }}
  .metric-label {{ color: var(--muted); font-size: 12px; font-weight: 650; }}
  .metric-value {{ margin-top: 11px; font-size: 26px; font-weight: 750; letter-spacing: -.04em; }}
  .metric-value small {{ font-size: 14px; font-weight: 600; letter-spacing: 0; }}
  .card {{ padding: 25px 28px 20px; }}
  .section-head {{ display: flex; align-items: flex-end; justify-content: space-between; gap: 16px; }}
  h2 {{ margin: 0; font-size: 19px; letter-spacing: -.025em; }}
  .chart-wrap {{ margin-top: 14px; }}
  svg {{ width: 100%; height: auto; overflow: visible; }}
  .grid {{ stroke: #e9eef6; stroke-width: 1; }}
  .axis, .date-label {{ fill: #8a97aa; font-size: 11px; }}
  .bar {{ fill: #6e95f2; }}
  @media (max-width: 760px) {{
    .page {{ padding: 20px 14px; }}
    .hero {{ padding: 28px 24px; }}
    h1 {{ font-size: 28px; }}
    .metrics {{ grid-template-columns: repeat(2, 1fr); gap: 9px; }}
    .metric {{ padding: 15px; min-height: 96px; }}
    .metric-value {{ font-size: 23px; }}
    .card {{ padding: 20px 14px; }}
    .insights {{ grid-template-columns: 1fr; gap: 9px; }}
  }}
  @media print {{
    @page {{ size: A4 landscape; margin: 10mm; }}
    body {{ background: white; print-color-adjust: exact; -webkit-print-color-adjust: exact; }}
    .page {{ max-width: none; padding: 0; }}
    .hero, .metric, .card {{ box-shadow: none; }}
    .hero {{ padding: 23px 30px; }}
    .metrics {{ margin: 11px 0; }}
    .metric {{ min-height: 86px; padding: 13px 17px; }}
    .card {{ padding: 17px 22px 10px; }}
    .chart-wrap {{ margin-top: 5px; }}
  }}
</style>
</head>
<body>
<main class="page">
  <header class="hero">
    <div class="eyebrow">WEIRD FOREST · DEVELOPMENT SNAPSHOT</div>
    <h1>Git 개발 통계 보고서</h1>
  </header>
  <section class="metrics" aria-label="핵심 통계">
    <article class="metric"><div class="metric-label">개발 시작일 · 최초 커밋</div>
      <div class="metric-value">{first_day:%Y.%m.%d}</div></article>
    <article class="metric"><div class="metric-label">개발 기간</div>
      <div class="metric-value">{elapsed_days}<small>일 경과</small></div></article>
    <article class="metric"><div class="metric-label">총 커밋</div>
      <div class="metric-value">{total_commits}<small>회</small></div></article>
  </section>
  <section class="card" aria-labelledby="chart-title">
    <div class="section-head">
      <h2 id="chart-title">날짜별 커밋 횟수</h2>
    </div>
    <div class="chart-wrap">{chart}</div>
  </section>
</main>
</body>
</html>
"""


def main() -> None:
    commit_counts = read_commit_dates()
    report = build_report(commit_counts)
    REPORT_PATH.write_text(report, encoding="utf-8")
    print(f"Report generated: {REPORT_PATH.name}")
    print(f"Commits: {sum(commit_counts.values())}")
    print(f"First commit date: {min(commit_counts):%Y-%m-%d}")


if __name__ == "__main__":
    main()
