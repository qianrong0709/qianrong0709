"""Render a public GitHub calendar. No credentials, external packages or scripts in the SVG."""
import json
import math
import re
import sys
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from urllib.request import urlopen

class Calendar(HTMLParser):
    def __init__(self):
        super().__init__()
        self.days={}
    def handle_starttag(self, tag, attrs):
        d=dict(attrs)
        if tag=='td' and 'data-date' in d and 'data-level' in d:
            self.days[date.fromisoformat(d['data-date'])]=int(d['data-level'])

def fetch(url):
    with urlopen(url, timeout=30) as response:
        return response.read().decode()

if len(sys.argv) > 3:
    raise SystemExit("Usage: python3 activity.py [calendar.html [profile.json]]")
page = (Path(sys.argv[1]).read_text() if len(sys.argv) >= 2
        else fetch("https://github.com/users/qianrong0709/contributions"))
profile = json.loads(Path(sys.argv[2]).read_text() if len(sys.argv) == 3
                     else fetch("https://api.github.com/users/qianrong0709"))
count = re.search(r'([0-9,]+)\s+contributions?\s+in the last year', page)
if not count or profile.get("login") != "qianrong0709" or type(profile.get("public_repos")) is not int:
    raise ValueError("Public activity data incomplete")
total = int(count.group(1).replace(",", ""))
cal = Calendar()
cal.feed(page)
days=sorted(cal.days.items())
if not 350<=len(days)<=373 or not any(v for _,v in days):
    raise ValueError('Calendar unavailable')
s=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 880 246"><title>Public calendar through '+str(days[-1][0])+'</title>',
'<style>text{font:14px sans-serif;fill:#51677d}.zero{fill:#eaf0f4}@media(prefers-color-scheme:dark){text{fill:#acc3d7}.zero{fill:#243345}}@media(prefers-reduced-motion:reduce){.traveler{display:none}.ring{opacity:1!important}}</style>']
active=[]
for d,v in days:
    x=12+(d-days[0][0]).days//7*12
    y=32+(d.weekday()+1)%7*12
    if d.day==1 and x<620:s.append(f'<text x="{x}" y="21">{d:%b}</text>')
    color=['none','#95dfd5','#48c7b1','#169f91','#087469'][v]
    css=' class="zero"' if not v else ''
    s.append(f'<rect x="{x}" y="{y}" width="10" height="10" rx="2" fill="{color}"{css}/>')
    if v:active.append((x+5,y+5))
s.append(f'<text x="12" y="151">{days[0][0]:%d %b %Y} – {days[-1][0]:%d %b %Y} · Public calendar</text>')

longest = run = 0
for d, level in days:
    run = run + 1 if level else 0
    longest = max(run, longest)
cards = [
    ("Yearly contributions", total),
    ("Active days", len(active)),
    ("Longest streak (days)", longest),
    ("Public repositories", profile["public_repos"]),
]
for index, (label, value) in enumerate(cards):
    x = 12 + index * 217
    s.append(f'<rect x="{x}" y="168" width="201" height="66" rx="8" fill="#169f91" fill-opacity=".08"/>'
             f'<text x="{x+14}" y="191">{label}</text>'
             f'<text x="{x+14}" y="220" style="font:bold 24px sans-serif;fill:#14998e">{value}</text>')
points=[(770+44*math.cos(i*math.pi/3),75+44*math.sin(i*math.pi/3)) for i in range(6)]
for i,(x,y) in enumerate(points):
    a,b=points[(i+1)%6]
    u,v=active[round(i*(len(active)-1)/5)]
    s.append(f'<g class="ring" opacity="1"><animate attributeName="opacity" values="0;0;1;1;0" keyTimes="0;{.18+i*.11:.2f};{.21+i*.11:.2f};.94;1" dur="14s" repeatCount="indefinite"/><path d="M{x:.1f} {y:.1f}L{a:.1f} {b:.1f}" stroke="#5da5ac" stroke-width="4"/><circle cx="{x:.1f}" cy="{y:.1f}" r="8" fill="#12b2a0"/></g>')
    s.append(f'<circle class="traveler" r="4" fill="#f29550" opacity="0"><animate attributeName="opacity" values="0;1;1;0" dur="2.52s" begin="{i*1.54:.2f}s;cycle.begin+{i*1.54:.2f}s"/><animateMotion dur="2.52s" path="M{u} {v} Q{(u+x)/2:.0f} 4 {x:.1f} {y:.1f}" begin="{i*1.54:.2f}s;cycle.begin+{i*1.54:.2f}s"/></circle>')
s.append('<rect width="0" height="0"><animate id="cycle" attributeName="opacity" from="0" to="1" begin="14s;cycle.end" dur="14s"/></rect></svg>')
Path('assets/activity.svg').write_text(''.join(s))
