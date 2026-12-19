"""Build the profile's animated contribution city from the public GitHub calendar."""
from datetime import date, timedelta, timezone, datetime
from html.parser import HTMLParser
from pathlib import Path
from time import sleep
from urllib.request import Request, urlopen
from xml.etree import ElementTree

from snake import render_snake

ROOT = Path(__file__).resolve().parents[1]
URL = 'https://github.com/users/Abhitechdev/contributions'
COLORS = [
    ('#252c48', '#171e35', '#1d2540'),
    ('#4f6ec4', '#293866', '#374e99'),
    ('#5b9fff', '#334d95', '#4372c9'),
    ('#53d6e7', '#21719b', '#2ea7bf'),
    ('#8bffdd', '#229480', '#44cba9'),
]
HEIGHTS = [4, 16, 30, 51, 78]


class Calendar(HTMLParser):
    def __init__(self):
        super().__init__()
        self.days = {}

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == 'td' and 'data-date' in attrs and 'data-level' in attrs:
            day = date.fromisoformat(attrs['data-date'])
            level = int(attrs['data-level'])
            if level not in range(5) or day in self.days:
                raise ValueError('Invalid calendar cell')
            self.days[day] = level


def validate(days, today):
    dates = sorted(days)
    if not 350 <= len(dates) <= 378:
        raise ValueError('Incomplete GitHub calendar')
    if (dates[-1] - dates[0]).days + 1 != len(dates):
        raise ValueError('Missing days in GitHub calendar')
    if not today - timedelta(days=1) <= dates[-1] <= today + timedelta(days=6):
        raise ValueError('Stale GitHub calendar')
    if any(level not in range(5) for level in days.values()):
        raise ValueError('Invalid contribution level')
    return {d: days[d] for d in dates if d <= today}


def fetch():
    for attempt in range(3):
        try:
            request = Request(URL, headers={'User-Agent': 'Abhitechdev-profile-calendar/1.0'})
            with urlopen(request, timeout=25) as response:
                calendar = Calendar()
                calendar.feed(response.read().decode('utf-8'))
                calendar.close()
            return validate(calendar.days, datetime.now(timezone.utc).date())
        except (ValueError, OSError) as error:
            if attempt == 2:
                raise
            print(f'Calendar unavailable ({error}), retrying')
            sleep(10 * (attempt + 1))


def render(days, animated):
    first, last = min(days), max(days)
    offset = (first.weekday() + 1) % 7
    cols = ((last - first).days + offset) // 7 + 1
    step = 884 / (cols - 1)
    title = f'GitHub contributions · {first} to {last}'
    svg = [f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1080 380" width="1080" height="380" font-family="Consolas,monospace" role="img" aria-labelledby="title">
<title id="title">{title}</title>
<rect width="1080" height="380" rx="22" fill="#10111c"/>
<text x="38" y="51" font-size="28" fill="#fff6e5" font-weight="bold">CONTRIBUTIONS</text>
<text x="1042" y="51" text-anchor="end" font-size="24" fill="#80eed5">{first} / {last}</text>''']
    if animated:
        svg.append('''<style>
@keyframes grow { 0%,100% { transform:scaleY(1) } 5% { transform:scaleY(.18) } 14% { transform:scaleY(1) } }
@keyframes lift { 0%,100% { transform:translateY(var(--peak)) } 5% { transform:translateY(var(--low)) } 14% { transform:translateY(var(--peak)) } }
@keyframes light { 0%,100% { fill-opacity:0 } 8% { fill-opacity:.64 } 16% { fill-opacity:0 } }
@keyframes run { to { stroke-dashoffset:-1090 } }
.wall,.roof,.shine { animation:grow 10s ease-in-out var(--delay) infinite }
.roof { animation-name:lift }
.shine { animation-name:light;fill-opacity:0 }
.trace { animation:run 10s linear infinite }
@media (prefers-reduced-motion: reduce) { * { animation:none !important } }
</style>''')
    # Draw from back to front. Skew each wall separately so the top stays
    # parallel to its base as it moves. One seven-cell column is one week.
    for day, level in sorted(days.items()):
        col, row = divmod((day - first).days + offset, 7)
        x = 149 + col * step - 16 * row
        y = 157 + col * 1.86 + row * 12
        top, left, right = COLORS[level]
        h = HEIGHTS[level]
        motion = animated and level > 0
        style = f' style="--delay:{col * .089 + row * .056 - .42:.3f}s;--peak:-{h}px;--low:-{h * .18:.2f}px"' if animated else ''
        svg.append(f'<g transform="translate({x:.1f} {y:.1f})"{style}>')
        wall = ' class="wall"' if motion else ''
        svg.append(f'<g transform="matrix(1 .13333 0 1 0 0)"><path{wall} d="M-15 0H0V-{h}H-15Z" fill="{left}"/></g>')
        svg.append(f'<g transform="matrix(1 -.73333 0 1 0 0)"><path{wall} d="M0 0H15V-{h}H0Z" fill="{right}"/></g>')
        roof = ' class="roof"' if motion else ''
        svg.append(f'<g{roof} transform="translate(0 -{h})"><path d="M0 0l15-11-15-2-15 11Z" fill="{top}"/>')
        if animated:
            svg.append('<path class="shine" d="M0 0l15-11-15-2-15 11Z" fill="#fff"/>')
        svg.append('</g></g>')
    svg.append('<text x="38" y="344" font-size="19" fill="#c5c8dc">LESS</text>')
    for i, (color, _, _) in enumerate(COLORS):
        svg.append(f'<rect x="{98+i*27}" y="327" width="20" height="20" rx="3" fill="{color}"/>')
    svg.append('<text x="245" y="344" font-size="19" fill="#c5c8dc">MORE</text>')
    if animated:
        svg.append('<path class="trace" d="M40 245l889 98 109-82" stroke="#ff9957" stroke-width="3.5" stroke-dasharray="48 1042" stroke-linecap="round" fill="none"/>')
    svg.append('</svg>')
    result = '\n'.join(svg) + '\n'
    ElementTree.fromstring(result)
    return result


if __name__ == '__main__':
    days = fetch()
    print(f'Loaded {len(days)} public calendar cells, {min(days)} through {max(days)}')
    moving, still = render(days, True), render(days, False)
    snake, resting = render_snake(days, True), render_snake(days, False)
    (ROOT / 'arcade/activity.svg').write_bytes(moving.encode())
    (ROOT / 'arcade/still/activity.svg').write_bytes(still.encode())
    (ROOT / 'arcade/snake.svg').write_bytes(snake.encode())
    (ROOT / 'arcade/still/snake.svg').write_bytes(resting.encode())
