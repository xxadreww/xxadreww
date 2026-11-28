import os
import json
import math
import urllib.request
from datetime import datetime, timezone

USERNAME = os.environ.get("GITHUB_USER", "xxadreww")
TOKEN = os.environ["GITHUB_TOKEN"]
API_URL = "https://api.github.com/graphql"


def graphql(query, variables):
    data = json.dumps({"query": query, "variables": variables}).encode("utf-8")
    req = urllib.request.Request(
        API_URL,
        data=data,
        headers={
            "Authorization": f"bearer {TOKEN}",
            "Content-Type": "application/json",
            "User-Agent": "github-stats-generator",
        },
    )
    with urllib.request.urlopen(req) as resp:
        res = json.loads(resp.read().decode("utf-8"))
        if "errors" in res:
            raise RuntimeError(res["errors"])
        return res["data"]


def get_contributions(from_iso, to_iso):
    query = """
    query($user: String!, $from: DateTime!, $to: DateTime!) {
      user(login: $user) {
        contributionsCollection(from: $from, to: $to) {
          contributionCalendar {
            totalContributions
          }
        }
      }
    }
    """
    data = graphql(query, {"user": USERNAME, "from": from_iso, "to": to_iso})
    return data["user"]["contributionsCollection"]["contributionCalendar"]["totalContributions"]


def get_years():
    query = """
    query($user: String!) {
      user(login: $user) {
        contributionsCollection {
          contributionYears
        }
      }
    }
    """
    data = graphql(query, {"user": USERNAME})
    return data["user"]["contributionsCollection"]["contributionYears"]


def build_ring(cx, cy, r, value, goal, color, track_color, label):
    circ = 2 * math.pi * r
    pct = min(1.0, value / goal) if goal > 0 else 0
    if value > 0 and pct < 0.04:
        pct = 0.04
    offset = circ * (1 - pct)

    return f"""
    <circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{track_color}" stroke-width="11"/>
    <circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{color}" stroke-width="11"
            stroke-linecap="round" stroke-dasharray="{circ:.2f}" stroke-dashoffset="{offset:.2f}"
            transform="rotate(-90 {cx} {cy})"/>
    <text x="{cx}" y="{cy + 4}" text-anchor="middle" fill="#ffffff"
          font-family="'Segoe UI', system-ui, -apple-system, sans-serif" font-size="28" font-weight="700">{value}</text>
    <text x="{cx}" y="{cy + 26}" text-anchor="middle" fill="#a78bfa"
          font-family="ui-monospace, 'Cascadia Code', monospace" font-size="11.5" font-weight="600" letter-spacing="1.2">{label}</text>
    """


def main():
    now = datetime.now(timezone.utc)
    current_year = now.year

    years = get_years()
    total_all = 0
    year_total = 0

    for y in years:
        count = get_contributions(f"{y}-01-01T00:00:00Z", f"{y}-12-31T23:59:59Z")
        total_all += count
        if y == current_year:
            year_total = count

    month_start = f"{current_year}-{now.month:02d}-01T00:00:00Z"
    month_end = now.strftime("%Y-%m-%dT%H:%M:%SZ")
    month_total = get_contributions(month_start, month_end)

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 840 190" width="840" height="190">
  <!-- Card 1: Total -->
  <rect x="2" y="2" width="264" height="186" rx="18" fill="#130f1c" stroke="#4c3a69" stroke-width="1.5"/>
  {build_ring(134, 95, 56, total_all, 500, "#a855f7", "#261b3a", "TOTAL")}

  <!-- Card 2: Year -->
  <rect x="288" y="2" width="264" height="186" rx="18" fill="#130f1c" stroke="#4c3a69" stroke-width="1.5"/>
  {build_ring(420, 95, 56, year_total, 200, "#ec4899", "#331a2d", str(current_year))}

  <!-- Card 3: Month -->
  <rect x="574" y="2" width="264" height="186" rx="18" fill="#130f1c" stroke="#4c3a69" stroke-width="1.5"/>
  {build_ring(706, 95, 56, month_total, 30, "#c084fc", "#291d3d", "MES")}
</svg>
"""

    os.makedirs("assets", exist_ok=True)
    with open("assets/stats.svg", "w", encoding="utf-8") as f:
        f.write(svg)


if __name__ == "__main__":
    main()
