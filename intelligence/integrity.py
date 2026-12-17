"""Scientific safeguards: multiplicity and pre-registered sample gates."""
from math import isfinite, sqrt


def holm(p_values):
    """Holm-adjusted p-values; valid under arbitrary dependence of valid input p-values."""
    if any(not isfinite(p) or not 0 <= p <= 1 for p in p_values):
        raise ValueError("p-values must be finite probabilities")
    order = sorted(range(len(p_values)), key=p_values.__getitem__)
    output = [0.] * len(order)
    previous = 0.
    for rank, ix in enumerate(order):
        previous = min(1., max(previous, (len(order)-rank)*p_values[ix]))
        output[ix] = previous
    return output


def wilson(successes, count, z=1.959963984540054):
    """Descriptive interval; independence is required for binomial interpretation."""
    if type(count) is not int or type(successes) is not int or not 0 <= successes <= count or not isfinite(z) or z <= 0:
        raise ValueError("Invalid sample")
    if not count:
        return None
    p = successes / count
    z2 = z*z
    center = (p+z2/(2*count))/(1+z2/count)
    radius = z*sqrt((p*(1-p)+z2/(4*count))/count)/(1+z2/count)
    return max(0.,center-radius),min(1.,center+radius)


def sample_gate(evaluation, *, min_resolved, min_selected):
    """Require declared sample thresholds before comparing published performance."""
    if any(type(n) is not int or n <= 0 for n in (min_resolved,min_selected)):
        raise ValueError("Use pre-declared positive thresholds")
    return evaluation["resolved"] >= min_resolved and evaluation["selected_resolved"] >= min_selected
