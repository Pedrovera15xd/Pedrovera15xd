
import json
import math
import os
import urllib.request
from datetime import date
from pathlib import Path

USERNAME = "Pedrovera15xd"
TOKEN = os.environ["GITHUB_TOKEN"]

# Retrieve GitHub contribution data.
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

request = urllib.request.Request(
    "https://api.github.com/graphql",
    data=json.dumps({
        "query": query,
        "variables": {"login": USERNAME}
    }).encode("utf-8"),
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

width = max(960, start_x + len(weeks) * spacing + 24)
height = 200

# Black hole animation settings.
DURATION = 14
RADIUS = 100
PULL = 0.9
SHRINK = 0.48

hole_y = start_y + 3 * spacing + cell_size / 2

left = -RADIUS
right = width + RADIUS
travel = right - left

cells = []
labels = []
animations = []
previous_month = None


# Calculate gravitational attraction for each square.
def gravity_keyframes(name, cx, cy):
    times = {0.0, 1.0}

    for offset in (
        -100, -80, -60, -40, -20,
        0, 20, 40, 60, 80, 100
    ):
        t = (cx + offset * RADIUS / 100 - left) / travel

        if 0 < t < 1:
            times.add(t)

    frames = []

    for t in sorted(times):
        hx = left + travel * t

        dx = hx - cx
        dy = hole_y - cy

        distance = math.hypot(dx, dy)

        # Stronger attraction at shorter distances.
        strength = max(0.0, 1 - distance / RADIUS)

        # Smooth gravitational transition.
        strength = strength * strength * (3 - 2 * strength)

        tx = dx * PULL * strength
        ty = dy * PULL * strength

        scale = 1 - SHRINK * strength

        frames.append(
            f"{t * 100:.4f}% {{ "
            f"transform: translate({tx:.2f}px, {ty:.2f}px) "
            f"scale({scale:.3f}); }}"
        )

    return (
        f"@keyframes {name} "
        f"{{ {''.join(frames)} }}"
    )


# Generate contribution squares and individual animations.
for column, week in enumerate(weeks):
    days = week["contributionDays"]

    if days:
        month = date.fromisoformat(
            days[0]["date"]
        ).strftime("%b")

        if month != previous_month:
            labels.append(
                f'<text x="{start_x + column * spacing}" '
                f'y="35" fill="#A2ABB6" '
                f'font-size="11">{month}</text>'
            )

            previous_month = month

    for day in days:
        row = day["weekday"]

        x = start_x + column * spacing
        y = start_y + row * spacing

        name = f"gravity-{column}-{row}"

        color = colors.get(
            day["contributionLevel"],
            colors["NONE"]
        )

        count = day["contributionCount"]

        animations.append(
            gravity_keyframes(
                name,
                x + cell_size / 2,
                y + cell_size / 2
            )
        )

        cells.append(
            f'<rect class="cell" '
            f'style="animation-name:{name}" '
            f'x="{x}" y="{y}" '
            f'width="{cell_size}" height="{cell_size}" '
            f'rx="3" fill="{color}">'
            f'<title>{day["date"]}: '
            f'{count} contributions</title>'
            f'</rect>'
        )


# Generate the animated SVG.
svg = f"""
<svg xmlns="http://www.w3.org/2000/svg"
     width="{width}" height="{height}"
     viewBox="0 0 {width} {height}">

  <defs>
    <radialGradient id="glow">
      <stop offset="0%"
            stop-color="#D95363"
            stop-opacity="0.45"/>
      <stop offset="100%"
            stop-color="#D95363"
            stop-opacity="0"/>
    </radialGradient>
  </defs>

  <style>
    text {{
      font-family: monospace;
    }}

    .cell {{
      transform-box: fill-box;
      transform-origin: center;
      animation-duration: {DURATION}s;
      animation-timing-function: linear;
      animation-iteration-count: infinite;
      animation-direction: alternate;
    }}

    .black-hole {{
      animation: travel {DURATION}s linear infinite alternate;
    }}

    @keyframes travel {{
      from {{ transform: translateX({left}px); }}
      to {{ transform: translateX({right}px); }}
    }}

    {''.join(animations)}

    @media (prefers-reduced-motion: reduce) {{
      .cell {{
        animation: none !important;
      }}

      .black-hole {{
        display: none;
      }}
    }}
  </style>

  <rect width="{width}" height="{height}"
        rx="12" fill="#0D1117"/>

  {''.join(labels)}
  {''.join(cells)}

  <g transform="translate(0 {hole_y})">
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
        font-size="11"
        fill="#A2ABB6"
        letter-spacing="2">
    EVENT HORIZON
  </text>

  <text x="{width - 24}" y="185"
        text-anchor="end"
        font-size="11"
        fill="#A2ABB6">
    {total} contributions
  </text>

</svg>
"""

# Save the updated SVG.
output = (
    Path(__file__).resolve().parent.parent
    / "assets"
    / "contribution-graph.svg"
)

output.parent.mkdir(parents=True, exist_ok=True)
output.write_text(svg, encoding="utf-8")

print(f"Generated: {output}")
print(f"Total contributions: {total}")
