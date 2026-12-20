"""0x549290 CSearchRequest::~CSearchRequest(), differential emu.

69 bytes: four NULL-guarded scalar deletes in field order --
[esi+0x38] m_partyIds (0x549293-0x5492A0), [esi+0x3C] m_targetIds
(0x5492A3-0x5492B0), [esi+0x40] m_targetPoints (0x5492B3-0x5492C0),
[esi+0x5C] m_pPath (0x5492C3-0x5492D0), each `mov eax,[esi+off];
test; je; push eax; call 0x7FC984 operator delete; add esp,4`, then
pop esi; ret.  No member stores (no NULL-out after delete), no base
dtor.  Ours (src/CSearchBitmap.cpp ~CSearchRequest) is the same four
guards at the same offsets (packed static_assert sizeof == 0x60);
the compiled body (ours 0x7D0030) pushes the sized-delete length
(4/4/8/4) and deletes through ILT 0x404B33 -> ??3@YAXPAXI@Z.

Fixture: this = the 0x60-byte CSearchRequest; the four pointers are
planted per side from exe-frozen / PDB-live offsets with small heap
blocks when the set wants them non-NULL.  Paired stub 'operator
delete' with per-side arity (exe plain delete, cdecl 1 arg; ours
sized delete, cdecl 2 args) after c43d590 -- inline_ok, action
'free'.  Sets pin: no deletes at all, each member alone (drives all
four guards), all four in field order (pins the delete sequence),
and a mixed shape (first NULL, rest live).
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CSearchRequest::~CSearchRequest',
    'short': '~CSearchRequest()',
    'exe': 0x549290,
    'ours': ('map', '??1CSearchRequest@@QAE@XZ'),
    'convention': 'thiscall',
    'this_class': 'CSearchRequest',
    'this_size': 0x60,
    'members': ('m_partyIds', 'm_targetIds', 'm_targetPoints', 'm_pPath'),
    'field_mapped': False,
    'extra': {'del': 0x7FC984, 'del_ours': ('map', '??3@YAXPAXI@Z')},
    'returns': 'void',
}

EXE_OFFS = {'m_partyIds': 0x38, 'm_targetIds': 0x3C,
            'm_targetPoints': 0x40, 'm_pPath': 0x5C}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO

    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        og = layout.our_offsets(pdb, 'CSearchRequest')
        offs = {k: og[k][0] for k in EXE_OFFS}
    else:
        offs = EXE_OFFS               # exe-frozen, cited in the docstring

    this = blk_alloc(CASE['this_size'])

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [])

    m.add_stub({'name': 'operator delete', 'kind': 'code', 'addr':
                addrs['del' if side == 'orig' else 'del_ours'],
                'conv': 'cdecl',
                'nargs': 1 if side == 'orig' else 2, 'pop': 0,
                'action': 'free', 'inline_ok': True})

    for key, n in (('m_partyIds', 0x10), ('m_targetIds', 0x10),
                   ('m_targetPoints', 0x20), ('m_pPath', 0x10)):
        if inp.get(key):
            blk = blk_alloc(n)
            m.uc.mem_write(this + offs[key], struct.pack('<I', blk))
    return m


SETS = {
    # every pointer NULL: no delete fires on either side
    'sr-null': {},
    # each member alone: drives each of the four guards
    'sr-party-ids': dict(m_partyIds=1),
    'sr-target-ids': dict(m_targetIds=1),
    'sr-target-pts': dict(m_targetPoints=1),
    'sr-path': dict(m_pPath=1),
    # all four live: pins the field-order delete sequence
    'sr-all-four': dict(m_partyIds=1, m_targetIds=1, m_targetPoints=1,
                        m_pPath=1),
    # first guard dead, rest live
    'sr-mixed': dict(m_targetIds=1, m_targetPoints=1, m_pPath=1),
}
