"""Rebuild voc.json for 5 buckets after the Dec-2026 review top-up.

Buckets: DE/Prevention, DE/Treatment, ES/Prevention, ES/Treatment, IT/Treatment.
(FR/Prevention, FR/Treatment, IT/Prevention keep their existing voc.json.)

Why: until 2026-12 the qualitative part of ES/Prevention was a copy of FR/Prevention and
IT/Treatment + ES/Treatment were copies of FR/Treatment. The old raw files for IT/ES also
held UK / FR / DE reviews (no country field). See reviews/README-2026-12.md.

Input per bucket: reviews/{CODE}/{Seg}/reviews_merged_2026-12.json
  = old scrape (country-verified or home-language only) + manual Dec-2026 paste
    (reviews/_manual_2026-12_parsed.json, home country only), deduplicated.
  ratingInferred = star filter missing in the pasted page, rating set by reading the text.

Method (deterministic, re-runnable):
  - themes tagged with multilingual keyword rules (_voc_themes.py) on title + body
  - negative topic % = share of 1-3 star reviews mentioning the theme
  - positive topic % = share of 4-5 star reviews mentioning the theme
  - expectations / motivations / usage % = share of ALL reviews mentioning it
  - quotes: real reviews, translated to English by hand (QUOTES below)
  - review browser: original language (machine translation was not available)
"""
import json, os, re, sys
from collections import Counter

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)
from _voc_themes import T_TREAT, T_PREV, LABELS, tag  # noqa: E402

BUCKETS = [('DE', 'Prevention'), ('DE', 'Treatment'), ('ES', 'Prevention'), ('ES', 'Treatment'), ('IT', 'Treatment')]
CNAME = {'DE': 'German', 'ES': 'Spanish', 'IT': 'Italian'}

REASON = {
    'not_work': 'Live lice found after following the instructions; many switch to another product',
    'nits': 'Adult lice die but nits survive, so lice hatch again and a second round is needed',
    'greasy': 'Oily / silicone base is hard to wash out, needs several shampoos, leaves floors slippery',
    'comb': 'Comb missing, flimsy, teeth too wide, or arrived used',
    'smell_bad': 'Strong chemical / alcohol smell, hard to tolerate for small children',
    'irritation': 'Burning, itching, irritated eyes or breathing discomfort reported',
    'hair_damage': 'Hair left dry, brittle or hard to comb after treatment',
    'damaged': 'Box opened, bottle leaking, parts missing, expired or apparently used',
    'price': 'Price felt high for the amount; bottle too small for long or thick hair',
    'works': 'Lice gone after treatment; parents relieved',
    'one_app': 'A single application was enough',
    'fast': 'Quick to act / short contact time',
    'easy': 'Simple to apply at home, also on children',
    'gentle': 'Gentle on scalp and hair, no harsh chemicals',
    'smell_ok': 'Smell neutral or pleasant compared with older lice products',
    'value': 'Good value, cheaper than the pharmacy',
    'beats_others': 'Worked after pharmacy or other brands had failed',
    'no_efficacy': 'Used as directed but the child still caught lice',
    'mislabel': 'Bought expecting it to kill lice; it is preventive only',
    'smell_good': 'Children accept it because the scent is pleasant (strawberry, apple, tea tree)',
    'detangle': 'Doubles as detangler / conditioner, hair soft and easy to comb',
    'not_greasy': 'Leaves no greasy film or residue',
    'natural': 'Natural / tea-tree / insecticide-free formula appreciated',
    'peace': 'Gives parents a feeling of safety during outbreaks',
}
LABELS = dict(LABELS)
LABELS['damaged_prev'] = 'Defective product or packaging (bands tear, sprayer, leaks)'
PREV_OVR = {
    'greasy': ('Greasy / sticky hair or residue', 'Hair looks greasy, sticky or dull after spraying; child goes to school like that'),
    'damaged': ('Defective product or packaging (bands tear, sprayer, leaks)', 'Hair bands tear, sprayer broken, bottle leaking or without a seal'),
    'price': ('Too expensive / small bottle', 'Daily use empties a small bottle quickly'),
    'irritation': ('Scalp irritation / dry hair', 'Itching, redness or dry hair after daily use'),
    'works': ('Worked — no lice during outbreaks', 'Children stayed lice-free while classmates had lice'),
    'easy': ('Easy daily routine', 'Quick to apply every morning before school / Kita'),
}

QUOTES = {
 ('IT','Treatment'): {
  'not_work': ['It did nothing — just like a normal shampoo.', 'Not satisfied at all, I noticed no effect, not to mention the oil dripping everywhere.'],
  'comb': ['Bottle and box arrived intact but the comb is missing and we have no time to return and reorder. Shame.', 'The product was open and I found a hair on the comb — bottle and comb were wet, it looks already used.'],
  'nits': ['Not effective on nits.', 'Unless you go through every millimetre with the comb, the nits don\'t come off and the lice don\'t die.'],
  'greasy': ['Very hard to wash out. Hair stays sticky and greasy even after two washes — and it didn\'t solve the problem.', 'Hard to squeeze out of the bottle because it is too sticky.'],
  'damaged': ['Product arrived with parts missing and no way to return it.', 'The box arrived damaged and the bottle was leaking, so it had probably been opened before.'],
  'price': ['A product like many others but much more expensive, not easy to apply and with unsatisfying results.'],
  'works': ['I bought 3 lice shampoos from other brands and this is the best of them all.', 'Bought it before, it does its job. Recommended!'],
  'fast': ['Of all products this is the one I like best — quick to use, and two shampoos remove the oily residue.', 'I\'ve tried several but none as effective and fast as this one!'],
  'beats_others': ['We used pharmacy products that didn\'t help. After the first use this one worked flawlessly.', 'Stronger than other products, although several treatments are still needed.'],
  'easy': ['The box says 5 minutes but it\'s really 10 to kill lice and nits. Simple to use.'],
  'one_app': ['Really excellent — one pass removed all the lice.', 'Problem solved with the first application! Super.'],
  'value': ['Excellent for the price too, better than the usual shampoos.', 'The best by far, great price.'],
  'comb_pos': ['Better comb than the ones usually included!', 'Great product — and the comb is included!'],
 },
 ('ES','Treatment'): {
  'not_work': ['Completely useless, don\'t throw your money away... they came out alive and kicking.', 'Honestly, after using the product we\'re exactly where we started.'],
  'damaged': ['The liquid was loose in the box, crushed and open — it spilled everywhere.', 'The lotion expired in 2020 and the shampoo in 2023 — should I use it or not?'],
  'nits': ['After a second use my daughter still had live nits, which shouldn\'t happen.', 'It doesn\'t fully get rid of lice and nits, and the smell is so strong it gets into your throat.'],
  'comb': ['Very oily, the comb is hard to clean, flimsy and the teeth break.', 'It arrived open, without the cap and without the nit comb. Very disappointed.'],
  'smell_bad': ['Far too strong a smell for a 2.5-year-old. Pure alcohol.', 'A very unpleasant and very strong smell — not recommended for children at all.'],
  'price': ['The size is absolutely ridiculous for the price.'],
  'greasy': ['It\'s just grease on the head — you comb and a few come out, that\'s it.'],
  'works': ['Of all the products I\'ve tried this is the best, because it gets rid of everything.'],
  'beats_others': ['For me the best of all the ones I\'ve tried — I bought it for the good ratings and it was the right call.'],
  'one_app': ['Removes lice at the first go with a single application. I work at a school and recommend it to every parent.', 'Very good, it worked the first time, but I\'ll repeat it to be safe.'],
  'fast': ['In just 10 minutes of application you see the results! Best to use the shampoo afterwards.', 'I\'ve bought it several times. For me the best — leaves hair fine and kills them fast.'],
  'value': ['Other treatments cost more than double, so I recommend it.', 'According to my sister it\'s the best value for money.'],
  'easy': ['Practical and easy to use. Does its job and is comfortable for treating the hair.'],
  'comb_pos': ['Without doubt the best product I\'ve tried. Apply it, then use the included nit comb. Leaves hair totally clean.'],
 },
 ('ES','Prevention'): {
  'no_efficacy': ['As soon as we switched to this product my daughter got lice — she had never had them before.', 'Maybe the lice have built up resistance, but this product just doesn\'t work.'],
  'greasy': ['We didn\'t like it at all. It leaves hair sticky and smelling bad.', 'Leaves hair disgusting, as if you\'d sprayed hairspray on it.'],
  'damaged': ['I like this product a lot but it had no safety cap — it looked used or like a tester.', 'Arrived with the bottle completely broken, open and wet. A shame, because the product is very good.'],
  'smell_bad': ['I can\'t stand the smell, it\'s very intense — I had to apply it on the terrace and ended up throwing it away.'],
  'price': ['Very expensive for such a small bottle that runs out very fast.'],
  'works': ['We\'ve used it for years with the kids and they\'ve never had lice, even though classmates did.'],
  'smell_good': ['My daughter loves its strawberry smell, and I love being able to spray it on and prevent lice.', 'Bought again — works well for my daughter as protection, soft hair and a nice smell.'],
  'detangle': ['Perfect for prevention and for detangling at the same time.', 'Detangles my daughter\'s hair well, although it smells herbal rather than pleasant.'],
  'easy': ['Easy to apply and very practical for daily use. An extra feeling of protection against lice.', 'Perfect as prevention — I use it every day and she hasn\'t had lice again.'],
  'value': ['Over a year of use and not a trace of lice so far. Excellent price.', 'I liked the price and the protection; the smell is the downside, but only while spraying.'],
  'not_greasy': ['Good product, does its job without leaving hair greasy.', 'Doesn\'t make hair dirty. She\'s stayed lice-free though school has warned about 10 times this year.'],
  'natural': ['Natural, vegan, cruelty-free; smells of tea tree — not a scent girls love, but not unpleasant, and it keeps lice away.'],
 },
 ('DE','Prevention'): {
  'damaged': ['They tear too quickly because they\'re not very stretchy (when tying a braid).', 'The effect is debatable, but the durability of the band itself is poor.'],
  'no_efficacy': ['Shipping fast as always, but it did nothing — I don\'t understand the positive reviews.', 'I had high hopes, but it does NOT prevent lice. Save your money!'],
  'smell_bad': ['Very intense smell. The stench stayed in the flat for two weeks.', 'The spray is very pungent — the smell was so intense I couldn\'t get rid of it.'],
  'greasy': ['Can\'t recommend this spray — hair looks very greasy and unkempt.', 'Sticky, and afterwards the hair is greasy.'],
  'works': ['I was sceptical when I ordered it, but it really does help.', 'I have the feeling it works — no more lice brought home from school since.'],
  'smell_good': ['I use it on the kids and myself once a week as prevention. Very pleasant smell.', 'Pleasant smell and easy to massage in — even my kids let me wash their hair with it.'],
  'easy': ['I thought it would stain, but no. Smells fresh, lasts 2 days and then disappears without residue.', 'Treat everything overnight, vacuum the next day — done.'],
  'peace': ['Every few weeks there are lice at kindergarten. I spray my daughter\'s head as a precaution and tie her hair up. So far we\'ve been spared.', 'In over 3 months of use we\'ve had no lice at home.'],
  'detangle': ['Makes my kids\' hair soft and easy to comb, and keeps lice away. The tea-tree smell fades quickly.', 'Very effective for us and the hair combs out beautifully.'],
  'natural': ['The tea-tree smell takes some getting used to, but it works. Since I spray it regularly there are no more lice, regardless of the Kita notices.'],
 },
 ('DE','Treatment'): {
  'not_work': ['If there were minus stars I\'d give minus 5. Keep away, it does nothing at all.', 'No effect. A day after treatment still live lice. Switching to an effective silicone-based one.'],
  'comb': ['The item arrived without a comb — twice.', 'Applied several times, yet the next day there were still lots of live lice in the comb.'],
  'greasy': ['Awful. Doesn\'t spread at all, very oily and doesn\'t help either.', 'Like an oil cap — you wash the hair again and again until the stuff is out!'],
  'nits': ['Easy to apply, hard to wash out, many shampoos needed. Ineffective — new nits even after several treatments.'],
  'damaged': ['Bottle arrived half empty because it had leaked.', 'Opened the box and the lice comb had been used — full of lice and hair.'],
  'irritation': ['Useless waste of money that irritates the skin.'],
  'price': ['Was good, but went from €12 to €32 in 3 months — that\'s outrageous.'],
  'works': ['NitWits was the only thing that helped us against lice.', 'Really good — the best there is right now.'],
  'fast': ['The critters from school were gone very quickly — top product.', 'Some jobs need turbo-fast help. And SOS delivers.'],
  'easy': ['Doesn\'t smell unpleasant and is easy to apply. We had to try several products lately, but LICENER convinced me.', 'Easy to apply, also suitable for prevention, odour-neutral.'],
  'comb_pos': ['Helped well — and the metal comb is especially useful.', 'Product is great, but the included comb isn\'t fine enough; another one removed the dead lice better.'],
  'beats_others': ['Compared with pharmacy products this is the best so far. One application really is enough.', 'A bit oily but works reliably. With other products we had to start again every week.'],
  'one_app': ['Finally enough product for long hair and cheaper than standard 100 ml bottles. Really helps with a single application!', 'I didn\'t want to believe it, but one application really was enough — worth the money!'],
  'gentle': ['I tried a lot before finding this. Works great and above all gentle on the scalp!', 'A very effective lice treatment that\'s gentle on hair and scalp.'],
 },
}

RX = lambda p: re.compile(p, re.I)
WHO = [('Parents', RX(r'tochter|sohn|\bkind|kinder|mama|mutter|figli|bambin|mamma|hij[oa]s?|niñ[oa]s?|peque|\bmam[aá]\b|daughter|son\b|kids')),
       ('Grandparents', RX(r'enkel|\boma\b|\bopa\b|nipot|nonn|niet[oa]|abuel')),
       ('Teachers / carers', RX(r'lehrer|erzieher|kindergarten arbeit|insegnant|maestr|profesor|trabajo en un colegio|kita arbeit')),
       ('Adults for self', RX(r'bei mir|mir selbst|\bich hatte|me li|a mí|me los pego|yo misma|yo mismo|myself'))]
WHEN = [('Outbreak notice at school / Kita', RX(r'aushang|zettel|kita|kindergarten|schule|scuola|asilo|\bcole\b|colegio|guarder|school')),
        ('Recurring infestation', RX(r'immer wieder|wieder |ricorren|di nuovo|otra vez|siempre vienen|cada año|ogni anno|jedes jahr')),
        ('Back to school / season', RX(r'schulanfang|ferien|settembre|inizio (della )?scuola|vuelta al cole|inicio de curso|septiembre|verano|sommer|estate')),
        ('Kept in stock / precaution', RX(r'vorrat|vorsorg|scorta|por si acaso|tener en casa|tenerlo en casa|sicherheitshalber|vorbeug'))]
WHERE = [('Kindergarten / nursery', RX(r'kita|kindergarten|kindi|asilo|guarder')),
         ('School', RX(r'schule|scuola|\bcole\b|colegio|school')),
         ('At home', RX(r'zuhause|zu hause|wohnung|\bbett|sofa|\bcasa\b|home')),
         ('Camp / travel', RX(r'ferienlager|campeggio|campamento|colonias|viaje|urlaub|camp\b'))]
WHAT = [('Long hair', RX(r'lange[ns]? haar|langes haar|capelli lunghi|pelo largo|long hair')),
        ('Thick / curly hair', RX(r'dicke[ns]? haar|locken|ricci|rizado|abundante|afro|curly')),
        ('Several children', RX(r'beide kinder|drei kinder|meine kinder|i miei figli|mis hijos|mis hijas|los niños|3 hijas|2 hijas')),
        ('Sensitive scalp / skin', RX(r'empfindlich|kopfhaut|sensibil|cuero cabelludo|piel atópica|atopi'))]

MOTIV_T = [('Active infestation from school / Kita', 'Lice found after a notice from school or kindergarten', WHEN[0][1]),
           ('Previous product failed', 'Switched after pharmacy or other brands did not work', RX(T_TREAT['beats_others'][1])),
           ('Recommendation (pharmacist, doctor, friend)', 'Bought on advice of a pharmacist, paediatrician or other parents', RX(r'apothek|arzt|kinderarzt|empfohl|farmacist|medico|pediatra|consigliat|farmacéutic|médic|recomend|me lo recomendaron')),
           ('Kept in stock for the next outbreak', 'Bought to have at home for the next case', WHEN[3][1]),
           ('Child-friendly / no insecticides', 'Looking for a gentle option for small children', RX(T_TREAT['gentle'][1])),
           ('Cheaper than the pharmacy', 'Amazon price below pharmacy price', RX(T_TREAT['value'][1]))]
MOTIV_P = [('Outbreak notice at school / Kita', 'Bought when the school or kindergarten reports lice', WHEN[0][1]),
           ('Daily prevention routine', 'Sprayed or used every morning before school', RX(T_PREV['easy'][1])),
           ('Pleasant scent children accept', 'Children do not resist application', RX(T_PREV['smell_good'][1])),
           ('Detangler + protection in one', 'Replaces the usual detangling spray', RX(T_PREV['detangle'][1])),
           ('Natural / tea-tree preference', 'Wants an insecticide-free option', RX(T_PREV['natural'][1])),
           ('Avoid re-infestation after a treatment', 'Used after a lice treatment so it does not come back', RX(r'nach (der|einer) behandlung|dopo il trattamento|después del tratamiento|tras el tratamiento|para que no vuelvan|wieder bekommen|reinfest'))]
USAGE_T = [('First treatment of an active infestation', 'Applied as soon as lice are found', RX(r'erste|prima volta|primera vez|primer|first')),
           ('Repeat round after 7-10 days', 'Second application to catch hatched nits', RX(r'wiederhol|nach \d+ tagen|ripet|dopo \d+ giorni|repet|a los \d+ d[ií]as|semana siguiente|second round')),
           ('Whole family treated', 'Parents and siblings treated together', RX(r'familie|ganze familie|alle|famiglia|tutti|familia|todos')),
           ('Combined with combing', 'Product plus nit comb, strand by strand', RX(T_TREAT['comb'][1]))]
USAGE_P = [('Morning spray before school / Kita', 'Applied daily before the children leave home', RX(r'morgens|jeden morgen|ogni mattina|por la mañana|cada mañana|antes del cole|antes de ir')),
           ('During an outbreak only', 'Started when lice are reported in class', WHEN[0][1]),
           ('As detangler / conditioner', 'Used like a normal leave-in conditioner', RX(T_PREV['detangle'][1])),
           ('On textiles / home', 'Sprayed on bedding, sofa, soft toys', RX(r'textil|bett|sofa|kuschel|kleidung|tessut|ropa|sof[aá]|almohad'))]

EXPECT_T = [('Kills all lice in one go', ['not_work', 'works', 'one_app']), ('Kills the nits too', ['nits']),
            ('Easy to rinse, not greasy', ['greasy']), ('A proper comb included', ['comb']),
            ('Short contact time', ['fast']), ('Arrives sealed and complete', ['damaged']),
            ('Tolerable smell, gentle on children', ['smell_bad', 'smell_ok', 'irritation', 'gentle']),
            ('Enough product at a fair price', ['price', 'value'])]
EXPECT_P = [('Really keeps lice away', ['no_efficacy', 'works']), ('Pleasant, mild scent', ['smell_bad', 'smell_good']),
            ('No greasy or sticky hair', ['greasy', 'not_greasy']), ('Detangles / cares for hair', ['detangle']),
            ('Durable product, intact packaging', ['damaged']), ('Easy daily use', ['easy']),
            ('Fair price for the size', ['price', 'value']), ('Natural formula', ['natural'])]
EXPECT_REASON = {
 'Kills all lice in one go': 'The core promise customers judge the product on',
 'Kills the nits too': 'Surviving nits mean a new round a week later',
 'Easy to rinse, not greasy': 'Oily formulas need many washes and make floors slippery',
 'A proper comb included': 'A fine metal comb is expected in the box',
 'Short contact time': 'Hard to keep small children still for long',
 'Arrives sealed and complete': 'Opened or used-looking boxes destroy trust in a hygiene product',
 'Tolerable smell, gentle on children': 'Used on small children, often several times',
 'Enough product at a fair price': 'Long hair and several children need more product',
 'Really keeps lice away': 'Parents judge prevention only by whether the child catches lice',
 'Pleasant, mild scent': 'Daily use on children; strong smells cause rejection',
 'No greasy or sticky hair': 'The child goes to school with it every day',
 'Detangles / cares for hair': 'Extra benefit that justifies daily use',
 'Durable product, intact packaging': 'Bands that tear and broken sprayers are top complaints',
 'Easy daily use': 'Must fit a rushed school morning',
 'Fair price for the size': 'Daily use empties small bottles quickly',
 'Natural formula': 'Insecticide-free options preferred for daily use',
}
STYLE_NEG, STYLE_POS = 'pill-red', 'pill-green'


def pct(x):
    return f'{x:.1f}%'


def build(code, seg):
    rs = json.load(open(os.path.join(BASE, code, seg, 'reviews_merged_2026-12.json'), encoding='utf-8'))
    T = T_TREAT if seg == 'Treatment' else T_PREV
    for r in rs:
        r['_t'] = (r['title'] + ' . ' + r['body'])
        r['tags'] = tag(r['_t'], T)
    n = len(rs)
    neg = [r for r in rs if r['rating'] <= 3]
    pos = [r for r in rs if r['rating'] >= 4]
    star = [sum(1 for r in rs if r['rating'] == s) for s in range(1, 6)]
    avg = round(sum(r['rating'] for r in rs) / n, 2)
    share = lambda k, base: 100 * sum(k in r['tags'] for r in base) / max(1, len(base))

    def topics(side, base):
        out = []
        for k, (kind, _) in T.items():
            if kind not in (side, 'both'):
                continue
            p = share(k, base)
            if p < 3:
                continue
            hits = [r for r in base if k in r['tags']]
            co = Counter(t for r in hits for t in r['tags'] if t != k and T[t][0] in (side, 'both'))
            avg_k = sum(r['rating'] for r in hits) / len(hits)
            bullets = [f'{len(hits)} of {len(base)} {"1-3" if side == "neg" else "4-5"}★ reviews mention it',
                       f'Average rating of these reviews: {avg_k:.1f}★']
            if co:
                bullets.append('Often mentioned together with: ' + ', '.join(LABELS[t].split(' — ')[0].split(' (')[0].lower() for t, _ in co.most_common(2)))
            label = LABELS['damaged_prev'] if (k == 'damaged' and seg == 'Prevention') else LABELS[k]
            reason = REASON[k]
            if seg == 'Prevention' and k in PREV_OVR:
                label, reason = PREV_OVR[k]
            if k == 'comb':
                label = 'Comb missing, flimsy or used' if side == 'neg' else 'Good comb included'
            out.append({'label': label, 'reason': reason, 'pct': pct(p), 'bullets': bullets,
                        'quotes': ['"' + q + '"' for q in QUOTES[(code, seg)].get(k + '_pos' if (side == 'pos' and k == 'comb') else k, [])][:2], '_k': k, '_p': p})
        out.sort(key=lambda x: -x['_p'])
        return out

    negT, posT = topics('neg', neg), topics('pos', pos)

    def chart(defs):
        return {'labels': [d[0] for d in defs],
                'pos': [sum(1 for r in pos if d[1].search(r['_t'])) for d in defs],
                'neg': [sum(1 for r in neg if d[1].search(r['_t'])) for d in defs]}

    def rows(defs):
        out = [{'label': d[0], 'reason': d[1], 'pct': pct(100 * sum(1 for r in rs if d[2].search(r['_t'])) / n)} for d in defs]
        return sorted(out, key=lambda x: -float(x['pct'][:-1]))

    exp = []
    for label, keys in (EXPECT_T if seg == 'Treatment' else EXPECT_P):
        p = 100 * sum(1 for r in rs if set(keys) & set(r['tags'])) / n
        exp.append({'label': label, 'reason': EXPECT_REASON[label], 'pct': pct(p)})
    exp.sort(key=lambda x: -float(x['pct'][:-1]))

    who = chart(WHO)
    neg12 = 100 * (star[0] + star[1]) / n
    pos45 = 100 * (star[3] + star[4]) / n
    top_neg = negT[0]['label'].lower() if negT else ''
    top_pos = posT[0]['label'].lower() if posT else ''
    seg_word = 'treatment' if seg == 'Treatment' else 'prevention'
    cp = (f'{CNAME[code]} lice-{seg_word} buyers are overwhelmingly <b>parents</b> of kindergarten- and school-age children; '
          f'reviews mention school or Kita in {sum(1 for r in rs if WHEN[0][1].search(r["_t"]))} of {n} cases. '
          + ('Purchases are triggered by an <b>active infestation</b>, often after another product failed.' if seg == 'Treatment'
             else 'Use is a <b>daily routine</b> during outbreak periods; scent and hair feel decide whether children accept it.'))
    cs = (f'{neg12:.0f}% of reviews are 1-2★ and {pos45:.0f}% are 4-5★. The most frequent complaint is <b>{top_neg}</b> '
          f'({negT[0]["pct"]} of 1-3★ reviews); the most frequent praise is <b>{top_pos}</b> ({posT[0]["pct"]} of 4-5★ reviews).')

    def ins(kind, items):
        bg, col = ('#fee2e2', '#991b1b') if kind == 'neg' else ('#dcfce7', '#166534')
        return [{'type': t, 'badgeBg': bg, 'badgeColor': col, 'finding': f, 'implication': i} for t, f, i in items]

    k1 = negT[0] if negT else None
    if seg == 'Treatment':
        nits = share('nits', neg); comb = share('comb', neg); dmg = share('damaged', neg); greasy = share('greasy', neg)
        negI = ins('neg', [
            ('Root Cause', f'"{k1["label"]}" is the top complaint ({k1["pct"]} of 1-3★). Many of these reviews describe live lice right after the first round.',
             'Set expectations on the listing: correct dose for long hair, contact time, combing and a repeat after 7-10 days.'),
            ('Pattern', f'Nits are named in {nits:.0f}% and the comb in {comb:.0f}% of 1-3★ reviews.',
             'Say plainly what the product does to nits and show the comb in the image stack.'),
            ('Operations', f'Opened, incomplete, expired or used-looking packs appear in {dmg:.0f}% of 1-3★ reviews; greasy / hard-to-rinse in {greasy:.0f}%.',
             'Sealed packaging and a clear rinse instruction remove avoidable 1★ reviews.')])
        posI = ins('pos', [
            ('Opportunity', f'"{posT[0]["label"]}" is the leading praise ({posT[0]["pct"]} of 4-5★).', 'Lead with the outcome parents want: lice gone, in one round where proven.'),
            ('Pattern', f'"Worked where others failed" appears in {share("beats_others", pos):.0f}% of 4-5★ reviews.', 'Position as the answer after pharmacy products failed (without naming competitors).'),
            ('Opportunity', f'Speed is praised in {share("fast", pos):.0f}% and easy application in {share("easy", pos):.0f}% of 4-5★ reviews.', 'Put the contact time in minutes in the title.')])
    else:
        sm = share('smell_bad', neg); gr = share('greasy', neg); dmg = share('damaged', neg)
        negI = ins('neg', [
            ('Root Cause', f'"{k1["label"]}" leads the complaints ({k1["pct"]} of 1-3★): parents read prevention as a guarantee.',
             'Frame as risk reduction during outbreaks plus a clear daily routine, not as 100% protection.'),
            ('Pattern', f'Smell ({sm:.0f}%) and greasy / sticky hair ({gr:.0f}%) drive the rest of the 1-3★ reviews.',
             'Describe scent and hair feel honestly; these decide whether children accept daily use.'),
            ('Operations', f'Defective or damaged products appear in {dmg:.0f}% of 1-3★ reviews.', 'Show the cap / sprayer lock or band durability in images.')])
        posI = ins('pos', [
            ('Opportunity', f'"{posT[0]["label"]}" is the top praise ({posT[0]["pct"]} of 4-5★), usually tied to an outbreak in class.', 'Use the school/Kita outbreak context in hero image and bullet 1.'),
            ('Pattern', f'Pleasant scent is praised in {share("smell_good", pos):.0f}% of 4-5★ reviews.', 'Name the scent; it is a purchase driver for children\'s products.'),
            ('Opportunity', f'Detangling / hair care appears in {share("detangle", pos):.0f}% of 4-5★ reviews.', 'Sell the double benefit: protection plus detangler.')])

    present = [t['_k'] for t in negT] + [t['_k'] for t in posT if t['_k'] not in [x['_k'] for x in negT]]
    lab = lambda k: (PREV_OVR[k][0] if seg == 'Prevention' and k in PREV_OVR else LABELS[k]).split(' — ')[0].split(' (')[0]
    filters = [{'value': k, 'label': lab(k)} for k in present]
    styles = {t['_k']: STYLE_NEG for t in negT}
    styles.update({t['_k']: STYLE_POS for t in posT if t['_k'] not in styles})
    reviews = [{'r': r['rating'], 't': (r['title'] + ' — ' if r['title'] else '') + r['body'], 'tags': [t for t in r['tags'] if t in present]}
               for r in sorted(rs, key=lambda r: r['rating'])]
    for t in negT + posT:
        t.pop('_k'); t.pop('_p')
    voc = {'totalReviews': n, 'avgRating': avg, 'starDist': star, 'cpSummary': cp,
           'cpWho': who, 'cpWhen': chart(WHEN), 'cpWhere': chart(WHERE), 'cpWhat': chart(WHAT),
           'usageScenarios': rows(USAGE_T if seg == 'Treatment' else USAGE_P), 'csSummary': cs,
           'negativeTopics': negT, 'negativeInsights': negI, 'positiveTopics': posT, 'positiveInsights': posI,
           'buyersMotivation': rows(MOTIV_T if seg == 'Treatment' else MOTIV_P), 'customerExpectations': exp,
           'themeFilters': filters, 'tagStyles': styles, 'reviews': reviews,
           'methodNote': ('Rebuilt 2026-12 from home-country reviews only (scrape + manual top-up). Topic % = share of 1-3★ (negative) or 4-5★ (positive) '
                          'reviews mentioning the theme, keyword-tagged in the original language. Review browser shows original language; quotes translated.')}
    json.dump(voc, open(os.path.join(BASE, code, seg, 'voc.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(f'{code}/{seg}: n={n} avg={avg} stars={star} neg-top={[ (t["label"][:30], t["pct"]) for t in negT[:3]]}')


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    for c, s in BUCKETS:
        build(c, s)
