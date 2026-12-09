"""AI and search readiness, run at the end of the build (shared by every Telar Labs site):
1. structured data (schema.org JSON-LD) on the pages in the sitemap: the home page says what the site is,
   tool and game pages say "free web app", guides say "article". Invisible to visitors.
2. /llms.txt: a plain-text map of the site for AI assistants (title, link and one-line description of every page).
Usage from build.py:  import ai_ready; ai_ready.apply(public_dir, name, url, about, tool_prefixes, category)"""
import os, re, json, html

ORG = {'@type': 'Organization', 'name': 'Telar Labs', 'url': 'https://telarlabs.net'}
FAMILY = [
    ('Telar Labs', 'https://telarlabs.net', 'Free tools and guides for teachers, schools and organizers.'),
    ('QuizPolice', 'https://quizpolice.telarlabs.net', 'Free quiz monitoring: see when students leave a Google Forms, Microsoft Forms or Wayground quiz. Plus grade tools and practice games.'),
    ('PizarraPad', 'https://pizarrapad.telarlabs.net', 'Free online whiteboard for the classroom projector, with classroom tools: timer, spinner wheel, name picker, group maker, scoreboard.'),
    ('DraftTrail', 'https://drafttrail.telarlabs.net', 'Free writing-process recorder: see how an essay was written, step by step. Plus writing tools and guides on AI and student writing.'),
    ('Tixward', 'https://tixward.telarlabs.net', 'Free event tickets, bookings, donation and collection pages, plus free school and event tools: scoresheets, certificates, raffles, Secret Santa.'),
    ('Telar Clips', 'https://clips.telarlabs.net', 'Free motion backgrounds, illustrated scenes and green screens for videos, programs and greetings.'),
    ('Telar Stories', 'https://stories.telarlabs.net', 'Free narrated picture-book story videos for kids, with printable activity sheets.'),
]
SKIP_LLMS = ('/privacy/', '/terms/', '/contact/', '/404.html')


def _meta(s):
    t = re.search(r'<title>(.*?)</title>', s, re.S)
    d = re.search(r'<meta name="description" content="([^"]*)"', s)
    title = html.unescape(t.group(1).strip()) if t else ''
    if ' | ' in title: title = title.rsplit(' | ', 1)[0]
    return title, html.unescape(d.group(1)) if d else ''


def _paths(pub, url):
    try: sm = open(os.path.join(pub, 'sitemap.xml'), encoding='utf-8').read()
    except OSError: return []
    out = []
    for loc in re.findall(r'<loc>(.*?)</loc>', sm):
        p = loc.replace(url, '', 1) or '/'
        f = os.path.join(pub, p.lstrip('/'), 'index.html') if p.endswith('/') else os.path.join(pub, p.lstrip('/'))
        if os.path.exists(f): out.append((p, f))
    return out


def apply(pub, name, url, about, tool_prefixes=('/tools/',), category='EducationalApplication', guide_prefixes=('/guides/',), skip_prefixes=()):
    url = url.rstrip('/')
    groups = {'Tools': [], 'Guides': [], 'Pages': []}
    for p, f in _paths(pub, url):
        s = open(f, encoding='utf-8').read()
        s = re.sub(r'<script type="application/ld\+json" id="ld-site">.*?</script>', '', s, flags=re.S)
        title, desc = _meta(s)
        full = url + p
        ld = None
        is_tool = any(p.startswith(x) and p != x for x in tool_prefixes)
        is_guide = any(p.startswith(x) and p != x for x in guide_prefixes)
        if any(p.startswith(x) for x in skip_prefixes):
            pass
        elif p == '/':
            ld = {'@context': 'https://schema.org', '@graph': [
                dict(ORG, **{'@id': 'https://telarlabs.net/#org'}),
                {'@type': 'WebSite', 'name': name, 'url': url + '/', 'description': desc or about, 'publisher': {'@id': 'https://telarlabs.net/#org'}},
                {'@type': 'WebApplication', 'name': name, 'url': url + '/', 'description': about, 'applicationCategory': category,
                 'operatingSystem': 'Any (works in a web browser)', 'isAccessibleForFree': True,
                 'offers': {'@type': 'Offer', 'price': '0', 'priceCurrency': 'USD'}, 'publisher': {'@id': 'https://telarlabs.net/#org'}}]}
        elif is_tool and 'application/ld+json' not in s:
            ld = {'@context': 'https://schema.org', '@type': 'WebApplication', 'name': title, 'url': full, 'description': desc,
                  'applicationCategory': category, 'operatingSystem': 'Any (works in a web browser)', 'isAccessibleForFree': True,
                  'offers': {'@type': 'Offer', 'price': '0', 'priceCurrency': 'USD'}, 'isPartOf': {'@type': 'WebSite', 'name': name, 'url': url + '/'}, 'publisher': ORG}
        elif is_guide and 'application/ld+json' not in s:
            ld = {'@context': 'https://schema.org', '@type': 'Article', 'headline': title[:110], 'description': desc, 'url': full,
                  'mainEntityOfPage': full, 'author': ORG, 'publisher': ORG, 'isAccessibleForFree': True}
        if ld:
            tag = '<script type="application/ld+json" id="ld-site">' + json.dumps(ld, ensure_ascii=False).replace('</', '<\\/') + '</script>'
            s = s.replace('</head>', tag + '</head>', 1)
        open(f, 'w', encoding='utf-8').write(s)
        if p == '/' or p.endswith(SKIP_LLMS) or not title: continue
        line = f'- [{title}]({full})' + (f': {desc}' if desc else '')
        groups['Tools' if is_tool else 'Guides' if is_guide else 'Pages'].append(line)
    out = [f'# {name}', '', f'> {about}', '',
           f'{name} is free to use, with no sign-up, and works in any web browser on phones and computers. It is made by Telar Labs (https://telarlabs.net), a small independent studio.', '']
    for g in ('Tools', 'Guides', 'Pages'):
        if groups[g]: out += [f'## {g}', ''] + groups[g] + ['']
    out += ['## Other free tools from Telar Labs', ''] + [f'- [{n}]({u}): {d}' for n, u, d in FAMILY if u.rstrip('/') != url] + ['']
    open(os.path.join(pub, 'llms.txt'), 'w', encoding='utf-8').write('\n'.join(out))
