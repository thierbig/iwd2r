"""0x4668B0 CGameAIBase::StartMusic() -- play the current action's song.

exe (annotate 0x4668B0, /tmp/task97-nsb5/exe-4668B0.txt):
    mov eax, ecx                          ; this
    mov ecx, dword ptr [eax + 0x12]       ; m_pArea (CGameObject base) -- VC6
    test ecx, ecx                         ; keeps the guard value IN ECX: it
    jne 0x4668c0                          ; doubles as PlaySong's receiver
    mov ax, word ptr [0x8485ca]           ; ACTION_ERROR (-2)
    ret
0x4668c0:
    mov edx, dword ptr [eax + 0x530]      ; m_curAction.m_specificID2 (flags)
    mov eax, dword ptr [eax + 0x52c]      ; m_curAction.m_specificID (slot)
    push edx                              ; arg2
    push eax                              ; arg1
    call 0x479e80                         ; CGameArea::PlaySong(SHORT, DWORD)
    mov ax, word ptr [0x8485c4]           ; ACTION_DONE (-1)
    ret

ours (src/CGameAIBase.cpp 4664): NULL m_pArea -> ACTION_ERROR; else
m_pArea->PlaySong(static_cast<SHORT>(m_curAction.m_specificID),
m_curAction.m_specificID2); ACTION_DONE.

The exe offsets are frozen listing literals; ours' are live per side:
m_pArea from ctx['off'] (exe src /* 0012 */ comment vs build PDB through
the CGameObject base), the action fields as exe_offsets_dir('CAIAction')
(m_specificID 0xB6 / m_specificID2 0xBA under m_curAction 0x476 = the
0x52c/0x530 the listing pushes, asserted) vs
layout.nested_offset(pdb, 'CGameAIBase', ('m_curAction', ...)).

The two return words need NO planting (c532ca0's INVALID_INDEX rule):
each side reads its own image .data static -- pefile-verified this
worktree's binaries, exe 0x8485C4 = ff ff (-1) and 0x8485CA = fe ff (-2),
matching our CGameAIBase::ACTION_DONE/ACTION_ERROR (-1/-2,
src/CGameAIBase.cpp 45/54).  Despite the G1-GLOBALS batch label this
function derefs no planted engine global at all: the guard receiver is
the seeded m_pArea member and the only image reads are those two statics
compared by value.  'returns': 'u16' -- the exe leaves stale upper EAX
halves (guard arm: the `this` pointer; play arm: the slot dword), ours
returns the constant clean; compared at the declared SHORT width
(c467a80 precedent).

The one codegen seam: arg1's upper half.  The exe pushes the RAW dword
m_specificID; ours truncates to SHORT (the callee's declared parameter)
and MSVC sign-extends the push.  C++-identical at the callee's width --
PlaySong reads a SHORT -- so the stub compares arg1 at 0xFFFF (declared
width, c43a470's WORD-arg mask rule) and never asks ours to mimic VC6's
wider push.  arg2 (flags, DWORD both sides) and the receiver ECX (the
same planted area pointer) compare in full.  PlaySong is stubbed, NOT
inline_ok: which call runs (and with which receiver/args) IS the
observable, and the guard arm must show zero calls.

this_size 0x5A0 (the CGameAIBase family size every sibling case pins)
enlarged by ctx['our_end'] so ours' drifted m_curAction tail fits.

SETS sweep the guard edge and the slot/flags width edges: the normal
play, the NULL-area error arm, negative and max-width slots, a
beyond-SHORT slot that exercises exactly the masked upper half, and a
top-bit flags dword.
"""

import struct
from pathlib import Path

# exe side: frozen listing literals (0x4668b2/c0-c6).  ours side: resolved
# live in build().
EXE_AREA = 0x12            # CGameObject::m_pArea
EXE_SLOT = 0x52C           # m_curAction + CAIAction::m_specificID
EXE_FLAGS = 0x530          # m_curAction + CAIAction::m_specificID2

CASE = {
    'name': 'CGameAIBase::StartMusic',
    'short': 'CGameAIBase::StartMusic',
    'exe': 0x4668B0,
    'ours': 'CGameAIBase::StartMusic',
    'convention': 'thiscall',
    'this_class': 'CGameAIBase',
    'this_size': 0x5A0,
    'members': ('m_pArea', 'm_curAction'),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {'playsong_orig': 0x479E80,
              'playsong_ours': ('map', '?PlaySong@CGameArea@@QAEXFI@Z')},
    'returns': 'u16',
}

def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    area = blk_alloc(0x10)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])
    off = ctx['off'][side]

    # action-field offsets: exe = frozen listing check against the src
    # comments (0x476 + 0xB6/0xBA = 0x52C/0x530); ours = live nested path
    # through the build PDB (never an ours-side literal)
    if side == 'orig':
        import layout
        src = Path(__file__).resolve().parents[3] / 'src'
        act = off['m_curAction']
        sub = layout.exe_offsets_dir('CAIAction', src)
        slot_off, flags_off = act + sub['m_specificID'], act + sub['m_specificID2']
        assert slot_off == EXE_SLOT and flags_off == EXE_FLAGS, \
            f'exe layout drifted from the listing: {slot_off:#x}/{flags_off:#x}'
        area_off = off['m_pArea']
        assert area_off == EXE_AREA, f'exe m_pArea drifted: {area_off:#x}'
    else:
        pdb = Path(pe.path).with_suffix('.pdb')
        slot_off = _nested(pdb, 'm_specificID')
        flags_off = _nested(pdb, 'm_specificID2')
        area_off = off['m_pArea']

    m.set_this(area_off, struct.pack('<I',
                                     0 if inp.get('area_null') else area))
    m.set_this(slot_off, struct.pack('<i', inp['slot']))
    m.set_this(flags_off, struct.pack('<I', inp['flags'] & 0xFFFFFFFF))
    # receiver ECX = the guard value on the exe (VC6 keeps it), m_pArea on
    # ours -- the SAME planted pointer either way
    m.add_stub({'name': 'CGameArea::PlaySong', 'kind': 'code',
                'addr': addrs['playsong_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'default': {'ret': 0},
                # arg1: exe pushes the raw dword, ours the SHORT-cast
                # sign-extended push -- compare at the callee's declared
                # width (docstring)
                'arg_masks': [None, 0xFFFF, None]})
    return m


def _nested(pdb, leaf):
    import layout
    return layout.nested_offset(pdb, 'CGameAIBase',
                                ('m_curAction', leaf))


SETS = {
    # the play arm: PlaySong(area, slot 3, flags 1), return ACTION_DONE
    'set1-play': dict(slot=3, flags=1),
    # NULL m_pArea: zero stub calls, return ACTION_ERROR
    'set2-null-area': dict(slot=3, flags=1, area_null=True),
    # negative slot (exe pushes 0xFFFFFFFF, ours sign-extends the SHORT
    # cast to the same dword) and all-ones flags
    'set3-slot-neg': dict(slot=-1, flags=0xFFFFFFFF),
    # slot 0, top-bit flags
    'set4-slot0-flags-top': dict(slot=0, flags=0x80000000),
    # SHORT-positive edge slot, INT_MAX flags
    'set5-slot-max': dict(slot=0x7FFF, flags=0x7FFFFFFF),
    # beyond-SHORT slot: the masked upper half is exactly where the exe's
    # raw dword push and ours' sign-extended push differ
    'set6-slot-wide': dict(slot=0x12345678, flags=0x2),
}
