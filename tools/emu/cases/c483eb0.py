"""0x483EB0 CGameDialogSprite::EnterDialog.

Differential check for the dialog-entry selector (thiscall, DWORD
index, CGameSprite* pSprite, int a3; BOOL in full EAX; exe
0x483EB0-0x483EF3, no SEH, no cookie check; ours
?EnterDialog@CGameDialogSprite@@QAEHIPAVCGameSprite@@IH@Z 0x546140,
src/CGameDialog.cpp marker // 0x483EB0, ebp frame, no SEH, no cookie
check):

  * both sides read m_dialogEntries.m_pData ([this+8]+4 -> +0xC) and
    index it UNGUARDED: entry = m_pData[index] -- there is NO
    m_nSize bounds check on either side (exe 0x483eb6-0x483eb9, ours
    0x546143-0x546149).  The 'oob' set drives the read-past slot
    (explicitly zeroed inside the allocated buffer) through the same
    NULL arm on both sides.
  * NULL arm (exe 0x483ec0-0x483ec5 / ours 0x546150-0x546154): store
    m_currentEntryIndex (+0x38) = 0 and return 0.  Full EAX = 0 both
    sides (exe xor eax,eax; ours' eax IS the zeroed entry it loaded).
  * live arm: store m_currentEntryIndex = index, m_waitingForResponse
    (+0x3C) = 1, m_responseMarker (+0x40) = marker, then call
    CGameDialogEntry::Handle on the entry with (pSprite,
    m_playerColor, a3) pushed in that stack order (exe 0x483ee2-ee9;
    ours pushes a3/color/pSprite interleaved with the stores at
    0x546157-0x546167 -- same stack order at the call), then return 1.

MODELED SOURCE OF m_responseMarker (disclosed, same precedent as
ClearMarshal row 3): the exe loads it from the image global
[0x84C960] (0x483ed2) -- the shipped image holds 0xFFFFFFFF there
(probed while building case c483970; the fixture plants the same
shipped value explicitly for determinism) -- while ours stores the
literal -1 (0x54616a).  Same observable store, different source;
the compare pins the resulting +0x40 value AND the Handle call on
both sides.

Codegen-only deltas, no compare impact: ours uses an ebp frame vs
the exe's ebp-free esp frame; ours reaches Handle through the ILT
thunk 0x41be23 -> 0x5464c0 (the stub sits on the real callee, like
c67cb50's ClearMarshal lane).

Stub plan:
  * CGameDialogEntry::Handle -- COMPARED paired (exe 0x484900 /
    ours ?Handle@CGameDialogEntry@@QAEXPAVCGameSprite@@IH@Z
    0x5464c0), thiscall nargs 3 pop 0xC, arg_masks [None x4]: the
    receiver AND all three arguments compare in full.  This is the
    row's strongest claim: exactly one call per side on the live
    sets, receiver = the planted entry, args (pSprite, 0x2A, a3)
    identical; zero calls on the null/oob sets.  (Handle's body is
    its own row's business; stubbing keeps this case about the
    selector's stores, gate and call.)

SET COVERAGE: 'null' (empty slot 0), 'live0' (idx 0 -> entry 1),
'live1' (idx 1 -> entry 2), 'oob' (idx 2, one entry + explicit zero
sentinel slot -> read-past NULL arm).
CHECK REACH: Handle once per side iff the entry is non-NULL; return
1 on live sets, 0 on null/oob, identical both sides.
"""
import struct
from pathlib import Path

import layout

pack = struct.pack

CASE = {
    'name': 'CGameDialogSprite::EnterDialog',
    'short': 'c483eb0',
    'exe': 0x483EB0,
    'ours': ('map',
             '?EnterDialog@CGameDialogSprite@@QAEHIPAVCGameSprite@@H@Z'),
    'convention': 'thiscall',
    'this_class': 'CGameDialogSprite',
    'this_size': 0x62,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {
        'handle_orig': 0x484900,
        'handle_ours': ('map',
                        '?Handle@CGameDialogEntry@@QAEXPAVCGameSprite@@'
                        'IH@Z'),
        'marker_orig': 0x84C960,   # exe's responseMarker global source
        # iwd2r's own call, a mod's portrait of the speaker
        'speaker_ours': ('map',
                         '?Show@speaker_portrait@render@@YAXPAVCGameSprite@@'
                         '@Z'),
    },
    'returns': 'u32',              # BOOL in full EAX both sides
}

SETS = {
    # empty slot 0 -> NULL arm: +0x38 = 0, return 0, no Handle call.
    'null': dict(idx=0, n_entries=0),
    # idx 0 -> entry 1: full live arm, Handle(entry1, ...).
    'live0': dict(idx=0, n_entries=1),
    # idx 1 -> entry 2: second slot, Handle(entry2, ...).
    'live1': dict(idx=1, n_entries=2),
    # idx 2 past the one entry: read-past into the explicit zero
    # sentinel slot -> same NULL arm (both sides are unguarded here).
    'oob': dict(idx=2, n_entries=1),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO

    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    spr = blk_alloc(size)
    pspr = blk_alloc(0x20)         # fake CGameSprite* argument
    n = inp['n_entries']
    # n entry slots + one explicit zero sentinel slot, so the oob
    # read stays inside the allocated buffer and deterministic.
    arr = blk_alloc(4 * (n + 1))
    entries = [blk_alloc(4) for _ in range(n)]

    m = Machine(side, pe, addrs[side], 'thiscall', spr, CASE['this_size'],
                [('index', blk_alloc(4), 4, 'val'),
                 ('pSprite', blk_alloc(4), 4, 'val'),
                 ('a3', blk_alloc(4), 4, 'val')])
    m.set_arg('index', 0, pack('<I', inp['idx']))
    m.set_arg('pSprite', 0, pack('<I', pspr))
    m.set_arg('a3', 0, pack('<I', 0x33))

    if side == 'orig':
        # exe listing literals (annotate 0x483EB0): m_dialogEntries
        # @+8 {vptr, m_pData +0xC}, m_currentEntryIndex +0x38,
        # m_waitingForResponse +0x3C, m_responseMarker +0x40,
        # m_playerColor +0x44; responseMarker global 0x84C960.
        o = {'pdata': 0xC, 'curidx': 0x38, 'waiting': 0x3C,
             'marker': 0x40, 'pcolor': 0x44}
        # shipped-image value of the responseMarker global (probed in
        # row 3); planted explicitly so the exe lane's +0x40 store is
        # deterministic.
        m.uc.mem_write(addrs['marker_orig'], pack('<I', 0xFFFFFFFF))
    else:
        pdb = Path(pe.path).with_suffix('.pdb')
        eo = layout.our_offsets(pdb, 'CGameDialogSprite')
        o = {'pdata': eo['m_dialogEntries'][0] + 4,
             'curidx': eo['m_currentEntryIndex'][0],
             'waiting': eo['m_waitingForResponse'][0],
             'marker': eo['m_responseMarker'][0],
             'pcolor': eo['m_playerColor'][0]}
        # ours stores the literal -1 (0x54616a); nothing to plant.

    # 0x77 pre-fill so every store lands on a nonzero prior value
    # (the null arm's +0x38 = 0 write visibly clears 0x77777777).
    m.uc.mem_write(spr, b'\x77' * size)
    m.uc.mem_write(spr + o['pcolor'], pack('<I', 0x2A))
    m.uc.mem_write(spr + o['pdata'], pack('<I', arr))
    for i, e in enumerate(entries):
        m.uc.mem_write(arr + 4 * i, pack('<I', e))
    m.uc.mem_write(arr + 4 * n, pack('<I', 0))   # explicit sentinel

    # the row's call claim: one Handle per live entry, receiver AND
    # all three arguments compared in full.
    m.add_stub({'name': 'CGameDialogEntry::Handle', 'kind': 'code',
                'addr': addrs['handle_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 0xC,
                'arg_masks': [None, None, None, None],
                'default': {'ret': 0}})
    if side == 'ours':
        # DEVIATION in the source: draws nothing without a mod.
        m.add_stub({'name': 'speaker_portrait::Show', 'kind': 'code',
                    'addr': addrs['speaker_ours'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': 0}})
    return m
