---
address: 0x5CECB0
name: CInfinity::GetViewPosition
kind: trace
trace_source: emu c5cecb0 orig:ba56349a30240058fa9b110dca5b92c32715492356c80017df9648c838a9db8e ours:de48bab282e2539a64b83032fa7814a09bb7b30e11ec1bc1fea2d04ae166a10e at:925b71099578 sets=3 equal=3
---

# 0x5CECB0 CInfinity::GetViewPosition

## Notes

Read from the listing of the original and compared by running both bodies.

```
5cecb0  mov eax,DWORD PTR [ecx+0x40]
5cecb3  mov edx,DWORD PTR [esp+0x4]
5cecb7  mov DWORD PTR [edx],eax
5cecb9  mov eax,DWORD PTR [ecx+0x44]
5cecbc  mov ecx,DWORD PTR [esp+0x8]
5cecc0  mov DWORD PTR [ecx],eax
5cecc2  ret 0x8
```

Ours (`src/CInfinity.cpp`):

```cpp
void CInfinity::GetViewPosition(INT& x, INT& y)
{
    x = nNewX;
    y = nNewY;
}
```

Copies nNewX and nNewY to the caller.

## Emulation

- `origin`: EQUAL
- `point`: EQUAL
- `negative`: EQUAL

Case module: tools/emu/cases/c5cecb0.py
