---
title: "Code: is the judge usable?"
after: "**Calibrate against people.**"
timeout: 8
---
Write `calibrate(judge, human, min_tpr=0.8, min_tnr=0.8)`. `judge` and `human` are equal-length lists of `"pass"`
or `"fail"`, one per trajectory. Call a **bad** trajectory (a human `"fail"`) the positive. Return a dict:
`agreement` (share of equal labels), `tpr` (of the runs humans failed, the share the judge also failed), `tnr` (of
the runs humans passed, the share the judge passed) and `usable`. `usable` is `True` only when both rates reach
their minimum. When the human labels hold no `"fail"` (or no `"pass"`), that rate is `None` and `usable` is
`False`: the sample cannot tell you. Raise `ValueError` if the lists differ in length.

```python starter
def calibrate(judge, human, min_tpr=0.8, min_tnr=0.8):
    # your code here
    return {}
```

```python tests
def test_rates():
    """Agreement, TPR and TNR from a small sample"""
    human = ["fail", "fail", "fail", "fail", "pass", "pass", "pass", "pass", "pass", "pass"]
    judge = ["fail", "fail", "fail", "pass", "pass", "pass", "pass", "pass", "pass", "fail"]
    r = get("calibrate")(judge, human)
    expect(round(r["agreement"], 2), 0.8)
    expect(round(r["tpr"], 2), 0.75, "TPR: of the 4 runs humans failed, the judge failed 3.")
    expect(round(r["tnr"], 2), 0.83, "TNR: of the 6 runs humans passed, the judge passed 5.")

def test_usable_needs_both():
    """A judge that passes everything has a perfect TNR and a useless TPR"""
    human = ["fail", "fail", "pass", "pass", "pass", "pass", "pass", "pass", "pass", "pass"]
    r = get("calibrate")(["pass"] * 10, human)
    expect(r["tnr"], 1.0)
    expect(r["tpr"], 0.0)
    expect(r["usable"], False, "Agreement is 80% but the judge never catches a failure: not usable.")

def test_good_judge():
    """Both rates at the minimum: usable"""
    human = ["fail"] * 5 + ["pass"] * 5
    judge = ["fail"] * 4 + ["pass"] + ["pass"] * 4 + ["fail"]
    expect(get("calibrate")(judge, human)["usable"], True)

def test_no_failures_in_the_sample():
    """No human 'fail' means TPR is None and the judge is not usable yet"""
    r = get("calibrate")(["pass", "pass"], ["pass", "pass"])
    expect(r["tpr"], None)
    expect(r["usable"], False)

def test_lengths():
    """Different lengths raise ValueError"""
    expect_raises("calibrate", (["pass"], ["pass", "fail"]), ValueError)
```

```python solution
def calibrate(judge, human, min_tpr=0.8, min_tnr=0.8):
    if len(judge) != len(human):
        raise ValueError("one judge label per human label")
    pairs = list(zip(judge, human))
    agreement = sum(j == h for j, h in pairs) / len(pairs) if pairs else None
    bad = [j for j, h in pairs if h == "fail"]
    good = [j for j, h in pairs if h == "pass"]
    tpr = sum(j == "fail" for j in bad) / len(bad) if bad else None
    tnr = sum(j == "pass" for j in good) / len(good) if good else None
    usable = tpr is not None and tnr is not None and tpr >= min_tpr and tnr >= min_tnr
    return {"agreement": agreement, "tpr": tpr, "tnr": tnr, "usable": usable}
```

```python wrong
# expect: the judge never catches a failure
def calibrate(judge, human, min_tpr=0.8, min_tnr=0.8):
    if len(judge) != len(human):
        raise ValueError("one judge label per human label")
    pairs = list(zip(judge, human))
    agreement = sum(j == h for j, h in pairs) / len(pairs)
    good = [j for j, h in pairs if h == "pass"]
    bad = [j for j, h in pairs if h == "fail"]
    tpr = sum(j == "fail" for j in bad) / len(bad) if bad else None
    tnr = sum(j == "pass" for j in good) / len(good) if good else None
    return {"agreement": agreement, "tpr": tpr, "tnr": tnr, "usable": agreement >= 0.8}
```
