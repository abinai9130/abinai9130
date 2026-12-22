import json
import subprocess
from collections import Counter
from html import escape
from pathlib import Path

query = """query($cursor: String) {
  user(login:"abinai9130") {
    repositories(first:100, after:$cursor, privacy:PUBLIC, ownerAffiliations:OWNER, isFork:false) {
      pageInfo { hasNextPage endCursor } nodes { primaryLanguage { name } }
    }
    contributionsCollection {
      contributionCalendar { totalContributions weeks { contributionDays { contributionCount } } }
    }
  }
}"""
languages = Counter()
command = ['gh', 'api', 'graphql', '-f', 'query='+query]
cursor = []
while True:
    user = json.loads(subprocess.check_output(command + cursor))['data']['user']
    repos = user['repositories']
    languages.update(r['primaryLanguage']['name'] for r in repos['nodes'] if r['primaryLanguage'])
    if not repos['pageInfo']['hasNextPage']:
        break
    cursor = ['-f', 'cursor=' + repos['pageInfo']['endCursor']]
calendar = user['contributionsCollection']['contributionCalendar']
days = [d['contributionCount'] for w in calendar['weeks'] for d in w['contributionDays']]
current = best = 0
for day in days if days[-1] else days[:-1]:
    current = current + 1 if day else 0
    best = max(best, current)

palette = ['#ff9cb9', '#c2a6ff', '#ffcca4', '#92d6d3', '#e5d7ed']
rows = languages.most_common()
if len(rows) > 5:
    rows = rows[:4] + [('Other', sum(n for _, n in rows[4:]))]

def label(x, y, value, size=18, color='#f4e4ef', font='sans-serif', anchor='start'):
    return (f'<text x="{x}" y="{y}" font-family="{font}" font-size="{size}" '
            f'fill="{color}" text-anchor="{anchor}">{escape(str(value))}</text>')

def panel(x, y, title, subtitle):
    return [
        f'<g transform="translate({x} {y})">',
        '<rect x="1" y="1" width="468" height="298" rx="22" fill="url(#plum)" stroke="#603954"/>',
        label(30, 47, title, 31, '#fff0ee', 'Georgia,serif'),
        label(30, 76, subtitle, 17, '#dcbcd1'),
        '<path stroke="#62435f" d="M30 96H440"/>',
        '<use href="#bloom" transform="translate(426 40)"/>'
    ]

# Curated profile skills, independent of GitHub's language statistics.
skills = [
    ('Tech stack', 'AI, scientific computing and imaging', [
        ('Deep learning', 'PyTorch · TensorFlow · U-Net'),
        ('Scientific Python', 'NumPy · SciPy · Matplotlib'),
        ('Image processing', 'scikit-image · Pillow'),
        ('Research', 'Event-based vision · Speckle imaging'),
    ]),
    ('Development & tools', 'Languages, interfaces and automation', [
        ('Languages', 'Python · Java · JavaScript'),
        ('Web', 'HTML · CSS · Web Storage API'),
        ('UI libraries', 'Swiper · ScrollReveal'),
        ('Workflow', 'Git · GitHub Actions · Bash · unittest'),
    ]),
]


def skill_panel(x, y, title, subtitle, groups):
    card = panel(x, y, title, subtitle)
    for i, (category, names) in enumerate(groups):
        top = 109 + 46 * i
        card.append(f'<rect x="30" y="{top}" width="3" height="35" rx="1.5" fill="{palette[i]}"/>')
        card.append(label(46, top + 12, category.upper(), 13, palette[i]))
        card.append(label(46, top + 34, names, 18))
    return card + ['</g>']


def render(mobile):
    width, height = (470, 1260) if mobile else (960, 620)
    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}">',
           '<title>GitHub activity, languages and technical skills</title>',
           '<defs><linearGradient id="plum" x2="1" y2=".7"><stop stop-color="#361f39"/>'
           '<stop offset="1" stop-color="#1c1629"/></linearGradient><g id="bloom" fill="#ffaaca">']
    for angle in range(0, 360, 72):
        svg.append(f'<path transform="rotate({angle})" d="M0 0Q-10-9-3-14L0-11 3-14Q10-9 0 0"/>')
    svg.append('</g></defs>')
    svg += panel(0, 0, 'GitHub activity', 'Past 12 months')
    metrics = [('Contributions', calendar['totalContributions']),
               ('Active days', sum(d > 0 for d in days)),
               ('Current streak', current), ('Longest streak', best)]
    for i, (name, value) in enumerate(metrics):
        x, y = 30 + (i % 2) * 219, 154 + (i // 2) * 89
        svg.append(label(x, y, value, 42, '#ffb1c9', 'Georgia,serif'))
        if i >= 2:
            svg.append(label(x + len(str(value))*24 + 6, y, 'day' if value == 1 else 'days', 17, '#ffb1c9'))
        svg.append(label(x, y + 27, name))
    svg.append('</g>')
    for i, card in enumerate(skills):
        x, y = (0, 320 * (i + 1)) if mobile else (490 * (1 - i), 320 * i)
        svg += skill_panel(x, y, *card)
    x, y = (0, 960) if mobile else (490, 320)
    svg += panel(x, y, 'Repository languages', 'Public non-forks by primary language')
    total = sum(languages.values())
    offset = 0
    for i, (name, count) in enumerate(rows):
        color = palette[i]
        share = count / total * 100
        svg.append(f'<circle cx="116" cy="196" r="65" fill="none" stroke="{color}" stroke-width="17" '
                   f'pathLength="100" stroke-dasharray="{share} 100" stroke-dashoffset="{-offset}" transform="rotate(-90 116 196)"/>')
        offset += share
        baseline = 203 + (i - (len(rows)-1)/2)*35
        svg.append(f'<circle cx="228" cy="{baseline-6}" r="5" fill="{color}"/>')
        svg.append(label(244, baseline, name, min(18, 240/len(name))))
        svg.append(label(438, baseline, count, 19, color, anchor='end'))
    svg.append(label(116, 199, total, 38, '#fff0ee', 'Georgia,serif', 'middle'))
    svg.append(label(116, 222, 'repos', 16, '#dcbcd1', anchor='middle'))
    svg.append('</g>')
    return '\n'.join(svg + ['</svg>'])

for mobile, filename in [(False, 'sakura-activity.svg'), (True, 'sakura-mobile.svg')]:
    Path(filename).write_text(render(mobile))
