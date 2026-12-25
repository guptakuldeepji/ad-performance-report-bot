"""Ad metrics: CTR, CPC, CPL, CPA and ROAS.

Every function returns None when the bottom number is zero,
so the report can show "n/a" instead of crashing or showing infinity.
"""


def safe_divide(top, bottom):
    """Return top / bottom, or None if bottom is zero."""
    if not bottom:
        return None
    return top / bottom


def ctr(clicks, impressions):
    """Click-through rate in percent: clicks / impressions x 100."""
    value = safe_divide(clicks, impressions)
    return None if value is None else value * 100


def cpc(cost, clicks):
    """Cost per click."""
    return safe_divide(cost, clicks)


def cpl(cost, leads):
    """Cost per lead."""
    return safe_divide(cost, leads)


def cpa(cost, conversions):
    """Cost per acquisition (cost per conversion)."""
    return safe_divide(cost, conversions)


def roas(conversion_value, cost):
    """Return on ad spend: conversion value / cost (2.5 means Rs 2.50 back per Rs 1)."""
    return safe_divide(conversion_value, cost)


def add_metrics(row):
    """Return a copy of a totals row with all five metrics added."""
    result = dict(row)
    result["ctr"] = ctr(row["clicks"], row["impressions"])
    result["cpc"] = cpc(row["cost"], row["clicks"])
    result["cpl"] = cpl(row["cost"], row["leads"])
    result["cpa"] = cpa(row["cost"], row["conversions"])
    # No conversion value tracked (for example a lead form campaign):
    # show n/a rather than a misleading 0.00x.
    if row["conversion_value"] > 0:
        result["roas"] = roas(row["conversion_value"], row["cost"])
    else:
        result["roas"] = None
    return result
