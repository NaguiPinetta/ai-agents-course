---
title: "Code: weights and KV-cache memory"
after: "The Code card does this arithmetic as three small functions."
timeout: 8
---
Write three functions. Use decimal gigabytes: 1 GB is 1,000,000,000 bytes.

- `weights_bytes(params, bits)`: bytes for `params` weights stored at `bits` bits each (`params * bits // 8`).
- `kv_bytes(layers, kv_heads, head_dim, tokens, bytes_per_value=2)`: bytes of KV cache for `tokens` tokens. Each token
  stores one key and one value (that is the factor 2) per layer, per KV head, of `head_dim` values:
  `2 * layers * kv_heads * head_dim * bytes_per_value * tokens`.
- `max_sessions(gpu_gb, weights, session_kv, overhead=0.10)`: how many sessions fit. Reserve `overhead` (a fraction of the
  GPU) for the runtime's own needs, subtract the weights, and divide what is left by one session's KV cache, rounding
  down. Never return a negative number.

```python starter
def weights_bytes(params, bits):
    return 0

def kv_bytes(layers, kv_heads, head_dim, tokens, bytes_per_value=2):
    return 0

def max_sessions(gpu_gb, weights, session_kv, overhead=0.10):
    return 0
```

```python tests
# An EXAMPLE configuration, not a real model: 8 billion weights, 32 layers, 8 KV heads, head size 128.
CFG = dict(layers=32, kv_heads=8, head_dim=128)

def test_weights():
    """Weights are parameters times bits, divided by eight"""
    expect_call("weights_bytes", [8_000_000_000, 16], 16_000_000_000)
    expect_call("weights_bytes", [8_000_000_000, 4], 4_000_000_000, "4-bit weights take a quarter of the 16-bit memory.")

def test_kv_per_token():
    """One token stores a key and a value in every layer"""
    expect_call("kv_bytes", [32, 8, 128, 1], 131072, "2 (key and value) x 32 layers x 8 heads x 128 x 2 bytes = 131,072 bytes per token.")

def test_kv_for_a_session():
    """A session of 8,000 tokens, and the same at 1 byte a value"""
    expect_call("kv_bytes", [32, 8, 128, 8000], 1_048_576_000)
    expect_call("kv_bytes", [32, 8, 128, 8000], 524_288_000, "A cache stored at 1 byte per value is half the size.", kwargs={"bytes_per_value": 1})

def test_sessions_16_bit():
    """80 GB GPU, 16-bit weights, 8,000-token sessions"""
    w = 16_000_000_000
    kv = 1_048_576_000
    expect_call("max_sessions", [80, w, kv], 53, "(80 GB x 0.9 - 16 GB) / 1.048576 GB = 53.4: round down to 53.")

def test_sessions_4_bit():
    """The same GPU with 4-bit weights fits more sessions"""
    expect_call("max_sessions", [80, 4_000_000_000, 1_048_576_000], 64, "(72 GB - 4 GB) / 1.048576 GB = 64.8: round down to 64.")

def test_does_not_fit():
    """Weights that do not fit leave room for no sessions, not a negative number"""
    expect_call("max_sessions", [24, 16_000_000_000, 1_048_576_000], 5)
    expect_call("max_sessions", [16, 16_000_000_000, 1_048_576_000], 0, "16 GB x 0.9 = 14.4 GB is less than the weights: 0 sessions, not a negative number.")
```

```python solution
def weights_bytes(params, bits):
    return params * bits // 8

def kv_bytes(layers, kv_heads, head_dim, tokens, bytes_per_value=2):
    return 2 * layers * kv_heads * head_dim * bytes_per_value * tokens

def max_sessions(gpu_gb, weights, session_kv, overhead=0.10):
    free = gpu_gb * 1_000_000_000 * (1 - overhead) - weights
    return max(0, int(free // session_kv))
```

```python wrong
# expect: 2 (key and value) x 32 layers
def weights_bytes(params, bits):
    return params * bits // 8

def kv_bytes(layers, kv_heads, head_dim, tokens, bytes_per_value=2):
    return layers * kv_heads * head_dim * bytes_per_value * tokens

def max_sessions(gpu_gb, weights, session_kv, overhead=0.10):
    free = gpu_gb * 1_000_000_000 * (1 - overhead) - weights
    return max(0, int(free // session_kv))
```

```python wrong
# expect: not a negative number
def weights_bytes(params, bits):
    return params * bits // 8

def kv_bytes(layers, kv_heads, head_dim, tokens, bytes_per_value=2):
    return 2 * layers * kv_heads * head_dim * bytes_per_value * tokens

def max_sessions(gpu_gb, weights, session_kv, overhead=0.10):
    free = gpu_gb * 1_000_000_000 * (1 - overhead) - weights
    return int(free // session_kv)
```
