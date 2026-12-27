---
title: "Code: a memory that ages, supersedes and forgets"
after: "**Supersede, with an archive.**"
timeout: 8
---
Write a class `Memory(clock, half_life=30, ttl=None)`. `clock()` returns the current time in days (a float);
`ttl` maps a source (`"model"`, `"harness"`, `"person"`) to a lifetime in days, or has no entry for sources that do
not expire. Methods:

- `write(key, value, source)`: store the current value for `key`. If the key already had a value, move the old one
  to `self.archive` as a dict `{"key", "value", "replaced_at"}` (supersede).
- `use(key)`: the memory helped; its age now counts from this moment.
- `weight(key)`: `0.5 ** (age / half_life)`, where age is days since the last write or use. Return `0.0` for an
  unknown key, and for a memory older (since its write) than its source's TTL.
- `active(min_weight=0.05)`: keys with weight at least `min_weight`, highest weight first.
- `forget(key)`: remove the current value and every archive entry for `key`.

```python starter
class Memory:
    def __init__(self, clock, half_life=30, ttl=None):
        self.clock, self.half_life, self.ttl = clock, half_life, ttl or {}
        self.items, self.archive = {}, []

    def write(self, key, value, source):
        self.items[key] = {"value": value, "source": source}

    def use(self, key):
        pass

    def weight(self, key):
        return 1.0 if key in self.items else 0.0

    def active(self, min_weight=0.05):
        return list(self.items)

    def forget(self, key):
        self.items.pop(key, None)
```

```python tests
class Clock:
    def __init__(self):
        self.now = 100.0
    def __call__(self):
        return self.now

def make(**kw):
    clock = Clock()
    try:
        return clock, get("Memory")(clock, **kw)
    except Fail:
        raise
    except Exception as e:
        raise Fail(f"Memory(...) raised {type(e).__name__}: {e}")

def near(a, b):
    return abs(a - b) < 1e-6

def test_supersede():
    """a second write replaces the value and archives the old one"""
    clock, m = make()
    m.write("customer:okafor:contact", "Ada", "person")
    clock.now += 10
    m.write("customer:okafor:contact", "Bola", "person")
    expect(m.items["customer:okafor:contact"]["value"], "Bola")
    expect(m.archive, [{"key": "customer:okafor:contact", "value": "Ada", "replaced_at": 110.0}],
           "Move the old value to self.archive as {'key', 'value', 'replaced_at'} when a key is written again.")

def test_decay():
    """weight halves every half_life days"""
    clock, m = make(half_life=30)
    m.write("team:refund-sla", "5 business days", "person")
    clock.now += 30
    if not near(m.weight("team:refund-sla"), 0.5):
        raise Fail(f"After one half-life the weight should be 0.5, got {m.weight('team:refund-sla')}.")
    clock.now += 60
    if not near(m.weight("team:refund-sla"), 0.125):
        raise Fail("After three half-lives the weight should be 0.125.")
    expect(m.weight("nobody"), 0.0, "An unknown key has weight 0.0.")

def test_use_refreshes():
    """use() restarts the age"""
    clock, m = make(half_life=30)
    m.write("team:refund-sla", "5 business days", "person")
    clock.now += 60
    m.use("team:refund-sla")
    clock.now += 30
    if not near(m.weight("team:refund-sla"), 0.5):
        raise Fail("After use(), age counts from the moment of use: 30 days later the weight is 0.5.")

def test_ttl_by_source():
    """unverified model writes expire; a person's do not"""
    clock, m = make(half_life=30, ttl={"model": 14})
    m.write("team:refund-owner", "no Finance needed", "model")
    m.write("team:refund-sla", "5 business days", "person")
    clock.now += 15
    expect(m.weight("team:refund-owner"), 0.0,
           "A model-written memory older than ttl['model'] days must have weight 0.0, even if decay alone would keep it.")
    if m.weight("team:refund-sla") <= 0.6:
        raise Fail("Sources without a TTL only decay.")
    expect(m.active(), ["team:refund-sla"])

def test_ttl_counts_from_write():
    """using an expired-soon memory does not extend its TTL"""
    clock, m = make(half_life=30, ttl={"model": 14})
    m.write("k", "v", "model")
    clock.now += 10
    m.use("k")
    clock.now += 5
    expect(m.weight("k"), 0.0, "The TTL counts from the write, not from the last use: use() must not keep an unverified write alive.")

def test_active_order():
    """active() lists the strongest first and drops faint ones"""
    clock, m = make(half_life=10)
    m.write("old", "x", "person")
    clock.now += 50
    m.write("mid", "x", "person")
    clock.now += 5
    m.write("new", "x", "person")
    expect(m.active(), ["new", "mid"], "Highest weight first; 'old' is below 0.05 and drops out.")

def test_forget():
    """forget removes the value and its archive"""
    clock, m = make()
    m.write("customer:rivera:phone", "+1 555 0100", "person")
    m.write("customer:rivera:phone", "+1 555 0199", "person")
    m.write("customer:rivera:billing", "invoice", "person")
    m.forget("customer:rivera:phone")
    if "customer:rivera:phone" in m.items or any(a["key"] == "customer:rivera:phone" for a in m.archive):
        raise Fail("forget() must remove the current value and every archive entry for the key: forgotten means every copy.")
    expect(list(m.items), ["customer:rivera:billing"])
```

```python solution
class Memory:
    def __init__(self, clock, half_life=30, ttl=None):
        self.clock, self.half_life, self.ttl = clock, half_life, ttl or {}
        self.items, self.archive = {}, []

    def write(self, key, value, source):
        now = self.clock()
        if key in self.items:
            self.archive.append({"key": key, "value": self.items[key]["value"], "replaced_at": now})
        self.items[key] = {"value": value, "source": source, "written": now, "used": now}

    def use(self, key):
        if key in self.items:
            self.items[key]["used"] = self.clock()

    def weight(self, key):
        it = self.items.get(key)
        if not it:
            return 0.0
        now = self.clock()
        ttl = self.ttl.get(it["source"])
        if ttl is not None and now - it["written"] > ttl:
            return 0.0
        return 0.5 ** ((now - it["used"]) / self.half_life)

    def active(self, min_weight=0.05):
        keys = [k for k in self.items if self.weight(k) >= min_weight]
        return sorted(keys, key=self.weight, reverse=True)

    def forget(self, key):
        self.items.pop(key, None)
        self.archive = [a for a in self.archive if a["key"] != key]
```

```python wrong
# expect: forgotten means every copy
class Memory:
    def __init__(self, clock, half_life=30, ttl=None):
        self.clock, self.half_life, self.ttl = clock, half_life, ttl or {}
        self.items, self.archive = {}, []

    def write(self, key, value, source):
        now = self.clock()
        if key in self.items:
            self.archive.append({"key": key, "value": self.items[key]["value"], "replaced_at": now})
        self.items[key] = {"value": value, "source": source, "written": now, "used": now}

    def use(self, key):
        if key in self.items:
            self.items[key]["used"] = self.clock()

    def weight(self, key):
        it = self.items.get(key)
        if not it:
            return 0.0
        now = self.clock()
        ttl = self.ttl.get(it["source"])
        if ttl is not None and now - it["written"] > ttl:
            return 0.0
        return 0.5 ** ((now - it["used"]) / self.half_life)

    def active(self, min_weight=0.05):
        return sorted((k for k in self.items if self.weight(k) >= min_weight), key=self.weight, reverse=True)

    def forget(self, key):
        self.items.pop(key, None)
```

```python wrong
# expect: use() must not keep an unverified write alive
class Memory:
    def __init__(self, clock, half_life=30, ttl=None):
        self.clock, self.half_life, self.ttl = clock, half_life, ttl or {}
        self.items, self.archive = {}, []

    def write(self, key, value, source):
        now = self.clock()
        if key in self.items:
            self.archive.append({"key": key, "value": self.items[key]["value"], "replaced_at": now})
        self.items[key] = {"value": value, "source": source, "used": now}

    def use(self, key):
        if key in self.items:
            self.items[key]["used"] = self.clock()

    def weight(self, key):
        it = self.items.get(key)
        if not it:
            return 0.0
        age = self.clock() - it["used"]
        ttl = self.ttl.get(it["source"])
        if ttl is not None and age > ttl:
            return 0.0
        return 0.5 ** (age / self.half_life)

    def active(self, min_weight=0.05):
        return sorted((k for k in self.items if self.weight(k) >= min_weight), key=self.weight, reverse=True)

    def forget(self, key):
        self.items.pop(key, None)
        self.archive = [a for a in self.archive if a["key"] != key]
```
