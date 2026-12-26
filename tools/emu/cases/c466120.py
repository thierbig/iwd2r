"""0x466120 CGameAIBase::ChangeTileState(CGameTiledObject* target) -> SHORT.

XOR-polarity tile toggle driven by m_curAction.m_specificID vs the
target's flag bit 0 (src/CGameAIBase.cpp:4637 -- ours is a verbatim
expression of this shape).

exe (listing /tmp/task127/x466120.txt):
    0x466120 mov eax,ecx (this); 0x466122 mov ecx,[esp+4] (target);
    0x466126 test + 0x466128 jne; NULL arm 0x46612a returns word
    [0x8485CA] (ACTION_ERROR), ret 4, no touches.  Else 0x466133 mov
    edx,[eax+0x52c] (m_curAction.m_specificID full DWORD, 0x476+0xB6;
    ours seeds its own live m_curAction+m_specificID offset) and
    0x46613b mov al,byte [ecx+0x5a0] (target->m_dwFlags /* 05A0 */,
    tested at bit 0 -- exe loads the low byte, ours tests the dword's
    bit 0; same decision).  Polarity: specificID != 0 -> 0x466143 test
    al,1 / 0x466145 je skip (bit SET toggles); specificID == 0 ->
    0x466155 test al,1 / 0x466157 jne skip (bit CLEAR toggles).
    ToggleState 0x4CC890 is a DIRECT (non-virtual) thiscall on both
    sides -- ours' call compiles through the ILT to its out-of-line
    CGameTiledObject::ToggleState -- stubbed on both sides here (its
    tile-machinery body is out of this row's scope; the CALL ITSELF,
    receiver = the target pointer, is the observable).  All non-NULL
    arms return word [0x8485C4] (ACTION_DONE) at 0x46614c/0x46615e.

Stubbed:
    CGameTiledObject::ToggleState  stub, NOT inline_ok: the recorded
                  call (receiver = target) is the observable; absent on
                  the skip/NULL sets, whose call lists are empty.

Returns 'u16' -- SHORT (src/CGameAIBase.h); exe reads its ACTION_DONE /
ACTION_ERROR words at 0x8485C4/0x8485CA (.rdata), ours returns the
constants; compared at 16 bits.
"""

import struct

_GEO = {}                # side -> {'flags', 'spec'}


def _geo(side, pe):
    """CGameTiledObject::m_dwFlags + CAIAction m_specificID per side:
    exe from the src /* XXXX */ comments (vanilla literals, never rot);
    ours live from the build PDB so a main-side layout move fails
    loudly."""
    if side not in _GEO:
        from pathlib import Path
        import layout
        src = Path(__file__).resolve().parents[3] / 'src'
        if side == 'orig':
            _GEO[side] = {'flags': layout.exe_offsets_dir(
                'CGameTiledObject', src)['m_dwFlags'],
                'spec': layout.exe_offsets_dir(
                    'CAIAction', src)['m_specificID']}
        else:
            pdb = Path(pe.path).with_suffix('.pdb')
            _GEO[side] = {'flags': layout.our_offsets(
                pdb, 'CGameTiledObject')['m_dwFlags'][0],
                'spec': layout.our_offsets(
                    pdb, 'CAIAction')['m_specificID'][0]}
    return _GEO[side]


CASE = {
    'name': 'CGameAIBase::ChangeTileState',
    'short': 'AIBase::ChangeTileState',
    'exe': 0x466120,
    'ours': 'CGameAIBase::ChangeTileState',
    'convention': 'thiscall',
    'this_class': 'CGameAIBase',
    'this_size': 0x5A0,
    'members': ('m_curAction',),
    'field_mapped': True,
    'extra': {'tgl_orig': 0x4CC890,
              'tgl_ours': ('map', '?ToggleState@CGameTiledObject@@QAEXXZ')},
    'returns': 'u16',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    off = ctx['off'][side]
    geo = _geo(side, pe)
    this = blk_alloc(CASE['this_size'])
    tgt_cell = blk_alloc(4)
    target = blk_alloc(0x600)              # fake CGameTiledObject: only
    #                                        [target+m_dwFlags] is read
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('target', tgt_cell, 4, 'val')])
    m.set_arg('target', 0,
              struct.pack('<I', target if inp['target'] else 0))
    m.uc.mem_write(target + geo['flags'], struct.pack('<I', inp['flags']))
    # m_curAction.m_specificID at each side's own live offset -- exe
    # 0x476+0xB6 = 0x52c (0x466133 mov edx,dword).
    m.set_this(off['m_curAction'] + geo['spec'],
               struct.pack('<I', inp['specificId']))
    # thiscall void(): this in ecx only, nothing pushed, callee pops
    # nothing (c45f980 GetArea/GetInfinity precedent).
    m.add_stub({'name': 'CGameTiledObject::ToggleState', 'kind': 'code',
                'addr': addrs['tgl_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'action': 'plain', 'ret': 0})
    return m


SETS = {
    # 1. specificID nonzero, bit SET -> toggles, ACTION_DONE
    's01-nonzero-odd-toggles': dict(target=1, flags=1, specificId=1),
    # 2. specificID nonzero, bit CLEAR -> skip, ACTION_DONE, no call
    's02-nonzero-even-skip': dict(target=1, flags=0, specificId=1),
    # 3. specificID zero, bit CLEAR -> toggles
    's03-zero-even-toggles': dict(target=1, flags=0, specificId=0),
    # 4. specificID zero, bit SET -> skip
    's04-zero-odd-skip': dict(target=1, flags=1, specificId=0),
    # 5. NULL target -> ACTION_ERROR, nothing called
    's05-null-target': dict(target=0, flags=0xDEAD, specificId=0xBEEF),
    # 6. upper-bit noise: specificID 0xffffffff, flags 0x80000001 -> toggle
    's06-edge-values': dict(target=1, flags=0x80000001, specificId=0xFFFFFFFF),
}
