"""Render a contribution snake and an accessible still from the same calendar as the city."""
from xml.etree import ElementTree

LEVELS = ('#30204c', '#593080', '#8853d8', '#b880ff', '#ff82bb')
TICK = 0.105
TAIL = ('#ff92c0', '#ff78ac', '#fa6f9c', '#dc629e', '#bc589c', '#9c509f', '#804497')


def grid(days):
    start = min(days)
    offset = (start.weekday() + 1) % 7
    return {divmod(offset + (day - start).days, 7): level
            for day, level in sorted(days.items())}


def route(cells):
    """Alternate vertical sweeps across occupied weeks, skipping empty rows."""
    cols = max(x for x, _ in cells) + 1
    active = {}
    for (x, y), level in cells.items():
        if level:
            active.setdefault(x, []).append(y)
    weeks = sorted(active, reverse=True)
    y = min(active[weeks[0]]) if weeks else 3
    points = [(cols, y)]
    for index, x in enumerate(weeks):
        for col in range(points[-1][0] - 1, x - 1, -1):
            points.append((col, y))
        # Turn beyond the extreme day of both weeks, avoiding backtracking.
        rows = active[x].copy()
        if index + 1 < len(weeks):
            rows.extend(active[weeks[index + 1]])
        end = min(rows) if index % 2 else max(rows)
        while y != end:
            y += 1 if end > y else -1
            points.append((x, y))
    for col in range(points[-1][0] - 1, -len(TAIL) - 4, -1):
        points.append((col, y))
    return points


def render_snake(days, animated):
    cells = grid(days)
    cols = max(x for x, _ in cells) + 1
    path = route(cells)
    steps = len(path) - 1
    period = f'{steps * TICK:.3f}s'
    hits = {point: i for i, point in enumerate(path) if cells.get(point)}
    if len(hits) != sum(bool(v) for v in cells.values()):
        raise ValueError('Snake missed an active contribution day')
    width = cols * 20
    title = f'Contribution snake · {min(days)} to {max(days)}'
    svg = [f'''<svg xmlns="http://www.w3.org/2000/svg" width="{width + 40}" height="206" viewBox="0 0 {width + 40} 206" role="img" aria-labelledby="title">
<title id="title">{title}</title>
<rect width="100%" height="100%" rx="20" fill="#10111c"/>
<defs><clipPath id="field"><rect width="{width}" height="140"/></clipPath></defs>''']
    if animated:
        svg.append('<style>@keyframes crawl {')
        for i, (x, y) in enumerate(path):
            svg.append(f'{100*i/steps:.4f}%{{transform:translate({20*x+10}px,{20*y+10}px)}}')
        svg.append('}')
        for i in hits.values():
            when = 100*i/steps
            # At each hit, move the cell's color to the strip below the board.
            for name, before, after in [('eat', 1, 0), ('collect', 0, 1)]:
                svg.append(f'@keyframes {name}{i}{{0%,{when:.4f}%{{opacity:{before}}}'
                           f'{100*(i+.24)/steps:.4f}%,{100*(steps-2)/steps:.4f}%{{opacity:{after}}}'
                           f'100%{{opacity:{before}}}}}')
        svg.append(f'.segment{{animation:crawl {period} linear infinite backwards}}')
        svg.append('@media (prefers-reduced-motion:reduce){*{animation:none!important}}</style>')
    svg.append(f'<g transform="translate(20 19)"><rect y="159" width="{width}" height="10" rx="3" fill="#261b3b"/>')
    for (x, y), level in cells.items():
        rect = f'<rect x="{20*x+2}" y="{20*y+2}" width="16" height="16" rx="3"'
        svg.append(f'{rect} fill="{LEVELS[0]}"/>')
        if level:
            style = f' style="animation:eat{hits[x,y]} {period} linear infinite"' if animated else ''
            svg.append(f'{rect} fill="{LEVELS[level]}"{style}/>')
    if animated:
        for k, (point, i) in enumerate(hits.items()):
            a = round(k*width/len(hits))
            b = round((k+1)*width/len(hits))
            svg.append(f'<rect x="{a}" y="159" width="{b-a}" height="10" '
                       f'fill="{LEVELS[cells[point]]}" opacity="0" '
                       f'style="animation:collect{i} {period} linear infinite"/>')
    svg.append('<g clip-path="url(#field)">')
    # The fallback places the head on a real part of the route with the tail behind.
    pose = max(len(TAIL), next(iter(hits.values()), cols//2))
    for k in reversed(range(len(TAIL))):
        x, y = path[pose-k]
        size = 19 - k
        style = f' class="segment" style="animation-delay:{k*TICK:.3f}s"' if animated else ''
        svg.append(f'<g transform="translate({x*20+10} {y*20+10})"{style}>'
                   f'<rect x="{-size/2}" y="{-size/2}" width="{size}" height="{size}" '
                   f'rx="{6 if not k else 4}" fill="{TAIL[k]}"/>')
        if not k:
            svg.append('<path d="M-4-4v1m0 6v1" stroke="#341334" stroke-width="3.4" stroke-linecap="round"/>')
        svg.append('</g>')
    svg.append('</g></g></svg>')
    result = '\n'.join(svg) + '\n'
    ElementTree.fromstring(result)
    return result
