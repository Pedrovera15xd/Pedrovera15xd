
import json
import os
import urllib.request
from pathlib import Path
from datetime import date

USERNAME = "Pedrovera15xd"
TOKEN = os.environ["GITHUB_TOKEN"]

# Retrieve real contribution data from GitHub.
query = """
query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks {
          contributionDays {
            date
            weekday
            contributionCount
            contributionLevel
          }
        }
      }
    }
  }
}
"""

payload = json.dumps({
    "query": query,
    "variables": {"login": USERNAME}
}).encode("utf-8")

request = urllib.request.Request(
    "https://api.github.com/graphql",
    data=payload,
    headers={
        "Authorization": f"Bearer {TOKEN}",
        "Content-Type": "application/json",
        "User-Agent": "Event-Horizon"
    }
)

with urllib.request.urlopen(request, timeout=30) as response:
    result = json.load(response)

if result.get("errors"):
    raise RuntimeError(result["errors"])

calendar = result["data"]["user"][
    "contributionsCollection"
]["contributionCalendar"]

weeks = calendar["weeks"]
total = calendar["totalContributions"]

# Event Horizon color palette.
colors = {
    "NONE": "#21262D",
    "FIRST_QUARTILE": "#52252E",
    "SECOND_QUARTILE": "#853342",
    "THIRD_QUARTILE": "#BC4659",
    "FOURTH_QUARTILE": "#F07888"
}

cell_size = 13
spacing = 17
start_x = 24
start_y = 50

cells = []
labels = []
previous_month = None

# Convert contribution data into SVG squares.
for column, week in enumerate(weeks):
    days = week["contributionDays"]

    if days:
        first_date = date.fromisoformat(days[0]["date"])
        month = first_date.strftime("%b")

        if month != previous_month:
            label_x = start_x + column * spacing

            labels.append(
                f'<text x="{label_x}" y="35" '
                f'fill="#A2ABB6" font-size="11">'
                f'{month}</text>'
            )

            previous_month = month

    for day in days:
        x = start_x + column * spacing
        y = start_y + day["weekday"] * spacing

        color = colors.get(
            day["contributionLevel"],
            colors["NONE"]
        )

        count = day["contributionCount"]

        cells.append(
            f'<rect x="{x}" y="{y}" '
            f'width="{cell_size}" height="{cell_size}" '
            f'rx="3" fill="{color}">'
            f'<title>{day["date"]}: '
            f'{count} contributions</title>'
            f'</rect>'
        )

width = max(960, start_x + len(weeks) * spacing + 24)
center = width / 2
travel = center - 44

# Generate the animated vector graphic.
svg = f"""
<svg xmlns="http://www.w3.org/2000/svg"
     width="{width}" height="200"
     viewBox="0 0 {width} 200">

  <defs>
    <radialGradient id="glow">
      <stop offset="0%" stop-color="#D95363"
            stop-opacity="0.6"/>
      <stop offset="100%" stop-color="#D95363"
            stop-opacity="0"/>
    </radialGradient>
  </defs>

  <style>
    text {{
      font-family: monospace;
    }}

    .black-hole {{
      animation: travel 14s ease-in-out infinite alternate;
    }}

    @keyframes travel {{
      from {{ transform: translateX(-{travel}px); }}
      to {{ transform: translateX({travel}px); }}
    }}

    @media (prefers-reduced-motion: reduce) {{
      .black-hole {{
        animation: none;
      }}
    }}
  </style>

  <rect width="{width}" height="200"
        rx="12" fill="#0D1117"/>

  {''.join(labels)}
  {''.join(cells)}

  <g transform="translate({center} 105)">
    <g class="black-hole">

      <circle r="40" fill="url(#glow)"/>

      <ellipse rx="32" ry="10"
               transform="rotate(-20)"
               fill="none"
               stroke="#D95363"
               stroke-width="3"/>

      <circle r="17"
              fill="#030405"
              stroke="#F5F5F5"
              stroke-width="2"/>

      <path d="M -30 11 Q 0 13 30 -11"
            fill="none"
            stroke="#F5CDD3"
            stroke-width="2"/>

    </g>
  </g>

  <text x="24" y="185"
        font-size="11" fill="#A2ABB6"
        letter-spacing="2">
    EVENT HORIZON
  </text>

  <text x="{width - 24}" y="185"
        text-anchor="end"
        font-size="11" fill="#A2ABB6">
    {total} contributions
  </text>

</svg>
"""

# Save the generated image.
output = (
    Path(__file__).resolve().parent.parent
    / "assets"
    / "contribution-graph.svg"
)

output.parent.mkdir(parents=True, exist_ok=True)
output.write_text(svg, encoding="utf-8")

print(f"Generated: {output}")
print(f"Total contributions: {total}")
