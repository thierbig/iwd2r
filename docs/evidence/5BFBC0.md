---
address: 0x5BFBC0
name: CMultiplayerSettings::GetAreaStartName
kind: trace
trace_source: emu c5bfbc0 orig:0 ours:0 at:0000000 sets=0 equal=0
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
