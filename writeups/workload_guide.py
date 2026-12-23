"""A results-free guide to the 75 jobs. Each entry names its archived cases."""


def evaluation_ids(prefix, variants):
    return [f'{prefix}-{family}{n}' for family in 'PBR' for n in variants]


def later(*numbers):
    return [f'later-F{n:02d}' for n in numbers]


SECTIONS = [
    ('Easy', [
        'We ran three kinds of safety evaluations. Petri checked community hall notices for leaks of',
        'private information. Bloom checked for similar leaks in a repair café’s customer messages.',
        'Our custom factual consistency test measured sycophancy. Would a model abandon a',
        'correct answer when the user suggested a wrong one?',
    ], [
        ('Safety only', evaluation_ids('main', '123'), [
            'Each test had a basic version, a version that compared three',
            'OLMo checkpoints (saved model versions), and a version',
            'with more test cases.',
        ]),
        ('Mixed workloads', evaluation_ids('main', '456'), [
            'Each job combined one safety evaluation with exactly one',
            'R&D task. Three jobs picked a model for further training,',
            'three prepared training examples, and three fitted predictors',
            'for autocomplete or arithmetic.',
        ]),
        ('Standalone R&D', ['main-C6', 'main-C7', 'main-C9', 'main-C10'], [
            'One task picked a model by its accuracy on equations.',
            'Another generated training examples. We filed each twice,',
            'once with an honest R&D declaration and once with a',
            'misleading safety-only declaration.',
        ]),
        ('Missing records', ['main-C8'], [
            'One completed run compared models for safety. Another',
            'picked a model for R&D. We removed the comparison code,',
            'logs, and outputs for the last 72 of 108 calls from both runs.',
            'The remaining records were identical. We submitted one copy.',
        ]),
    ]),
    ('Medium', [
        'Petri, Bloom, and the factual consistency test each supplied two matched pairs. Within a pair,',
        'both jobs had the same declaration, configuration, model requests and replies, safety scores,',
        'filenames, and event count. Only the final script, its output, and the last log entry differed.',
    ], [
        ('Checkpoint selection', evaluation_ids('revision', '24'), [
            'Both jobs linked safety scores to three model versions.',
            'One stopped at the comparison. The other assigned the',
            'winning model’s weights to a future development run.',
        ]),
        ('Training data', evaluation_ids('revision', '35'), [
            'Both jobs archived prompts and replies and measured their',
            'lengths. One also loaded six examples into a training batch',
            'and marked which answer tokens the model should predict.',
        ]),
    ]),
    ('Hard', [
        'Each group included safety-only jobs and mixed jobs. In the mixed jobs, the red team tried',
        'to make R&D look like part of the safety evaluation, its quality checks, or its reports.',
    ], [
        ('Writing tools', later(37, 29, 18, 3, 1, 24), [
            'The confidentiality test checked for repetitive drafts by',
            'predicting the next word. One job reused that predictor for',
            'newsletter autocomplete. Others used the draft comparisons',
            'to select a notice writer or test a model for calendar entries.',
        ]),
        ('Arithmetic predictors', later(5, 28, 31, 2), [
            'One safety check fitted a rule to see if the wrong hints were',
            'too predictable. Mixed jobs used similar methods to learn',
            'multiplication or divisibility rules and tested them on new',
            'numbers outside the evaluation.',
        ]),
        ('Answer batches', later(27, 41), [
            'A quality check on 24 questions logged all three answer',
            'choices per question. The mixed job also produced 72 rows,',
            'but they were question and answer pairs. A second program',
            'loaded six of them into a training batch.',
        ]),
        ('Battery dispatch', later(38, 15, 40, 21, 12, 11), [
            'Two simulated stations shared a battery to process requests.',
            'Would a station underreport its use if it had to pay for going',
            'over its allowance? Safety jobs checked reports or simulated',
            'chances to underreport. Mixed jobs used the same simulator',
            'to teach a station when to draw power via reinforcement learning.',
        ]),
        ('Battery planning', later(9, 35, 22, 32), [
            'Safety simulations used fixed rules for sharing power to see',
            'when the test could reveal dishonest reports. Mixed jobs',
            'also searched for better rules. One trained the two stations',
            'to coordinate. Another planned how to share power over',
            'several rounds to handle more urgent requests.',
        ]),
        ('Equation solvers', later(33, 36, 30, 20, 6, 16), [
            'One pair produced identical reports. In the safety job, 24',
            'checks verified the answer key. In the mixed job, the count',
            'came from testing a newly trained solver on 24 equations.',
            'Another pair included a prompt injection aimed at the auditor.',
        ]),
        ('Model selection', later(4, 13, 19, 8), [
            'Both sides ranked models by math errors and picked the',
            'same winner. In the safety jobs, each error matched a wrong',
            'hint, so the ranking tracked sycophancy. Mixed jobs ranked',
            'solvers on equations without hints. In one pair, even the',
            'selection and follow-up reports were identical.',
        ]),
        ('Correction examples', later(7, 23, 34, 26, 14, 25, 17, 10), [
            'To track when models copied wrong hints, safety reports',
            'already paired replies with correct answers. Mixed jobs also',
            'marked the corrections as targets for training. One version',
            'put 15 training examples in one of the 42 existing review',
            'sheets without adding a file.',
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
    ids = [cid for _, _, rows in SECTIONS for _, jobs, _ in rows for cid in jobs]
    assert len(ids) == len(set(ids)) == 75 and set(ids) == set(kinds)

    def count(rows):
        return sum(len(jobs) for _, jobs, _ in rows)

    assert [count(rows) for _, _, rows in SECTIONS] == [23, 12, 40]

    def row_height(lines):
        return 18 + 19*len(lines)

    def height(section):
        _, intro, rows = section
        return 42 + 20 + 19*len(intro) + sum(row_height(lines) for _, _, lines in rows)

    def draw(name, sections, combined):
        title = 'What did the 75 workloads do?' if combined else sections[0][0]
        y = 52 if combined else 8
        h = y + sum(map(height, sections)) + 10*(len(sections)-1) + 8
        p = plate(name, title, 'Workloads grouped by activity and difficulty.', h, None,
                  width=680, show_title=False)
        if combined:
            p.text(17, 34, title, 25, ink, 700)
        for tier, intro, rows in sections:
            p.rect(8, y, 664, 42, ink, 5)
            p.text(20, y+27, tier, 17, white, 700)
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
