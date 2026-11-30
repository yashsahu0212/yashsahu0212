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
        "accent_glow": "#34D399",
        "card_bg": "none",
        "empty_tile": "#152528",
        "empty_stroke": "#1E363A",
        "normal_palette": ["#152528", "#1A3D37", "#22594D", "#2B7867", "#349982"],
        "streak_palette": ["#152528", "#065F46", "#059669", "#10B981", "#34D399"],
        "streak_top": "#6EE7B7",
        "streak_stroke": "#A7F3D0",
        "streak_base_glow": "#10B981",
        "badge_bg": "#122E29",
        "badge_border": "#10B981",
        "slope1": 0.68,
        "slope2": 0.42,
    },
    "light": {
        "text_primary": "#12303A",
        "text_secondary": "#2F4A52",
        "text_muted": "#587076",
        "accent": "#059669",
        "accent_glow": "#10B981",
        "card_bg": "none",
        "empty_tile": "#E2E8F0",
        "empty_stroke": "#CBD5E1",
        "normal_palette": ["#E2E8F0", "#D1EBE1", "#A7D7C3", "#7CBFA4", "#56A886"],
        "streak_palette": ["#E2E8F0", "#6EE7B7", "#34D399", "#10B981", "#059669"],
        "streak_top": "#047857",
        "streak_stroke": "#065F46",
        "streak_base_glow": "#059669",
        "badge_bg": "#E6F4EA",
        "badge_border": "#059669",
        "slope1": 0.76,
        "slope2": 0.52,
    }
}

def generate_month_svg(counts, theme_name="dark"):
    t = THEMES[theme_name]
    
    # 1. Calculate streak metrics across full dataset
    sorted_counts = sorted(counts, key=lambda x: x[0])
    last_date = datetime.strptime(sorted_counts[-1][0], "%Y-%m-%d")
    
    curr_streak = 0
    max_streak = 0
    temp_streak = 0
    total_commits = sum(x[2] for x in sorted_counts)
    max_day = max((x[2] for x in sorted_counts), default=0)
    avg_day = round(total_commits / len(counts), 2) if counts else 0.0
    
    for d, lvl, cnt in sorted_counts:
        if cnt > 0:
            temp_streak += 1
            if temp_streak > max_streak:
                max_streak = temp_streak
        else:
            temp_streak = 0
            
    streak_dates = set()
    for d, lvl, cnt in reversed(sorted_counts):
        if cnt > 0:
            streak_dates.add(d)
        else:
            break
    curr_streak = len(streak_dates)
    
    streak_start = min(streak_dates) if streak_dates else None
    streak_end = max(streak_dates) if streak_dates else None
    streak_range_str = f"{datetime.strptime(streak_start, '%Y-%m-%d').strftime('%b %d')} - {datetime.strptime(streak_end, '%Y-%m-%d').strftime('%b %d')}" if streak_start else "No active streak"

    # 2. Slice to last 1 month (5 weeks)
    num_weeks = 5
    start_date = last_date - timedelta(days=num_weeks * 7 - 1)
    start_date = start_date - timedelta(days=(start_date.weekday() + 1) % 7)
    
    days_dict = {x[0]: (x[1], x[2]) for x in sorted_counts}
    
    weeks = []
    curr_day = start_date
    while curr_day <= last_date:
        week = []
        for _ in range(7):
            d_str = curr_day.strftime("%Y-%m-%d")
            lvl, cnt = days_dict.get(d_str, (0, 0))
            is_streak = d_str in streak_dates
            is_future = curr_day > last_date
            week.append({
                "date": d_str,
                "level": lvl,
                "count": cnt,
                "is_streak": is_streak,
                "is_future": is_future,
                "day_name": curr_day.strftime("%a")
            })
            curr_day += timedelta(days=1)
        weeks.append(week)
        
    reference = max((d["count"] for w in weeks for d in w), default=1)
    if reference == 0:
        reference = 1
        
    scale = 13.0
    size = 8.0
    x_offset = 18.5
    cal_y = 115.0
    svg_width = 495
    svg_height = 410
    
    defs_svg = f"""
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
      <filter id="glow_{theme_name}" x="-30%" y="-30%" width="160%" height="160%">
        <feGaussianBlur stdDeviation="2.5" result="blur" />
        <feComposite in="SourceGraphic" in2="blur" operator="over" />
      </filter>
      <linearGradient id="streak_badge_grad_{theme_name}" x1="0%" y1="0%" x2="100%" y2="100%">
        <stop offset="0%" stop-color="{t['accent']}" stop-opacity="0.22" />
        <stop offset="100%" stop-color="{t['accent_glow']}" stop-opacity="0.08" />
      </linearGradient>
    </defs>
    """
    
    # 3. Build 3D Isometric Calendar Grid
    grid_g = [f'<g transform="scale({scale}) translate({x_offset}, 0)">']
    
    last_streak_pt = None
    
    for i, week in enumerate(weeks):
        grid_g.append(f'<g transform="translate({i * 1.7:.2f}, {i:.2f})">')
        for j, day in enumerate(week):
            if day["is_future"]:
                continue
                
            ratio = (day["count"] / reference) if day["count"] > 0 else 0
            lvl = day["level"]
            
            y_trans = j + (1 - ratio) * size
            x_trans = j * -1.7
            
            is_streak = day["is_streak"]
            
            if is_streak:
                palette = t["streak_palette"]
                color = palette[lvl] if lvl < len(palette) else palette[-1]
            else:
                palette = t["normal_palette"]
                color = palette[lvl] if lvl < len(palette) else palette[-1]
                
            if day["count"] == 0:
                grid_g.append(f'''<g transform="translate({x_trans:.2f}, {y_trans:.2f})">
                  <path fill="{color}" stroke="{t['empty_stroke']}" stroke-width="0.08" d="M1.7,2 0,1 1.7,0 3.4,1 z" />
                </g>''')
            else:
                top_d = "M1.7,2 0,1 1.7,0 3.4,1 z"
                left_d = f"M0,1 1.7,2 1.7,{2 + ratio * size:.2f} 0,{1 + ratio * size:.2f} z"
                right_d = f"M1.7,2 3.4,1 3.4,{1 + ratio * size:.2f} 1.7,{2 + ratio * size:.2f} z"
                
                if is_streak:
                    # Streak Highlight: Bright luminous top, high-contrast crisp stroke
                    top_stroke = f'stroke="{t["streak_stroke"]}" stroke-width="0.14"'
                    top_fill = t["streak_top"] if theme_name == "dark" else color
                    
                    # Highlight base aura on floor
                    floor_y = j + size
                    grid_g.append(f'''<g transform="translate({x_trans:.2f}, {floor_y:.2f})">
                      <path fill="none" stroke="{t['streak_base_glow']}" stroke-width="0.18" stroke-opacity="0.6" d="M1.7,2 0,1 1.7,0 3.4,1 z" />
                    </g>''')
                    
                    grid_g.append(f'''<g transform="translate({x_trans:.2f}, {y_trans:.2f})">
                      <path fill="{top_fill}" {top_stroke} d="{top_d}" />
                      <path fill="{color}" filter="url(#b1_{theme_name})" stroke="{t["streak_stroke"]}" stroke-width="0.06" d="{left_d}" />
                      <path fill="{color}" filter="url(#b2_{theme_name})" stroke="{t["streak_stroke"]}" stroke-width="0.06" d="{right_d}" />
                    </g>''')
                    
                    if day["date"] == last_date.strftime("%Y-%m-%d"):
                        pt_x = (x_offset + i * 1.7 + x_trans + 1.7) * scale
                        pt_y = cal_y + (i + y_trans + 1.0) * scale
                        last_streak_pt = (pt_x, pt_y)
                else:
                    grid_g.append(f'''<g transform="translate({x_trans:.2f}, {y_trans:.2f})">
                      <path fill="{color}" d="{top_d}" />
                      <path fill="{color}" filter="url(#b1_{theme_name})" d="{left_d}" />
                      <path fill="{color}" filter="url(#b2_{theme_name})" d="{right_d}" />
                    </g>''')
        grid_g.append('</g>')
    grid_g.append('</g>')
    
    grid_svg = "\n".join(grid_g)
    
    # Beacon on the latest active streak day (current day)
    beacon_svg = ""
    if last_streak_pt:
        bx, by = last_streak_pt
        beacon_svg = f"""
        <!-- Latest Streak Day Beacon -->
        <g transform="translate({bx:.1f}, {by - 8:.1f})">
          <circle cx="0" cy="0" r="8" fill="{t['accent_glow']}" opacity="0.25" filter="url(#glow_{theme_name})" />
          <circle cx="0" cy="0" r="4.5" fill="{t['accent']}" stroke="#FFFFFF" stroke-width="1.2" />
          <circle cx="0" cy="0" r="2" fill="#FFFFFF" />
          <!-- Pin pointer -->
          <line x1="0" y1="4.5" x2="0" y2="8" stroke="{t['accent']}" stroke-width="1.5" stroke-linecap="round" />
        </g>
        """

    # Icons
    calendar_icon = 'M4.75 0a.75.75 0 01.75.75V2h5V.75a.75.75 0 011.5 0V2h1.25c.966 0 1.75.784 1.75 1.75v10.5A1.75 1.75 0 0113.25 16H2.75A1.75 1.75 0 011 14.25V3.75C1 2.784 1.784 2 2.75 2H4V.75A.75.75 0 014.75 0zm0 3.5h8.5a.25.25 0 01.25.25V6h-11V3.75a.25.25 0 01.25-.25h2zm-2.25 4v6.75c0 .138.112.25.25.25h10.5a.25.25 0 00.25-.25V7.5h-11z'
    fire_icon = 'M7.998 14.5c2.832 0 5-1.98 5-4.5 0-1.463-.68-2.19-1.879-3.383l-.036-.037c-1.013-1.008-2.3-2.29-2.834-4.434-.322.256-.63.579-.864.953-.432.696-.621 1.58-.046 2.73.473.947.67 2.284-.278 3.232-.61.61-1.545.84-2.403.633a2.788 2.788 0 01-1.436-.874A3.21 3.21 0 003 10c0 2.53 2.164 4.5 4.998 4.5zM9.533.753C9.496.34 9.16.009 8.77.146 7.035.75 4.34 3.187 5.997 6.5c.344.689.285 1.218.003 1.5-.419.419-1.54.487-2.04-.832-.173-.454-.659-.762-1.035-.454C2.036 7.44 1.5 8.702 1.5 10c0 3.512 2.998 6 6.498 6s6.5-2.5 6.5-6c0-2.137-1.128-3.26-2.312-4.438-1.19-1.184-2.436-2.425-2.653-4.81z'
    best_icon = 'M8.5.75a.75.75 0 00-1.5 0v5.19L4.391 3.33a.75.75 0 10-1.06 1.061L5.939 7H.75a.75.75 0 000 1.5h5.19l-2.61 2.609a.75.75 0 101.061 1.06L7 9.561v5.189a.75.75 0 001.5 0V9.56l2.609 2.61a.75.75 0 101.06-1.061L9.561 8.5h5.189a.75.75 0 000-1.5H9.56l2.61-2.609a.75.75 0 00-1.061-1.06L8.5 5.939V.75z'

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{svg_width}" height="{svg_height}" viewBox="0 0 {svg_width} {svg_height}" fill="none">
  {defs_svg}
  <style>
    .title {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif; font-size: 15px; font-weight: 600; fill: {t['accent']}; }}
    .subtitle {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif; font-size: 11px; font-weight: 400; fill: {t['text_muted']}; }}
    .section-title {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif; font-size: 13px; font-weight: 600; fill: {t['text_primary']}; }}
    .stat-label {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif; font-size: 12px; font-weight: 400; fill: {t['text_secondary']}; }}
    .stat-val {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif; font-size: 12px; font-weight: 600; fill: {t['text_primary']}; }}
    .streak-val {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif; font-size: 13px; font-weight: 700; fill: {t['accent_glow']}; }}
    .streak-badge {{ fill: url(#streak_badge_grad_{theme_name}); stroke: {t['badge_border']}; stroke-width: 1px; rx: 8px; }}
    .icon {{ fill: {t['accent']}; }}
    .streak-icon {{ fill: {t['accent_glow']}; }}
    .legend-text {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif; font-size: 11px; fill: {t['text_muted']}; }}
  </style>

  <!-- Title & Scope -->
  <g transform="translate(18, 22)">
    <svg width="16" height="16" viewBox="0 0 16 16" class="icon"><path fill-rule="evenodd" d="{calendar_icon}"></path></svg>
    <text x="24" y="13" class="title">3D Contributions Calendar <tspan class="subtitle">(Last 1 Month)</tspan></text>
  </g>

  <!-- Highlighted Active Streak Badge (Top Left) -->
  <g transform="translate(18, 44)">
    <rect width="220" height="58" class="streak-badge" />
    <g transform="translate(12, 14)">
      <svg width="15" height="15" viewBox="0 0 16 16" class="streak-icon" y="0"><path fill-rule="evenodd" d="{fire_icon}"></path></svg>
      <text x="20" y="12" class="section-title">Active Streak: <tspan class="streak-val">{curr_streak} Days</tspan></text>
      <text x="20" y="28" class="subtitle">{streak_range_str} (Ongoing)</text>
    </g>
  </g>

  <!-- Stats & Record Badge (Top Right) -->
  <g transform="translate(254, 44)">
    <rect width="222" height="58" fill="{t['empty_tile']}" stroke="{t['empty_stroke']}" stroke-width="1" rx="8" />
    <g transform="translate(12, 14)">
      <svg width="14" height="14" viewBox="0 0 16 16" class="icon" y="0"><path d="{best_icon}"></path></svg>
      <text x="20" y="12" class="stat-label">Best Streak <tspan class="stat-val">{max_streak} Days</tspan></text>
      <text x="20" y="28" class="stat-label">Highest Day <tspan class="stat-val">{max_day}</tspan> | Avg <tspan class="stat-val">~{avg_day}/day</tspan></text>
    </g>
  </g>

  <!-- 3D Isometric Calendar Grid -->
  <g transform="translate(0, {cal_y})">
    {grid_svg}
  </g>

  {beacon_svg}

  <!-- Bottom Legend / Indicator -->
  <g transform="translate(18, 395)">
    <circle cx="6" cy="6" r="4" fill="{t['streak_top']}" stroke="{t['streak_stroke']}" stroke-width="1" />
    <text x="16" y="10" class="legend-text">Active Streak Towers (Illuminated Facet &amp; Base Glow)</text>
    
    <circle cx="310" cy="6" r="4" fill="{t['normal_palette'][2]}" stroke="{t['empty_stroke']}" stroke-width="1" />
    <text x="320" y="10" class="legend-text">Standard Activity</text>
  </g>
</svg>"""
    return svg

def main():
    print("Fetching contributions for yashsahu0212...")
    req = urllib.request.Request("https://github.com/users/yashsahu0212/contributions", headers={"User-Agent": "Mozilla/5.0"})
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
        
    os.makedirs("assets", exist_ok=True)
    dark_svg = generate_month_svg(counts, "dark")
    light_svg = generate_month_svg(counts, "light")
    
    with open("assets/isocalendar-dark.svg", "w", encoding="utf-8") as f:
        f.write(dark_svg)
    with open("assets/isocalendar-light.svg", "w", encoding="utf-8") as f:
        f.write(light_svg)
        
    print("Generated 1-month 3D isocalendar with highlighted streak successfully!")

if __name__ == "__main__":
    main()
