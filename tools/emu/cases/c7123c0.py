"""0x7123C0 CCreatureFile::GetDataSize -- Demand/Release size lane
(src/CCreatureFile.cpp:5, "0x7123C0").

Vanilla 0x7123C0-0x7123E6 (thiscall ret u32): `mov ecx,[esi+4]` reads
pRes (exe-side offset 4, the CResHelper<CResCRE,1009> base member);
NULL -> `xor eax,eax` return 0.  Else `call 0x401f10` (pinned
src/CResCRE.cpp:16 as CResCRE::Demand); NULL result -> return 0.
Else `mov ecx,[esi+4]` reload + `mov edi,[ecx+0x1c]` reads
CRes::m_nResSizeActual (exe annotation `/* 001C */` in src/CRes.h)
BEFORE releasing; `call 0x4022b0` (pinned src/CResBIO.cpp:35 and
src/CResCHR.cpp:31 -- VC6 COMDAT-folded Release spellings); return edi.

Ours 0x4a8610-0x4a8639 (map ?GetDataSize@CCreatureFile@@QAEIXZ,
thiscall ret u32): identical shape.  `mov ecx,[esi+4]` (ours pRes@4,
PDB-resolved), NULL -> return 0; `call 0x41df70` -> jmp
?Demand@CResCRE@@QAEPAXXZ 0x6f0d10 (same CResCRE spelling as the exe's
0x401f10); NULL -> return 0; reload pRes, read m_nResSizeActual (ours
offset live from our_offsets(pdb,'CRes'), = 0x1C) BEFORE the Release
call; `call 0x417d78` -> jmp ?Release@CRes@@QAEHXZ 0x6ec400 -- ours
resolves the non-virtual pRes->Release() through the base CRes
spelling (CRes.obj), while the exe's folded thunk is the CResBIO
spelling; return the size.

Fixture: this is a 0x10 CCreatureFile planted with 0xFF (garbage
sensitivity) except pRes; pRes is either NULL or the address of a
blk_alloc'd 0x60 stand-in CRes block (covers the 0x50 modelled CRes
plus a [0x50,0x60) tail), planted 0xFF except m_nResSizeActual
(exe 0x1C literal / ours live offset) and a demand-result cell at
+0x58 (unmodelled tail, same both sides).  Demand is stubbed on both
sides (thiscall nargs 0 pop 0) with an action that returns the cell
value and records (this); flipping the cell between 0 and a planted
buffer address across sets is the control-flow-driving ret flip (je
arm choice), proven by the differing call streams (1 call vs 2 calls)
and return values.  Release is stubbed on both sides with
default {'ret': 0} (auto-recorded, thiscall nargs 0 pop 0); the real
bodies never run, so the exe-CResBIO vs ours-CRes callee-spelling
difference is absorbed under the shared hook name 'CRes::Release'
(callee-spelling waiver family, Task 213).  No other state is written:
final state is the identical planted garbage, so verdicts compare the
return lane, the call stream, and branch arm choice.
"""

import struct

CASE = {
    'name': 'CCreatureFile::GetDataSize',
    'short': 'GetDataSize: pRes NULL / Demand NULL / m_nResSizeActual lane',
    'exe': 0x7123C0,
    'ours': ('map', '?GetDataSize@CCreatureFile@@QAEIXZ'),
    'convention': 'thiscall',
    'this_class': 'CCreatureFile',
    'this_size': 0x10,
    'members': (),
    'field_mapped': False,
    'vptr_norm': False,
    'returns': 'u32',
    'extra': {
        'dem_orig': 0x401F10,                                # exe Demand
        'dem_ours': ('map', '?Demand@CResCRE@@QAEPAXXZ'),
        'rel_orig': 0x4022B0,                                # exe Release (folded)
        'rel_ours': ('map', '?Release@CRes@@QAEHXZ'),
    },
}

RES_BLOCK = 0x60       # stand-in CRes: modelled [0,0x50) + demand cell tail
DEMAND_CELL = 0x58     # unmodelled [0x50,0x60) tail, planted both sides
PRES_OFF_EXE = 4       # exe pin: 0x7123c3 mov ecx,[esi+4]
SIZE_OFF_EXE = 0x1C    # exe pin: 0x7123de mov edi,[ecx+0x1c]


def _demand(mach, raw):
    # Stubbed Demand (thiscall nargs 0, raw[0] = this = pRes): return the
    # planted cell value (0 -> function returns 0; buffer ptr -> the size
    # lane runs) and record the receiver so both sides' call streams carry
    # the same pRes token.
    ret = struct.unpack('<I', mach.uc.mem_read(raw[0] + DEMAND_CELL, 4))[0]
    rec = mach._rec_args({'nargs': 0, 'arg_masks': [None]}, raw)
    return ret, rec


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    res = blk_alloc(RES_BLOCK)
    buf = blk_alloc(4)                     # Demand-success pointer (unread)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [])

    m.set_this(0, b'\xff' * CASE['this_size'])
    m.uc.mem_write(res, b'\xff' * RES_BLOCK)

    if side == 'ours':
        pres_off = ctx['off'][side]['pRes']          # live PDB resolution
        from layout import our_offsets
        size_off = our_offsets(ctx['pdb'], 'CRes')['m_nResSizeActual'][0]
    else:
        pres_off = PRES_OFF_EXE                      # exe disasm pin
        size_off = SIZE_OFF_EXE
    pres_val = res if inp.get('has_res') else 0
    m.set_this(pres_off, struct.pack('<I', pres_val))
    m.uc.mem_write(res + size_off,
                   struct.pack('<I', inp.get('size', 0x11)))
    m.uc.mem_write(res + DEMAND_CELL,
                   struct.pack('<I', buf if inp.get('demand_ok') else 0))
    m.this_init = bytes(m.uc.mem_read(m.this_addr, m.this_size))

    dem = {'name': 'CResCRE::Demand', 'kind': 'code', 'conv': 'thiscall',
           'nargs': 0, 'pop': 0, 'arg_masks': [None], 'action': _demand}
    m.add_stub(dict(dem, addr=addrs['dem_orig']))
    m.add_stub(dict(dem, addr=addrs['dem_ours']))
    rel = {'name': 'CRes::Release', 'kind': 'code', 'conv': 'thiscall',
           'nargs': 0, 'pop': 0, 'default': {'ret': 0}}
    m.add_stub(dict(rel, addr=addrs['rel_orig']))
    m.add_stub(dict(rel, addr=addrs['rel_ours']))
    return m


SETS = {
    'null-pres': dict(has_res=0),
    'demand-null': dict(has_res=1, demand_ok=0, size=0x11),
    'size-16': dict(has_res=1, demand_ok=1, size=0x10),
    'size-big': dict(has_res=1, demand_ok=1, size=0x1234),
}
