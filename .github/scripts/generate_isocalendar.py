import os
import re
import urllib.request
from bs4 import BeautifulSoup
from datetime import datetime, timedelta

THEMES = {
    "dark": {
        "text_primary": "#EAF2EF",
        "text_secondary": "#C7D8D3",
        "text_muted": "#8FA9A4",
        "accent": "#10B981",
        "card_bg": "none",
        "empty_tile": "#182C30",
        "empty_stroke": "#223E44",
        "palette": ["#182C30", "#0D5F4D", "#059669", "#10B981", "#34D399"],
        "slope1": 0.65,
        "slope2": 0.40,
    },
    "light": {
        "text_primary": "#12303A",
        "text_secondary": "#2F4A52",
        "text_muted": "#587076",
        "accent": "#059669",
        "card_bg": "none",
        "empty_tile": "#E2E8F0",
        "empty_stroke": "#CBD5E1",
        "palette": ["#E2E8F0", "#86EFAC", "#34D399", "#059669", "#047857"],
        "slope1": 0.75,
        "slope2": 0.50,
    }
}

def fetch_contributions(username="yashsahu0212"):
    url = f"https://github.com/users/{username}/contributions"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"})
    soup = BeautifulSoup(urllib.request.urlopen(req).read(), "html.parser")
    tds = soup.find_all("td", class_="ContributionCalendar-day")
    
    counts = []
    for td in tds:
        date = td.get("data-date")
        if not date:
            continue
        level = int(td.get("data-level", 0))
        td_id = td.get("id")
        tt = soup.find("tool-tip", attrs={"for": td_id})
        tt_text = tt.get_text() if tt else ""
        cnt = 0
        m = re.search(r'(\d+)\s+contribution', tt_text)
        if m:
            cnt = int(m.group(1))
        counts.append((date, level, cnt))
    return sorted(counts, key=lambda x: x[0])

def generate_svg(counts, theme_name="dark", duration="full-year"):
    t = THEMES[theme_name]
    num_weeks = 52 if duration == "full-year" else 26
    
    # Calculate global streak metrics
    curr_streak = 0
    max_streak = 0
    temp_streak = 0
    total_commits = sum(x[2] for x in counts)
    max_day = max((x[2] for x in counts), default=0)
    avg_day = round(total_commits / len(counts), 2) if counts else 0.0
    
    for d, lvl, cnt in counts:
        if cnt > 0:
            temp_streak += 1
            if temp_streak > max_streak:
                max_streak = temp_streak
        else:
            temp_streak = 0
            
    for d, lvl, cnt in reversed(counts):
        if cnt > 0:
            curr_streak += 1
        else:
            break
            
    days_dict = {x[0]: (x[1], x[2]) for x in counts}
    last_date = datetime.strptime(counts[-1][0], "%Y-%m-%d")
    
    # Align to full weeks ending at last date
    # Start date = last_date - num_weeks * 7 days
    start_date = last_date - timedelta(days=num_weeks * 7 - 1)
    # Align start_date to Sunday
    start_date = start_date - timedelta(days=(start_date.weekday() + 1) % 7)
    
    weeks = []
    curr_day = start_date
    while curr_day <= last_date:
        week = []
        for _ in range(7):
            d_str = curr_day.strftime("%Y-%m-%d")
            lvl, cnt = days_dict.get(d_str, (0, 0))
            week.append({
                "date": d_str,
                "level": lvl,
                "count": cnt
            })
            curr_day += timedelta(days=1)
        weeks.append(week)
        
    reference = max((d["count"] for w in weeks for d in w), default=1)
    if reference == 0:
        reference = 1
        
    size = 6
    scale_factor = 3.6 if duration == "full-year" else 4.4
    x_offset = 24 if duration == "full-year" else 22
    cal_y = 100
    svg_width = 495
    svg_height = 360 if duration == "full-year" else 300
    
    filters_svg = f"""
    <defs>
      <filter id="b1_{theme_name}">
        <feComponentTransfer>
          <feFuncR type="linear" slope="{t['slope1']}" />
          <feFuncG type="linear" slope="{t['slope1']}" />
          <feFuncB type="linear" slope="{t['slope1']}" />
        </feComponentTransfer>
      </filter>
      <filter id="b2_{theme_name}">
        <feComponentTransfer>
          <feFuncR type="linear" slope="{t['slope2']}" />
          <feFuncG type="linear" slope="{t['slope2']}" />
          <feFuncB type="linear" slope="{t['slope2']}" />
        </feComponentTransfer>
      </filter>
    </defs>
    """
    
    grid_g = [f'<g transform="scale({scale_factor}) translate({x_offset}, 0)">']
    for i, week in enumerate(weeks):
        grid_g.append(f'<g transform="translate({i * 1.7:.2f}, {i:.2f})">')
        for j, day in enumerate(week):
            ratio = (day["count"] / reference) if day["count"] > 0 else 0
            lvl = day["level"]
            color = t["palette"][lvl] if lvl < len(t["palette"]) else t["palette"][-1]
            
            y_trans = j + (1 - ratio) * size
            x_trans = j * -1.7
            
            if day["count"] == 0:
                grid_g.append(f'''<g transform="translate({x_trans:.2f}, {y_trans:.2f})">
                  <path fill="{color}" stroke="{t['empty_stroke']}" stroke-width="0.1" d="M1.7,2 0,1 1.7,0 3.4,1 z" />
                </g>''')
            else:
                top_d = "M1.7,2 0,1 1.7,0 3.4,1 z"
                left_d = f"M0,1 1.7,2 1.7,{2 + ratio * size:.2f} 0,{1 + ratio * size:.2f} z"
                right_d = f"M1.7,2 3.4,1 3.4,{1 + ratio * size:.2f} 1.7,{2 + ratio * size:.2f} z"
                
                grid_g.append(f'''<g transform="translate({x_trans:.2f}, {y_trans:.2f})">
                  <path fill="{color}" d="{top_d}" />
                  <path fill="{color}" filter="url(#b1_{theme_name})" d="{left_d}" />
                  <path fill="{color}" filter="url(#b2_{theme_name})" d="{right_d}" />
                </g>''')
        grid_g.append('</g>')
    grid_g.append('</g>')
    
    grid_svg = "\n".join(grid_g)
    
    calendar_icon = 'M4.75 0a.75.75 0 01.75.75V2h5V.75a.75.75 0 011.5 0V2h1.25c.966 0 1.75.784 1.75 1.75v10.5A1.75 1.75 0 0113.25 16H2.75A1.75 1.75 0 011 14.25V3.75C1 2.784 1.784 2 2.75 2H4V.75A.75.75 0 014.75 0zm0 3.5h8.5a.25.25 0 01.25.25V6h-11V3.75a.25.25 0 01.25-.25h2zm-2.25 4v6.75c0 .138.112.25.25.25h10.5a.25.25 0 00.25-.25V7.5h-11z'
    streak_icon = 'M7.75 14A1.75 1.75 0 016 12.25v-8.5C6 2.784 6.784 2 7.75 2h6.5c.966 0 1.75.784 1.75 1.75v8.5A1.75 1.75 0 0114.25 14h-6.5zm-.25-1.75c0 .138.112.25.25.25h6.5a.25.25 0 00.25-.25v-8.5a.25.25 0 00-.25-.25h-6.5a.25.25 0 00-.25.25v8.5zM4.9 3.508a.75.75 0 01-.274 1.025.25.25 0 00-.126.217v6.5a.25.25 0 00.126.217.75.75 0 01-.752 1.298A1.75 1.75 0 013 11.25v-6.5c0-.649.353-1.214.874-1.516a.75.75 0 011.025.274zM1.625 5.533a.75.75 0 10-.752-1.299A1.75 1.75 0 000 5.75v4.5c0 .649.353 1.214.874 1.515a.75.75 0 10.752-1.298.25.25 0 01-.126-.217v-4.5a.25.25 0 01.126-.217z'
    fire_icon = 'M7.998 14.5c2.832 0 5-1.98 5-4.5 0-1.463-.68-2.19-1.879-3.383l-.036-.037c-1.013-1.008-2.3-2.29-2.834-4.434-.322.256-.63.579-.864.953-.432.696-.621 1.58-.046 2.73.473.947.67 2.284-.278 3.232-.61.61-1.545.84-2.403.633a2.788 2.788 0 01-1.436-.874A3.21 3.21 0 003 10c0 2.53 2.164 4.5 4.998 4.5zM9.533.753C9.496.34 9.16.009 8.77.146 7.035.75 4.34 3.187 5.997 6.5c.344.689.285 1.218.003 1.5-.419.419-1.54.487-2.04-.832-.173-.454-.659-.762-1.035-.454C2.036 7.44 1.5 8.702 1.5 10c0 3.512 2.998 6 6.498 6s6.5-2.5 6.5-6c0-2.137-1.128-3.26-2.312-4.438-1.19-1.184-2.436-2.425-2.653-4.81z'
    best_icon = 'M8.5.75a.75.75 0 00-1.5 0v5.19L4.391 3.33a.75.75 0 10-1.06 1.061L5.939 7H.75a.75.75 0 000 1.5h5.19l-2.61 2.609a.75.75 0 101.061 1.06L7 9.561v5.189a.75.75 0 001.5 0V9.56l2.609 2.61a.75.75 0 101.06-1.061L9.561 8.5h5.189a.75.75 0 000-1.5H9.56l2.61-2.609a.75.75 0 00-1.061-1.06L8.5 5.939V.75z'
    chart_icon = 'M10.5 7.75a2.5 2.5 0 11-5 0 2.5 2.5 0 015 0zm1.43.75a4.002 4.002 0 01-7.86 0H.75a.75.75 0 110-1.5h3.32a4.001 4.001 0 017.86 0h3.32a.75.75 0 110 1.5h-3.32z'
    high_icon = 'M7.823 1.677L4.927 4.573A.25.25 0 005.104 5H7.25v3.236a.75.75 0 101.5 0V5h2.146a.25.25 0 00.177-.427L8.177 1.677a.25.25 0 00-.354 0zM13.75 11a.75.75 0 000 1.5h.5a.75.75 0 000-1.5h-.5zm-3.75.75a.75.75 0 01.75-.75h.5a.75.75 0 010 1.5h-.5a.75.75 0 01-.75-.75zM7.75 11a.75.75 0 000 1.5h.5a.75.75 0 000-1.5h-.5zM4 11.75a.75.75 0 01.75-.75h.5a.75.75 0 010 1.5h-.5a.75.75 0 01-.75-.75zM1.75 11a.75.75 0 000 1.5h.5a.75.75 0 000-1.5h-.5z'
    avg_icon = 'M10.896 2H8.75V.75a.75.75 0 00-1.5 0V2H5.104a.25.25 0 00-.177.427l2.896 2.896a.25.25 0 00.354 0l2.896-2.896A.25.25 0 0010.896 2zM8.75 15.25a.75.75 0 01-1.5 0V14H5.104a.25.25 0 01-.177-.427l2.896-2.896a.25.25 0 01.354 0l2.896 2.896a.25.25 0 01-.177.427H8.75v1.25zm-6.5-6.5a.75.75 0 000-1.5h-.5a.75.75 0 000 1.5h.5zM6 8a.75.75 0 01-.75.75h-.5a.75.75 0 010-1.5h.5A.75.75 0 016 8zm2.25.75a.75.75 0 000-1.5h-.5a.75.75 0 000 1.5h.5zM12 8a.75.75 0 01-.75.75h-.5a.75.75 0 010-1.5h.5A.75.75 0 0112 8zm2.25.75a.75.75 0 000-1.5h-.5a.75.75 0 000 1.5h.5z'

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{svg_width}" height="{svg_height}" viewBox="0 0 {svg_width} {svg_height}" fill="none">
  {filters_svg}
  <style>
    .title {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif; font-size: 15px; font-weight: 600; fill: {t['accent']}; }}
    .section-title {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif; font-size: 13px; font-weight: 600; fill: {t['text_primary']}; }}
    .stat-label {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif; font-size: 12px; font-weight: 400; fill: {t['text_secondary']}; }}
    .stat-val {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif; font-size: 12px; font-weight: 600; fill: {t['text_primary']}; }}
    .icon {{ fill: {t['accent']}; }}
  </style>

  <!-- Title -->
  <g transform="translate(18, 22)">
    <svg width="16" height="16" viewBox="0 0 16 16" class="icon"><path fill-rule="evenodd" d="{calendar_icon}"></path></svg>
    <text x="24" y="13" class="title">Isometric Contributions Calendar</text>
  </g>

  <!-- Commits Streaks Column -->
  <g transform="translate(18, 44)">
    <svg width="14" height="14" viewBox="0 0 16 16" class="icon"><path fill-rule="evenodd" d="{streak_icon}"></path></svg>
    <text x="22" y="12" class="section-title">Commit Streaks</text>

    <!-- Current streak -->
    <g transform="translate(0, 20)">
      <svg width="13" height="13" viewBox="0 0 16 16" class="icon" y="1"><path fill-rule="evenodd" d="{fire_icon}"></path></svg>
      <text x="18" y="12" class="stat-label">Current streak <tspan class="stat-val">{curr_streak} days</tspan></text>
    </g>

    <!-- Best streak -->
    <g transform="translate(0, 38)">
      <svg width="13" height="13" viewBox="0 0 16 16" class="icon" y="1"><path d="{best_icon}"></path></svg>
      <text x="18" y="12" class="stat-label">Best streak <tspan class="stat-val">{max_streak} days</tspan></text>
    </g>
  </g>

  <!-- Commits Per Day Column -->
  <g transform="translate(265, 44)">
    <svg width="14" height="14" viewBox="0 0 16 16" class="icon"><path fill-rule="evenodd" d="{chart_icon}"></path></svg>
    <text x="22" y="12" class="section-title">Commits Per Day</text>

    <!-- Highest in day -->
    <g transform="translate(0, 20)">
      <svg width="13" height="13" viewBox="0 0 16 16" class="icon" y="1"><path d="{high_icon}"></path></svg>
      <text x="18" y="12" class="stat-label">Highest in a day <tspan class="stat-val">{max_day}</tspan></text>
    </g>

    <!-- Average per day -->
    <g transform="translate(0, 38)">
      <svg width="13" height="13" viewBox="0 0 16 16" class="icon" y="1"><path d="{avg_icon}"></path></svg>
      <text x="18" y="12" class="stat-label">Average per day <tspan class="stat-val">~{avg_day}</tspan></text>
    </g>
  </g>

  <!-- 3D Isometric Calendar Grid -->
  <g transform="translate(0, {cal_y})">
    {grid_svg}
  </g>
</svg>"""
    return svg

def main():
    print("Fetching contributions for yashsahu0212...")
    counts = fetch_contributions("yashsahu0212")
    print(f"Total days fetched: {len(counts)}")
    
    os.makedirs("assets", exist_ok=True)
    
    dark_svg = generate_svg(counts, theme_name="dark", duration="full-year")
    light_svg = generate_svg(counts, theme_name="light", duration="full-year")
    
    with open("assets/isocalendar-dark.svg", "w", encoding="utf-8") as f:
        f.write(dark_svg)
    with open("assets/isocalendar-light.svg", "w", encoding="utf-8") as f:
        f.write(light_svg)
        
    print("Generated assets/isocalendar-dark.svg and assets/isocalendar-light.svg successfully!")

if __name__ == "__main__":
    main()
