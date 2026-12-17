import json, sys, re, collections, datetime

src, out = sys.argv[1], sys.argv[2]
MIN_MSGS = 20
d = json.load(open(src, encoding='utf-8'))
msgs = [x for x in d['messages'] if x['type'] == 'message' and x.get('from_id')]
byid = {x['id']: x for x in msgs}

def text_of(x):
    t = x.get('text', '')
    if isinstance(t, list):
        t = ''.join(p if isinstance(p, str) else p.get('text', '') for p in t)
    return t

EMOJI_RE = re.compile('[\U0001F300-\U0001FAFF\u2600-\u27BF\U0001F1E6-\U0001F1FF]')
WORD_RE = re.compile(r"[a-zа-яё]+", re.I)
LAUGH_RE = re.compile(r'(а?х[ах]{3,}|[хx]а[хx]а|лол|кек|ору|ржу|😂|🤣|\){3,})', re.I)
SWEAR_RE = re.compile(r'(х[уy][йяеёи]|пизд|\bе[бп]а|\bеб[ау]|ёб|бля|сук[аи]|муда|залуп|пидор|гандон|хуе)', re.I)
STOP = set("""и в во не что он на я с со как а то все она так его но да ты к у же вы за бы по только ее мне было вот от меня еще нет о из ему теперь когда даже ну вдруг ли если уже или ни быть был него до вас нибудь опять уж вам ведь там потом себя ничего ей может они тут где есть надо ней для мы тебя их чем была сам чтоб без будто чего раз тоже себе под будет ж тогда кто этот того потому этого какой совсем ним здесь этом один почти мой тем чтобы нее сейчас были куда зачем всех никогда можно при наконец два об другой хоть после над больше тот через эти нас про всего них какая много разве три эту моя впрочем хорошо свою этой перед иногда лучше чуть том нельзя такой им более всегда конечно всю между это мб че чё щас просто типа короче вообще вроде ещё ето там тоже тебе мне меня есть было будет нет да ну так вот это как что кто где когда the a to is of and in it you i that for on with be this are был была были буду будешь будем либо пока хотя вон тд кстати очень всё ваще щас такое такой чето чтото чтоб тока""".split())

def tod(dt):
    return datetime.datetime.fromisoformat(dt)

people = collections.defaultdict(lambda: {
    'msgs': 0, 'chars': 0, 'words': 0, 'hours': [0]*24, 'weekdays': [0]*7, 'months': [0]*12,
    'days': collections.Counter(), 'wordc': collections.Counter(), 'emojic': collections.Counter(),
    'stickers': 0, 'sticker_emoji': collections.Counter(), 'voice': 0, 'voice_sec': 0, 'circles': 0,
    'photos': 0, 'gifs': 0, 'videos': 0, 'audio': 0, 'links': 0, 'edits': 0, 'laughs': 0, 'swears': 0,
    'questions': 0, 'caps': 0, 'replies_to': collections.Counter(), 'replied_by': collections.Counter(),
    'react_recv': 0, 'react_recv_emoji': collections.Counter(), 'react_given': 0,
    'react_given_emoji': collections.Counter(), 'reacted_to': collections.Counter(),
    'best_msg': None, 'longest': None, 'first': None, 'starters': 0, 'last_words': 0, 'names': collections.Counter(),
    'forwards': 0, 'polls': 0,
})
total_hours = [0]*24
total_days = collections.Counter()
global_words = collections.Counter()
global_emoji = collections.Counter()
top_reacted = []

prev_t = None
prev_sender = None
for x in msgs:
    uid = x['from_id']; p = people[uid]
    p['names'][x.get('from') or '?'] += 1
    dt = tod(x['date']); t = int(x['date_unixtime'])
    txt = text_of(x)
    p['msgs'] += 1
    p['chars'] += len(txt)
    ws = WORD_RE.findall(re.sub(r'https?://\S+|www\.\S+|\S+\.(com|ru|tv|be)\S*', '', txt.lower()))
    p['words'] += len(ws)
    for w in ws:
        if len(w) >= 3 and w not in STOP:
            p['wordc'][w] += 1; global_words[w] += 1
    for e in EMOJI_RE.findall(txt):
        p['emojic'][e] += 1; global_emoji[e] += 1
    p['hours'][dt.hour] += 1; p['weekdays'][dt.weekday()] += 1; p['months'][dt.month-1] += 1
    day = dt.date().isoformat(); p['days'][day] += 1
    total_hours[dt.hour] += 1; total_days[day] += 1
    mt = x.get('media_type')
    if mt == 'sticker':
        p['stickers'] += 1
        if x.get('sticker_emoji'): p['sticker_emoji'][x['sticker_emoji']] += 1
    elif mt == 'voice_message':
        p['voice'] += 1; p['voice_sec'] += x.get('duration_seconds', 0) or 0
    elif mt == 'video_message':
        p['circles'] += 1
    elif mt == 'animation': p['gifs'] += 1
    elif mt == 'video_file': p['videos'] += 1
    elif mt == 'audio_file': p['audio'] += 1
    if 'photo' in x: p['photos'] += 1
    if 'poll' in x: p['polls'] += 1
    if 'forwarded_from' in x: p['forwards'] += 1
    if 'edited' in x: p['edits'] += 1
    p['links'] += sum(1 for e in x.get('text_entities', []) if e['type'] in ('link', 'text_link'))
    if LAUGH_RE.search(txt): p['laughs'] += 1
    p['swears'] += len(SWEAR_RE.findall(txt))
    if '?' in txt: p['questions'] += 1
    letters = [c for c in txt if c.isalpha()]
    if len(letters) >= 5 and all(c.isupper() for c in letters): p['caps'] += 1
    r = x.get('reply_to_message_id')
    if r and r in byid:
        to = byid[r]['from_id']
        if to != uid:
            p['replies_to'][to] += 1; people[to]['replied_by'][uid] += 1
    rc = 0
    for re_ in x.get('reactions', []):
        em = re_.get('emoji') or ('custom' if re_.get('type') == 'custom_emoji' else re_.get('type'))
        rc += re_.get('count', 0)
        p['react_recv_emoji'][em] += re_.get('count', 0)
        for g in re_.get('recent', []):
            gid = g.get('from_id')
            if gid and gid != uid:
                people[gid]['react_given'] += 1; people[gid]['react_given_emoji'][em] += 1
                people[gid]['reacted_to'][uid] += 1
    p['react_recv'] += rc
    snippet = txt.strip()[:280]
    kind = mt or ('photo' if 'photo' in x else None)
    if rc and (p['best_msg'] is None or rc > p['best_msg']['reactions']):
        p['best_msg'] = {'text': snippet, 'kind': kind, 'reactions': rc, 'date': x['date'], 'id': x['id']}
    if rc >= 3:
        top_reacted.append({'from': uid, 'text': snippet, 'kind': kind, 'reactions': rc, 'date': x['date']})
    if txt and (p['longest'] is None or len(txt) > p['longest']['len']):
        p['longest'] = {'len': len(txt), 'text': txt.strip()[:400], 'date': x['date']}
    if p['first'] is None:
        p['first'] = {'text': snippet or ('[' + (kind or 'медиа') + ']'), 'date': x['date']}
    if prev_t is None or t - prev_t >= 3*3600:
        p['starters'] += 1
        if prev_sender: people[prev_sender]['last_words'] += 1
    prev_t = t; prev_sender = uid

def streak(days):
    ds = sorted(datetime.date.fromisoformat(k) for k in days)
    best = cur = 1 if ds else 0
    for a, b in zip(ds, ds[1:]):
        cur = cur + 1 if (b - a).days == 1 else 1
        best = max(best, cur)
    return best

result_people = {}
for uid, p in people.items():
    if p['msgs'] < MIN_MSGS:
        continue
    name = p['names'].most_common(1)[0][0]
    peak_day = p['days'].most_common(1)[0]
    result_people[uid] = {
        'id': uid, 'name': name, 'msgs': p['msgs'], 'chars': p['chars'], 'words': p['words'],
        'avg_len': round(p['chars'] / p['msgs'], 1), 'active_days': len(p['days']), 'streak': streak(p['days']),
        'peak_day': {'date': peak_day[0], 'msgs': peak_day[1]},
        'hours': p['hours'], 'weekdays': p['weekdays'], 'months': p['months'],
        'top_words': p['wordc'].most_common(10), 'top_emoji': p['emojic'].most_common(5),
        'stickers': p['stickers'], 'top_sticker_emoji': p['sticker_emoji'].most_common(3),
        'voice': p['voice'], 'voice_min': round(p['voice_sec'] / 60, 1), 'circles': p['circles'],
        'photos': p['photos'], 'gifs': p['gifs'], 'videos': p['videos'], 'audio': p['audio'],
        'links': p['links'], 'edits': p['edits'], 'laughs': p['laughs'], 'swears': p['swears'],
        'questions': p['questions'], 'caps': p['caps'], 'forwards': p['forwards'], 'polls': p['polls'],
        'night': sum(p['hours'][0:5]), 'morning': sum(p['hours'][5:9]),
        'replies_to': p['replies_to'].most_common(3), 'replied_by': p['replied_by'].most_common(3),
        'replies_sent': sum(p['replies_to'].values()), 'replies_got': sum(p['replied_by'].values()),
        'react_recv': p['react_recv'], 'react_recv_emoji': p['react_recv_emoji'].most_common(5),
        'react_given': p['react_given'], 'react_given_emoji': p['react_given_emoji'].most_common(5),
        'reacted_to': p['reacted_to'].most_common(3),
        'best_msg': p['best_msg'], 'longest': p['longest'], 'first': p['first'],
        'starters': p['starters'], 'last_words': p['last_words'],
    }

names = {uid: v['name'] for uid, v in result_people.items()}
for v in result_people.values():
    for k in ('replies_to', 'replied_by', 'reacted_to'):
        v[k] = [[names.get(u, people[u]['names'].most_common(1)[0][0] if people[u]['names'] else u), c] for u, c in v[k]]
top_reacted.sort(key=lambda r: -r['reactions'])
for r in top_reacted:
    r['from'] = names.get(r['from'], r['from'])

peak = total_days.most_common(1)[0]
res = {
    'chat': {'name': d['name'], 'from': msgs[0]['date'][:10], 'to': msgs[-1]['date'][:10],
             'msgs': len(msgs), 'senders': len(people), 'hours': total_hours,
             'peak_day': {'date': peak[0], 'msgs': peak[1]},
             'top_words': global_words.most_common(30), 'top_emoji': global_emoji.most_common(10),
             'top_reacted': top_reacted[:15]},
    'people': sorted(result_people.values(), key=lambda v: -v['msgs']),
}
json.dump(res, open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(len(result_people), 'people;', peak)
