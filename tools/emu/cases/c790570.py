"""Differential emu case: CChitin::Resume (exe 0x790570).

Resume after a pause: refresh the three dbl-click counters from
m_mouseDblClickTime, interleaved with GetAsyncKeyState probes of
m_mouseLButton / m_mouseRButton / VK_MBUTTON (exe listing: GAS IAT slot
0x8474A8 cached into EBX at entry); then, if pActiveEngine != NULL
([esi+0x3C4] at 0x79059D), probe GetNumVirtualKeys (synthetic vtable
+0xA0) with a SIGNED SHORT guard (`test bp,bp; jle`), and for a
positive count call GetVirtualKeys (+0xA4) and re-probe GAS per
m_keyCode ([edi+4], stride 8) folding into m_repeatCount with
`neg ax; sbb eax,eax; ...; neg eax` = (SHORT)result != 0 ? 1 : 0;
finally m_bReInitializing = FALSE (`mov byte [esi+0xE0],0` at
0x7905E7/0x7905F3 on BOTH paths).  Ours (src/CChitin.cpp // 0x790570)
expresses the same sequence, including the SHORT-fold as `!= 0` on the
SHORT return and the same interleaved probe order.

Sets: full pass with 2 keys and GAS 0x8000 (repeatCounts land 1);
no pActiveEngine (engine block skipped, counters + 3 probes still
fire); zero key count (count guard skips, GetVirtualKeys never
called); count 0xFFFF as SHORT negative (signed guard skips); GAS ret
0 (repeatCounts land 0).

Disclosed deviations, none stepped around:
- GetAsyncKeyState returns one shared inp value for the whole pass
  (mouse probes + key re-probes), so the probe ARGUMENTS are compared
  unmasked (mouseL seed, mouseR seed, the VK_MBUTTON literal 4, then
  each m_keyCode) and the probe order is pinned; the exe stdcall
  import pops 4, ours' cdecl wrapper pops 0 (c790860 pattern).
- The pActiveEngine fixture carries a synthetic vtable (kind='iat'
  stubs at vt+slot, c790860/c790fe0 pattern); slot numbers 0xA0/0xA4
  match on both sides by the CWarp.h vtable comments.
- The key array is a case-owned 8-byte-stride fixture laid out
  identically on both sides (neutral input): each side walks it with
  its OWN CKeyInfo offsets, so a live-offset divergence would surface
  as a write-seq/final-state DIFF, not hide.
- The counters are seeded 0 and m_bReInitializing 1 so every store
  this function makes (three copies from dbltime, repeatCounts,
  FALSE) is an observed write in the write-seq/final-state.
"""

import struct
from pathlib import Path

# exe-side frozen listing literals (0x790570 listing /tmp/task139/dis790570.txt)
EXE_MOUSEL_OFF = 0x04
EXE_MOUR_OFF = 0x08
EXE_LDBL_OFF = 0x18          # m_mouseLDblClickCount
EXE_RDBL_OFF = 0x28          # m_mouseRDblClickCount
EXE_MDBL_OFF = 0x38          # m_mouseMDblClickCount
EXE_DBLTIME_OFF = 0x3C       # m_mouseDblClickTime
EXE_REINIT_OFF = 0xE0        # m_bReInitializing (BYTE)
EXE_ACTIVE_OFF = 0x3C4       # pActiveEngine
DBLTIME = 0x2A               # seeded m_mouseDblClickTime pin

CASE = {
    'name': 'CChitin::Resume',
    'short': 'Resume: 3 dbl-click counters from m_mouseDblClickTime '
             '(interleaved GAS probes mouseL/mouseR/VK_MBUTTON), '
             'pActiveEngine key-array re-probe into m_repeatCount '
             '(SHORT != 0 fold), m_bReInitializing = FALSE on both '
             'guard paths',
    'exe': 0x790570,
    'ours': ('map', '?Resume@CChitin@@QAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CChitin',
    'this_size': 0x2000,
    'members': ('m_mouseLDblClickCount', 'm_mouseRDblClickCount',
                'm_mouseMDblClickCount', 'm_bReInitializing',
                'pActiveEngine'),
    'field_mapped': True,
    'vptr_norm': True,
    'returns': 'void',
    'extra': {
        'gas_orig': 0x8474A8,
        'gas_ours': ('map', '?GetAsyncKeyState@@YAFH@Z'),
    },
}

W = dict(active=1, nkeys=2, gas=0x8000)
SETS = {
    's1-full-2keys-gas8000': dict(W),
    's2-no-engine':          dict(W, active=0),
    's3-zero-keys':          dict(W, nkeys=0),
    's4-neg-count':          dict(W, nkeys=0xFFFF),
    's5-gas0':               dict(W, gas=0),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_PTR, BLK_LO, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO                    # same block addresses both sides
    pack = struct.pack

    this = blk_alloc(CASE['this_size'])
    engine = blk_alloc(0x40)               # pActiveEngine fixture (may be NULL)
    keys = blk_alloc(0x20)                 # 2 x CKeyInfo {u32, BYTE, pad 3}
    vt, vt_eng = blk_alloc(0x100), blk_alloc(0x100)

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [])

    # planted reads: exe offsets are frozen listing literals; ours resolve
    # live from the build PDB (names per src/CChitin.h)
    if side == 'orig':
        mousel, mour = EXE_MOUSEL_OFF, EXE_MOUR_OFF
        ldbl, rdbl, mdbl = EXE_LDBL_OFF, EXE_RDBL_OFF, EXE_MDBL_OFF
        dbltime, reinit, active = EXE_DBLTIME_OFF, EXE_REINIT_OFF, EXE_ACTIVE_OFF
    else:
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        ch = layout.our_offsets(pdb, 'CChitin')
        mousel = ch['m_mouseLButton'][0]
        mour = ch['m_mouseRButton'][0]
        ldbl = ch['m_mouseLDblClickCount'][0]
        rdbl = ch['m_mouseRDblClickCount'][0]
        mdbl = ch['m_mouseMDblClickCount'][0]
        dbltime = ch['m_mouseDblClickTime'][0]
        reinit = ch['m_bReInitializing'][0]
        active = ch['pActiveEngine'][0]

    m.uc.mem_write(this, pack('<I', vt))   # vptr unused: no virtuals on this
    m.uc.mem_write(this + mousel, pack('<I', 0x41))
    m.uc.mem_write(this + mour, pack('<I', 0x42))
    m.uc.mem_write(this + dbltime, pack('<I', DBLTIME))
    # counters seeded 0 so the copy from dbltime is an observed write
    m.uc.mem_write(this + active, pack('<I', engine if inp['active'] else 0))
    m.uc.mem_write(this + reinit, bytes([1]))  # the FALSE store must be visible
    m.uc.mem_write(engine, pack('<I', vt_eng))
    # CKeyInfo[2]: m_repeatCount seed (overwritten when the loop runs)
    # + m_keyCode probe bytes -- identical layout both sides (neutral fixture)
    m.uc.mem_write(keys, pack('<IIII', 0xAAAAAAAA, 0x41, 0xAAAAAAAA, 0x42))

    # synthetic CWarp vtable, identical address both sides
    m.add_stub({'name': 'CWarp::GetNumVirtualKeys', 'kind': 'iat',
                'addr': vt_eng + 0xA0, 'conv': 'thiscall', 'nargs': 0,
                'pop': 0, 'default': {'ret': inp['nkeys']}})
    m.add_stub({'name': 'CWarp::GetVirtualKeys', 'kind': 'iat',
                'addr': vt_eng + 0xA4, 'conv': 'thiscall', 'nargs': 0,
                'pop': 0, 'default': {'ret': keys}})

    # ---- exe/ours paired stub, identical NAME per side ----
    m.add_stub({'name': 'GetAsyncKeyState',
                'kind': 'iat' if side == 'orig' else 'code',
                'addr': addrs['gas_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 4 if side == 'orig' else 0,
                'arg_masks': [None], 'default': {'ret': inp['gas']}})
    return m
