---
address: 0x7BEEE0
name: CVidPalette::~CVidPalette
exemption: "only the spelling of a free changed: delete to delete[] for memory that came from new[]; the exe frees both with the same operator delete. Checked by AddressSanitizer sessions with alloc_dealloc_mismatch=1"
kind: read-only
ghidra_version: 12.1.4
---

# 0x7BEEE0 CVidPalette::~CVidPalette

## The frees (2026-12-23)

```
0x7beef2  call 0x7fc984              ; operator delete
```

VC6 has one operator delete for `delete` and `delete[]`, so the exe does not show
which the source used. Ours allocates `m_pPalette` with new[]; `delete` on it is
undefined and now is `delete[]`. The element types have no destructor, so nothing
else runs.
