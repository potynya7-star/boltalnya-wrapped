"""Turn stats.json into site/data.js: assigns chat-wide crowns and personal titles."""
import json, sys

src, out = sys.argv[1], sys.argv[2]
d = json.load(open(src, encoding='utf-8'))
P = d['people']
MIN_RATE = 150   # rate-based titles need enough messages to be fair
MAX_CROWNS = 3


def rate(k):
    return lambda p: p[k] / p['msgs'] if p['msgs'] >= MIN_RATE else -1


# key, title, description, metric, unit text
TITLES = [
    ('msgs', 'Болтун года', 'больше всех сообщений в чате', lambda p: p['msgs'], lambda p: f"{p['msgs']:,} сообщений"),
    ('react_recv', 'Звезда реакций', 'собрал больше всех реакций', lambda p: p['react_recv'], lambda p: f"{p['react_recv']:,} реакций"),
    ('replies_got', 'Душа беседы', 'тебе отвечают чаще всех', lambda p: p['replies_got'], lambda p: f"{p['replies_got']:,} ответов"),
    ('avg_len', 'Писатель романов', 'самые длинные сообщения', lambda p: p['avg_len'] if p['msgs'] >= MIN_RATE else -1, lambda p: f"{p['avg_len']} символов в среднем"),
    ('night', 'Ночная сова', 'пишет с полуночи до пяти утра', rate('night'), lambda p: f"{round(100*p['night']/p['msgs'])}% сообщений ночью"),
    ('morning', 'Ранняя пташка', 'пишет с пяти до девяти утра', rate('morning'), lambda p: f"{round(100*p['morning']/p['msgs'])}% сообщений утром"),
    ('react_given', 'Щедрый лайкер', 'ставит больше всех реакций', lambda p: p['react_given'], lambda p: f"{p['react_given']:,} реакций поставлено"),
    ('stickers', 'Стикерный маньяк', 'больше всех стикеров', lambda p: p['stickers'], lambda p: f"{p['stickers']:,} стикеров"),
    ('voice', 'Голос чата', 'больше всех минут голосовых', lambda p: p['voice_min'], lambda p: f"{p['voice_min']} минут войсов"),
    ('circles', 'Кружочник', 'больше всех кружочков', lambda p: p['circles'], lambda p: f"{p['circles']:,} кружочков"),
    ('swears', 'Сапожник', 'больше всех мата на сообщение', rate('swears'), lambda p: f"{p['swears']:,} матов"),
    ('laughs', 'Хохотун', 'чаще всех смеётся', rate('laughs'), lambda p: f"{p['laughs']:,} раз поржал"),
    ('questions', 'Почемучка', 'больше всех вопросов', rate('questions'), lambda p: f"{round(100*p['questions']/p['msgs'])}% сообщений с вопросом"),
    ('caps', 'КАПСЛОКЕР', 'ПИШЕТ КАПСОМ', rate('caps'), lambda p: f"{p['caps']:,} сообщений капсом"),
    ('media', 'Мемолог', 'больше всех фото, гифок и видео', lambda p: p['photos'] + p['gifs'] + p['videos'], lambda p: f"{p['photos'] + p['gifs'] + p['videos']:,} мемов и медиа"),
    ('starters', 'Заводила', 'оживляет чат после тишины', lambda p: p['starters'], lambda p: f"{p['starters']} раз разбудил чат"),
    ('last_words', 'Последнее слово', 'после него чат замолкает', lambda p: p['last_words'], lambda p: f"{p['last_words']} раз оставил последнее слово"),
    ('streak', 'Марафонец', 'больше всех дней подряд в чате', lambda p: p['streak'], lambda p: f"{p['streak']} дней подряд"),
    ('edits', 'Редактор', 'чаще всех правит сообщения', rate('edits'), lambda p: f"{p['edits']:,} правок"),
    ('links', 'Ссыльщик', 'больше всех ссылок', lambda p: p['links'], lambda p: f"{p['links']:,} ссылок"),
    ('ghost', 'Призрак', 'реагирует чаще, чем пишет', lambda p: p['react_given'] / p['msgs'], lambda p: f"{p['react_given']} реакций на {p['msgs']} сообщений"),
]

ranked = {}
for key, title, desc, f, fmt in TITLES:
    ranked[key] = sorted(P, key=f, reverse=True)

# chat-wide crowns: one holder per title, at most MAX_CROWNS per person
crowns = {p['id']: [] for p in P}
leaderboards = []
for key, title, desc, f, fmt in TITLES:
    holder = next(p for p in ranked[key] if len(crowns[p['id']]) < MAX_CROWNS)
    crowns[holder['id']].append(key)
    leaderboards.append({'key': key, 'title': title, 'desc': desc, 'holder': holder['name'],
                         'top': [[p['name'], fmt(p)] for p in ranked[key][:5]]})

meta = {k: (t, ds, fmt) for k, t, ds, f, fmt in TITLES}
n = len(P)
for p in P:
    # percentile place per title, best ones become the personal title
    places = []
    for key, *_ in TITLES:
        pos = next(i for i, q in enumerate(ranked[key]) if q['id'] == p['id'])
        if meta[key][2] and pos < n:
            places.append((pos, key))
    places.sort()
    p['crowns'] = [{'key': k, 'title': meta[k][0], 'desc': meta[k][1], 'value': meta[k][2](p)} for k in crowns[p['id']]]
    own = [(pos, k) for pos, k in places if k not in crowns[p['id']]][:3]
    p['titles'] = [{'key': k, 'title': meta[k][0], 'desc': meta[k][1], 'value': meta[k][2](p), 'place': pos + 1} for pos, k in own]
    p['rank'] = sorted(P, key=lambda q: -q['msgs']).index(p) + 1

for p in P:
    for t in p['crowns'] + p['titles']:
        t['value'] = t['value'].replace(',', '\u00a0')
for l in leaderboards:
    l['top'] = [[n, v.replace(',', '\u00a0')] for n, v in l['top']]
d['chat']['leaderboards'] = leaderboards
d['chat']['participants'] = n
with open(out, 'w', encoding='utf-8') as fh:
    fh.write('window.WRAPPED = ')
    json.dump(d, fh, ensure_ascii=False)
    fh.write(';\n')
for p in P[:2]:
    print(p['name'], [c['title'] for c in p['crowns']], [t['title'] + str(t['place']) for t in p['titles']])
