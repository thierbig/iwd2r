---
address: 0x5BFBC0
name: CMultiplayerSettings::GetAreaStartName
kind: trace
trace_source: emu c5bfbc0 orig:ba56349a30240058fa9b110dca5b92c32715492356c80017df9648c838a9db8e ours:7d63bf657fa16309bc0b8ce56c3b3f51b594348487b02cc87786ada98f993ce3 at:af659a392f37 sets=2 equal=2
---

# 0x5BFBC0 CMultiplayerSettings::GetAreaStartName()

## Reading of the exe

0x5BFBC0..0x5BFC32, read from the disassembly; the call targets were
matched to our names by address.

Returns a copy of m_sAreaName in the caller's CString; the text stored there
is compared.

## Notes

The case plants one network, game and main object at the same offsets for both
sides (tools/emu/mpsettings_model.py) and runs the lookups inside them for
real.  Calls that leave the class are compared with their receiver, their
arguments at declared width and a checksum of all planted state at the time of
the call; the bytes changed anywhere are compared after the run.

## Emulation

- `name`: EQUAL
- `empty`: EQUAL

Case module: tools/emu/cases/c5bfbc0.py
