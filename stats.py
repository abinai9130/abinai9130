import json
import subprocess
from collections import Counter
from html import escape
from pathlib import Path

query = """query {
  user(login:"abinai9130") {
    repositories(first:100, privacy:PUBLIC, ownerAffiliations:OWNER, isFork:false) {
      totalCount nodes { primaryLanguage { name } }
    }
    contributionsCollection {
      contributionCalendar { totalContributions weeks { contributionDays { contributionCount } } }
    }
  }
}"""
user = json.loads(subprocess.check_output(['gh','api','graphql','-f','query='+query]))['data']['user']
repos = user['repositories']
languages = Counter(r['primaryLanguage']['name'] for r in repos['nodes'] if r['primaryLanguage'])
calendar = user['contributionsCollection']['contributionCalendar']
days = [d['contributionCount'] for w in calendar['weeks'] for d in w['contributionDays']]
current = best = 0
for day in days if days[-1] else days[:-1]:
    current = current + 1 if day else 0
    best = max(best, current)
metrics = [('Non-fork repos', repos['totalCount']), ('Contributions', calendar['totalContributions']),
           ('Current streak', current), ('Best streak', best)]
svg = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 212" font-family="sans-serif" fill="#fff4ef">',
       '<rect width="960" height="212" rx="16" fill="#291a32"/>',
       '<text x="30" y="34" font-size="17">GitHub activity over the past year · Streaks in days</text>']
for i, (label, value) in enumerate(metrics):
    x = 30 + i * 235
    svg.append(f'<text x="{x}" y="95" font-size="42" font-weight="bold" fill="#ffa8c6">{value}</text>')
    svg.append(f'<text x="{x}" y="126" font-size="20">{label}</text>')
summary = '  ·  '.join(f'{escape(name)} ({count})' for name, count in languages.most_common(5))
svg.append(f'<text x="30" y="181" font-size="18" fill="#ffd3e2">Primary languages by repo — {summary}</text></svg>')
Path('stats.svg').write_text('\n'.join(svg))
