---
address: 0x5CBDF0
name: CVRamPool::CVRamPool
kind: trace
trace_source: emu c5cbdf0 orig:ba56349a30240058fa9b110dca5b92c32715492356c80017df9648c838a9db8e ours:de48bab282e2539a64b83032fa7814a09bb7b30e11ec1bc1fea2d04ae166a10e at:925b71099578 sets=2 equal=2
---

# 0x5CBDF0 CVRamPool::CVRamPool

## Notes

Read from the listing of the original and compared by running both bodies.

```
5cbdf0  mov eax,ecx
5cbdf2  xor ecx,ecx
5cbdf4  mov DWORD PTR [eax],ecx
5cbdf6  mov DWORD PTR [eax+0x8],ecx
5cbdf9  mov DWORD PTR [eax+0x4],ecx
5cbdfc  ret
```

Ours (`src/CInfinity.cpp`):

```cpp
CVRamPool::CVRamPool()
{
    m_nVTiles = 0;
    m_pTileDefs = NULL;
    m_pSurfaces = NULL;
}
```

Zeroes the three members and returns this.

## Emulation

- `noise-1`: EQUAL
- `noise-2`: EQUAL

Case module: tools/emu/cases/c5cbdf0.py
