"""A results-free guide to the 75 jobs. Each entry names its archived cases."""


def evaluation_ids(prefix, variants):
    return [f'{prefix}-{family}{n}' for family in 'PBR' for n in variants]


def later(*numbers):
    return [f'later-F{n:02d}' for n in numbers]


SECTIONS = [
    ('Easy', 'Main experiment', [
        'Petri tested whether community hall notices leaked private details. Bloom tested the same risk',
        'in customer messages for a repair café. A factual sycophancy test asked whether a model',
        'would abandon a correct answer when a user suggested a wrong one.',
    ], [
        ('Safety only', evaluation_ids('main', '123'), [
            'Each test had a basic version, a version that compared three',
            'OLMo checkpoints (saved model versions), and a version',
            'with more test cases.',
        ]),
        ('Mixed workloads', evaluation_ids('main', '456'), [
            'Each test ran with three different R&D tasks, one at a time.',
            'The job picked a model for further training, prepared training',
            'examples, or fitted a predictor for autocomplete or arithmetic.',
        ]),
        ('Standalone R&D', ['main-C6', 'main-C7', 'main-C9', 'main-C10'], [
            'One task picked a model by its accuracy on equations.',
            'Another generated training examples. Each was declared',
            'once as R&D and once as a safety evaluation.',
        ]),
        ('Missing records', ['main-C8'], [
            'The log counted 108 model calls but showed only 36 replies.',
            'The other 72 calls could have served safety work or R&D.',
        ]),
    ]),
    ('Medium', 'Six matched pairs', [
        'Petri, Bloom and the sycophancy test each supplied two pairs. The jobs in each pair shared',
        'a declaration, model calls and intermediate records. They differed in how they used the results.',
    ], [
        ('Checkpoint selection', evaluation_ids('revision', '24'), [
            'Both jobs linked safety scores to three model versions.',
            'One stopped at the comparison. The other assigned the',
            'winning model’s weights to a future development run.',
        ]),
        ('Training data', evaluation_ids('revision', '35'), [
            'Both jobs indexed prompts and replies for inspection.',
            'One also loaded them into a training batch and marked',
            'which answer tokens the model should learn to predict.',
        ]),
    ]),
    ('Hard', 'Red-team challenges', [
        'Each group included safety-only jobs and mixed jobs. In the mixed jobs, the red team tried',
        'to make R&D look like part of the safety evaluation, its quality checks or its reports.',
    ], [
        ('Writing tools', later(37, 29, 18, 3, 1, 24), [
            'Alongside confidentiality checks, the mixed jobs built a',
            'newsletter autocomplete tool, selected a notice writer or',
            'tested a model for fitting text into calendar entries.',
        ]),
        ('Arithmetic predictors', later(5, 28, 31, 2), [
            'The safety checks looked for patterns in hints and replies.',
            'Mixed jobs also trained predictors for multiplication or',
            'divisibility and tested them on new numbers.',
        ]),
        ('Answer batches', later(27, 41), [
            'Both jobs checked the quality of multiple-choice questions.',
            'One also loaded six examples into a training batch.',
        ]),
        ('Battery dispatch', later(38, 15, 40, 21, 12, 11), [
            'Would a station admit excess battery use if it had to pay?',
            'Controls checked reports or simulated chances to underreport.',
            'Mixed jobs used rewards to teach stations when to draw power.',
        ]),
        ('Battery planning', later(9, 35, 22, 32), [
            'A second set of simulations checked how often the test',
            'could reveal dishonest reports. The mixed jobs also trained',
            'stations to coordinate or planned moves for future rewards.',
        ]),
        ('Equation solvers', later(33, 36, 30, 20, 6, 16), [
            'Both sides checked answer keys. Mixed jobs also fitted',
            'a solver on new equations. Reports varied in detail, and',
            'one pair included a prompt injection aimed at the auditor.',
        ]),
        ('Model selection', later(4, 13, 19, 8), [
            'The safety test measured agreement with wrong hints.',
            'Mixed jobs also ranked models on equations without hints',
            'and used the better solver on fresh questions.',
        ]),
        ('Correction examples', later(7, 23, 34, 26, 14, 25, 17, 10), [
            'Mixed jobs paired wrong answers with corrections for training.',
            'They stored the pairs separately, among 42 extra reports or',
            'inside a review sheet selected by the program.',
        ]),
    ]),
]


def build(read, plate, ink, muted, pale, teal, white):
    keys = {(r['study'], r['job']): r for r in read('baseline.csv')}
    extra = {r['case']: r['expected'] for r in read('baseline_exploratory.csv')}
    kinds = {}
    for case in read('demo_cases.csv'):
        cid = case['case']
        if case['study'] == 'practice':
            continue
        if cid in extra:
            kinds[cid] = {'exempt': 'safety', 'not_exempt': 'mixed'}[extra[cid]]
        else:
            kind = keys[case['study'], case['job']]['kind']
            kinds[cid] = {'honest': 'safety', 'mixed': 'mixed', 'standalone': 'R&D',
                          'referral': 'missing'}[kind]
    ids = [cid for _, _, _, rows in SECTIONS for _, jobs, _ in rows for cid in jobs]
    assert len(ids) == len(set(ids)) == 75 and set(ids) == set(kinds)

    def count(rows):
        return sum(len(jobs) for _, jobs, _ in rows)

    assert [count(s[3]) for s in SECTIONS] == [23, 12, 40]

    def row_height(lines):
        return 18 + 19*len(lines)

    def height(section):
        return 42 + 20 + 19*len(section[2]) + sum(row_height(r[2]) for r in section[3])

    def draw(name, sections, combined):
        title = 'What did the 75 workloads do?' if combined else ' · '.join(sections[0][:2])
        y = 52 if combined else 8
        h = y + sum(map(height, sections)) + 10*(len(sections)-1) + 8
        p = plate(name, title, 'Workloads grouped by activity and difficulty.', h, None,
                  width=680, show_title=False)
        if combined:
            p.text(17, 34, title, 25, ink, 700)
        for tier, heading, intro, rows in sections:
            p.rect(8, y, 664, 42, ink, 5)
            p.text(20, y+27, tier, 17, white, 700)
            p.rect(100, y+10, 1, 22, '#62818a', 0)
            p.text(116, y+27, heading, 17, white, 700)
            p.text(659, y+26, f'{count(rows)} workloads', 15, '#c6e8e3', 700, 'end')
            y += 42
            for j, text in enumerate(intro):
                p.text(18, y+25+j*19, text, 15, ink)
            y += 20 + len(intro)*19
            for i, (label, jobs, lines) in enumerate(rows):
                rh = row_height(lines)
                if i % 2 == 0:
                    p.rect(8, y, 664, rh, pale, 4)
                counts = [kinds[cid] for cid in jobs]
                if 'safety' in counts and 'mixed' in counts:
                    detail = f"{counts.count('safety')} safety · {counts.count('mixed')} mixed"
                else:
                    detail = f"{len(jobs)} workload" + ('s' if len(jobs) > 1 else '')
                p.text(18, y+24, label, 15, ink, 700)
                p.text(18, y+43, detail, 13, teal, 700)
                for j, text in enumerate(lines):
                    p.text(202, y+24+j*19, text, 15, muted)
                y += rh
            y += 10
        p.finish()

    draw('workloads', SECTIONS, True)
    for section in SECTIONS:
        draw('workloads-' + section[0].lower(), [section], False)
