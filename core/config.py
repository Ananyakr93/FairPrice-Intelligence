REQUIRED = ('seed', 'bootstrap_resamples', 'ci_level', 'min_cell_n', 'thin_share_cap', 'min_effective_n', 'max_weight_ratio', 'rake_tolerance', 'rake_max_iter', 'alpha_min', 'bands.ps_low_below', 'bands.ps_high_from', 'bands.switch_hard_below', 'bands.switch_easy_from', 'quadrant.unfair_below', 'quadrant.fair_from', 'quadrant.accept_from', 'quadrant.reject_to', 'gauge.low_below', 'gauge.medium_below', 'evidence.min_n', 'evidence.strong.holm_p_below', 'evidence.strong.min_abs_dz', 'evidence.moderate.holm_p_below', 'evidence.weak.raw_p_below', 'verdict.min_effect.fairness', 'verdict.min_effect.acceptance', 'verdict.min_effect.backlash_reduction', 'verdict.accept_drop_tolerance.Conservative', 'verdict.accept_drop_tolerance.Balanced', 'verdict.accept_drop_tolerance.Aggressive', 'verdict.fairness_drop_tolerance', 'verdict.segment_min_base_share', 'segment_actions.reluctant_watch_share', 'segment_actions.blocker_offer_share', 'business.uplift', 'business.factor_default', 'business.factor_min', 'business.factor_max', 'business.factor_step', 'abtest.alpha', 'abtest.power', 'abtest.default_mde', 'abtest.min_mde')

def validate(settings):
    for path in REQUIRED:
        level=settings
        for key in path.split('.'):
            if not isinstance(level,dict) or key not in level:
                raise ValueError('Missing threshold setting: '+path)
            level=level[key]
