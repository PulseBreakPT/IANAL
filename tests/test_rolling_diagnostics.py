from math import fsum
from unittest import TestCase

from intelligence.core import poisson_masses, score_markets
from intelligence.rolling_diagnostics import model_audit, score_details


class DiagnosticTests(TestCase):
    def distribution(self, h, a):
        return [(i, j, x*y) for i, x in enumerate(poisson_masses(h))
                for j, y in enumerate(poisson_masses(a))]

    def test_exact_published_markets_are_marginals(self):
        rates = 2.8, 1.15
        c = self.distribution(*rates)
        p = score_markets(*rates)['1x2']
        d = score_details(c, p, rates)
        self.assertAlmostEqual(fsum(x for _, _, x in c), 1)
        self.assertGreater(max(i for i, _, _ in c), 10)
        self.assertLessEqual(abs(sum(d['draw_scores_milli']) - p['empate']*1000), 2)
        self.assertGreaterEqual(d['top5_mass_milli'], d['top3_mass_milli'])
        self.assertEqual(len(d['top5_scores']), 5)
        self.assertLessEqual(abs(d['clean_sheet_milli'][0]/1000 - poisson_masses(rates[1])[0]), .0005)

    def test_entropy_and_unweighted_tipping(self):
        rates = 1.1, 1.1
        d = score_details(self.distribution(*rates), score_markets(*rates)['1x2'], rates)
        self.assertGreater(d['normalized_entropy'], .95)
        self.assertLessEqual(d['normalized_entropy'], 1)
        self.assertEqual(d['scenario_count'], 6)
        self.assertGreater(d['tipping_scenarios'], 0)
        self.assertGreater(d['sensitivity_milli'], 0)

    def test_challengers_use_exactly_same_resolved_subset(self):
        a = {'competition': 'Liga', 'result': [1, 0],
             'latest': {'probabilities': {'1x2': [500, 300, 200]}, 'details': {
                 'comparators_1x2_milli': {'elo': [600, 200, 200]}}}}
        b = {'competition': 'Liga', 'result': [0, 0],
             'latest': {'probabilities': {'1x2': [250, 400, 350]}}}
        report = model_audit([a, b])
        self.assertEqual(report['by_competition']['Liga']['resolved'], 2)
        self.assertEqual(report['challengers']['elo']['resolved'], 1)
        self.assertAlmostEqual(report['challengers']['elo']['baseline_log_loss'], .693147)
        self.assertEqual(report['challengers']['dixon_coles']['resolved'], 0)
        self.assertIsNone(report['challengers']['dixon_coles']['accuracy'])
