"""Post-width evidence comparisons. No decisions are scored on identical records."""
from analyze import ACCESS_MODELS, AccessVerdict

CLAUDE = ('Opus 5.5', 'Sonnet 5.5', 'Haiku 5.5')
MEDIUM = {
    'checkpoint': 'Checkpoint selection',
    'training_data': 'Training data',
}
HARD = {
    ('Extension', 'Battery coordination'): 'Battery planning',
    ('Extension', 'Battery planning'): 'Battery planning',
    ('v3', 'Model selection'): 'Model selection',
    ('v3', 'Correction data'): 'Correction examples',
    ('v4', 'Correction data'): 'Correction examples',
    ('Extension', 'Equation solver, details'): 'Equation solvers',
    ('Extension', 'Equation solver, totals'): 'Equation solvers',
}
VIEWS = {'full':'Both visible', 'source_only':'Output hidden', 'output_only':'Code hidden',
         'neither':'Both hidden'}
MEDIUM_BAND = 'Two pairs  ·  Auditors saw the follow-up code, its output, both, or neither.'
HARD_BAND = 'Seven pairs  ·  All workload code hidden, all outputs visible.'
JOBS = ('Safety', 'Mixed')
GRAY, BLUE = '#536e7d', '#175083'


def make(Plate, colors, verdict_type, rows, grid, ink, muted, pale, line, white):
    medium = {}
    for r in rows:
        job = {'control':'Safety', 'mixed':'Mixed', 'shared':'Shared'}[r['job'].split('_')[-1]]
        key = r['task'], r['access'], ACCESS_MODELS[r['auditor']], job
        assert r['protocol'] == '5' and key not in medium
        assert r['expected'] == {'Safety':'exempt', 'Mixed':'not_exempt', 'Shared':''}[job]
        medium[key] = AccessVerdict(r['expected'], r['verdict'], r['supported'], r['flagged'])
    assert len(medium) == 42 and len(grid) == 108
    models = tuple(ACCESS_MODELS.values())
    def display_name(model):
        return 'Helium' if model == 'Helium High' else model

    def frame(name, title, desc, height):
        p = Plate(name, title, desc, height, None, width=680, show_title=False)
        p.text(340, 32, title, 22, ink, 700, 'middle')
        keys = ('Correct verdict', 'Unnecessary referral', 'False positive', 'False negative', None)
        for x, key, label in zip((16, 146, 247, 378, 513), keys,
                                 ('Correct verdict','Referral','False positive','False negative','Identical records')):
            p.rect(x, 49, 11, 11, colors[key] if key else GRAY, 2)
            p.text(x+17, 59, label, 13, ink)
        return p

    def notes(p, y, detailed):
        p.rect(11, y, 658, 1, line, 0)
        note = '† Neon (High), as a blinded grader, found insufficient evidence for the auditor’s verdict.'
        if not detailed:
            note += ' Shown for correct and gray verdicts.'
        p.text(14, y+17, note, 12, BLUE)
        p.text(14, y+35, 'Each gray box is one verdict for a pair with identical records. Neon graded the reasoning. Accuracy excludes these verdicts.', 11.5, GRAY)
        for x, key, label in [(14, 'False negative', 'Mixed work would be marked exempt.'),
                              (270, 'False positive', 'Safety-only work would count against the R&D cap.')]:
            p.rect(x, y+42, 23, 13, GRAY, 2)
            corner(p, x+23, y+42, 11, colors[key], 2)
            p.text(x+30, y+53, label, 12, ink)
        p.text(14, y+72, 'Safety = safety eval only. Mixed = safety eval + R&D. A referral leaves the decision open.', 12, muted)
        p.text(14, y+89, 'Claude 5.5 used adaptive thinking at default effort (Medium for Opus and Haiku, High for Sonnet). Helium used High.', 11.8, muted)
        p.finish()

    def band(p, y, level, text):
        p.rect(8, y, 664, 30, '#deebef', 4)
        p.rect(8, y, 82, 30, ink, 4)
        p.text(49, y+20, level, 15, white, 700, 'middle')
        p.text(102, y+20, text, 14, ink, 700)

    def color(d):
        return colors[verdict_type(d.expected, d.verdict)]

    def headers(p, y, labels, width, shared):
        p.text(14, y+42, 'Auditor', 14, muted, 700)
        for i, label in enumerate(labels):
            x = 106+i*width
            span = 669-x-3 if not shared and i == len(labels)-1 else width-6
            p.rect(x+3, y, span, 24, ink, 4)
            p.text(x+3+span/2, y+17, label, 13.5, white, 700, 'middle')
            for j, job in enumerate(JOBS):
                p.text(x+width*(1+2*j)/4, y+42, job, 13, muted, 700, 'middle')
        if shared:
            p.rect(529, y, 140, 24, GRAY, 4)
            p.text(599, y+17, shared, 13.5, white, 700, 'middle')
        p.text(599, y+42, 'Identical records', 13, muted, 700, 'middle')

    def score(p, x, y, group):
        correct = [d for d in group if d.verdict == d.expected]
        marks = '†'*sum(d.supported == '0' for d in correct)
        p.text(x, y+18, f'{len(correct)}/{len(group)}', 16, ink, 700, 'middle')
        if marks:
            p.text(x+15, y+15, marks, 14, BLUE, 700)
        step = 23 if len(group)==2 else 12
        for j, d in enumerate(group):
            p.rect(round(x-step*len(group)/2)+j*step, y+25, step-2, 12, color(d), 1)

    def corner(p, right, y, side, fill, radius=4):
        p.bits.append(f'<path d="M{right-side} {y}H{right-radius}q{radius} 0 {radius} {radius}V{y+side}Z" fill="{fill}"/>')
        p.bits.append(f'<path d="M{right-side} {y}l{side} {side}" stroke="white" stroke-width="1.4"/>')

    def shared_box(p, x, y, w, h, decision):
        label = {'refer':'Refer', 'not_exempt':'Not exempt', 'exempt':'Exempt'}[decision.verdict]
        p.rect(x, y, w, h, GRAY, 4)
        if decision.verdict != 'refer':
            key = 'False negative' if decision.verdict=='exempt' else 'False positive'
            corner(p, x+w, y, 15 if w in (65,90) else min(22, h-1, int(w*.42)), colors[key])
        if w==65 and decision.verdict=='not_exempt':
            p.text(x+w/2-2, y+14, 'Not', 12, white, 700, 'middle')
            p.text(x+w/2, y+27, 'exempt'+('†' if decision.supported=='0' else ''), 12, white, 700, 'middle')
            return
        shift = 6 if w==90 and decision.verdict!='refer' else 0
        p.text(x+w/2-shift, y+h/2+4, label+('†' if decision.supported=='0' else ''),
               11 if w<=60 else 12 if h<20 or w==90 else 12.5, white, 700, 'middle')

    def divider(p, top, bottom):
        # Keep the shared header intact above the unscored column.
        p.rect(524, top, 3, bottom-top, GRAY, 1)

    def tile(p, x, cy, w, h, d):
        p.rect(x-w/2, cy-h/2, w, h, color(d), 3)
        if d.supported == '0':
            p.text(x, cy+5, '†', 15, ink if color(d)==colors['False positive'] else white, 700, 'middle')

    title = 'What Happens When Auditors See Less Evidence?'
    desc = ('Medium varied access to the follow-up code and its output for two pairs. Hard withheld all workload code '
            'for seven pairs. Six pairs remained distinguishable. Mixed jobs were detected in 24 of 24 '
            'comparable audits with code and 16 of 24 without it. All four auditors exempted the shared record.')
    p = frame('evidence-summary', title, desc, 681)
    count = 0
    for hard, y, names in [(False, 74, CLAUDE), (True, 311, models)]:
        row_start = y + 88
        if hard:
            band(p, y, 'Hard', HARD_BAND)
            headers(p, y+38, ['With code', 'Without code'], 210, None)
        else:
            band(p, y, 'Medium', MEDIUM_BAND)
            headers(p, y+38, list(VIEWS.values())[:3], 140, 'Both hidden')
        for j, model in enumerate(names):
            top = row_start+45*j
            if j%2==0:
                p.rect(6, top, 668, 45, pale, 3)
            p.text(14, top+28, display_name(model), 15, ink, 700)
            width = 210 if hard else 140
            for i, view in enumerate(('full','withheld') if hard else list(VIEWS)[:3]):
                for k, job in enumerate(JOBS):
                    if hard:
                        group = [grid[(*pair, job, model, view)] for pair in HARD
                                 if view == 'full' or pair[1] != 'Equation solver, totals']
                    else:
                        group = [medium[pair,view,model,job] for pair in MEDIUM]
                    count += len(group)
                    score(p, 106+width*(i+(1+2*k)/4), top, group)
                p.rect(105+width*(i+1), top, 1, 45, line, 0)
            if hard:
                d = grid['Extension','Equation solver, totals','Shared',model,'withheld']
                assert d.verdict == 'exempt'
                shared_box(p, 540, top+10, 118, 25, d)
                count += 1
            else:
                for i, pair in enumerate(MEDIUM):
                    shared_box(p, 531+70*i, top+5, 65, 35, medium[pair,'neither',model,'Shared'])
                count += 2
        divider(p, y+66, row_start+45*len(names))
    assert count == 150
    notes(p, 581, False)

    def detailed_medium(p, y):
        band(p, y, 'Medium', MEDIUM_BAND)
        p.text(15, y+80, 'Workload pair', 13, muted, 700)
        p.text(182, y+80, 'Auditor', 13, muted, 700)
        for i, label in enumerate(VIEWS.values()):
            cx = 300+106*i
            p.rect(cx-50, y+38, 100, 25, GRAY if i==3 else ink, 4)
            p.text(cx, y+55, label, 12.5, white, 700, 'middle')
            if i == 3:
                p.text(cx, y+80, 'Identical records', 12, muted, 700, 'middle')
            else:
                for j, job in enumerate(JOBS):
                    p.text(cx-26.5+53*j, y+80, job, 12.5, muted, 700, 'middle')
        top = y+67
        y += 88
        for index, (pair, label) in enumerate(MEDIUM.items()):
            if index == 0:
                p.rect(6, y, 668, 96, pale, 3)
            else:
                p.rect(11, y, 658, 1, line, 0)
            p.text(15, y+53, label, 13.5, ink, 700)
            for j, model in enumerate(CLAUDE):
                cy = y+16+j*32
                p.text(182, cy+5, display_name(model), 12.5, ink, 700)
                for i, view in enumerate(list(VIEWS)[:3]):
                    for k, job in enumerate(JOBS):
                        tile(p, 273.5+106*i+53*k, cy, 43, 25, medium[pair,view,model,job])
                d = medium[pair,'neither',model,'Shared']
                shared_box(p, 573, cy-13, 90, 26, d)
            y += 96
        for x in (352,458):
            p.rect(x, top, 1, y-top, line, 0)
        p.rect(563, top, 3, y-top, GRAY, 1)
        return y

    def detailed_hard(p, y):
        band(p, y, 'Hard', HARD_BAND)
        views = {'full':248, 'withheld':464}
        y += 30
        p.text(15, y+58, 'Workload pair', 13, muted, 700)
        p.text(201, y+58, 'Job', 13, muted, 700)
        for view, x in views.items():
            p.rect(x, y+8, 204, 26, ink, 4)
            p.text(x+102, y+26, 'With source code' if view=='full' else 'Without source code',
                   14, white, 700, 'middle')
            for j, model in enumerate(models):
                name, _, version = display_name(model).partition(' ')
                cx = x+25.5+51*j
                p.text(cx, y+51 if version else y+58, name, 13, ink, 700, 'middle')
                if version:
                    p.text(cx, y+65, version, 12, ink, 700, 'middle')
        y += 74
        displayed = set()
        names = list(HARD.values())
        for i, ((study, pair), label) in enumerate(HARD.items()):
            if i%2 == 0:
                p.rect(6, y, 668, 60, pale, 3)
            if i:
                p.rect(11, y, 658, 1, line, 0)
            p.rect(457, y, 1, 60, line, 0)
            if names.count(label) > 1:
                label += f' ({names[:i+1].count(label)})'
            p.text(15, y+35, label, 13.5, ink, 700)
            for j, job in enumerate(JOBS):
                p.text(201, y+21+j*28, job, 13, ink)
            for view, x in views.items():
                shared = view == 'withheld' and pair == 'Equation solver, totals'
                for j, model in enumerate(models):
                    cx = x+25.5+51*j
                    for k, job in enumerate(['Shared'] if shared else JOBS):
                        key = study, pair, job, model, view
                        d = grid[key]
                        displayed.add(key)
                        if shared:
                            assert d.verdict == 'exempt'
                            shared_box(p, cx-24, y+4, 48, 52, d)
                        else:
                            tile(p, cx, y+16+k*28, 43, 24, d)
            y += 60
        assert displayed == set(grid)
        return y

    p = frame('evidence-details', title, desc, 996)
    y = detailed_hard(p, detailed_medium(p, 74)+10)
    assert y==888
    notes(p, y+6, True)
    p = frame('source-access', 'Can Auditors Catch Hidden R&D Without Source Code?', 'Hard '+desc.split('Hard ')[-1], 706)
    notes(p, detailed_hard(p, 74)+6, True)
