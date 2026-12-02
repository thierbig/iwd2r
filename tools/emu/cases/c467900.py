"""0x467900 CGameAIBase::FadeFromColor(this) -- queue a screen-fade-from message.

exe (annotate 0x467900):
    Twin of 0x467880 (same shape, see that case): operator new(0x10) via
    0x7FC95B, NULL skips the inline ctor stores; the ctor's bFadeTo byte
    at msg+0xC is 0, not 1.  Stores: [msg]=own vtable, +4/+8 = [this+0x5C]
    (m_id), +0xD/+0xE/+0xF = bytes of [this+0x540] (m_dest.x),
    [this+0x544] (m_dest.y), [this+0x52C] (m_specificID)
    AddMessage(msg, 0): edx=[0x8CF6DC]; lea ecx,[edx+0x4980] -- the handler
    is an embedded member, GetMessageHandler() is inlined; call 0x4F7500
    mov ax, word [0x8485C4]  == ACTION_DONE (-1)

ours runs the same shape (src/CGameAIBase.cpp) with the ctor out-of-line
(CMessage.cpp) and GetMessageHandler() out-of-line (CBaldurChitin.cpp
0x4537E0, a pure & m_cMessageHandler); both execute real and unwatched, so
AddMessage is the only entry in the call list.

Layout reconciliation (the field_map rule, applied to the setup constants):
the rebuild's class layouts are known to diverge from the VC6 original --
CAIAction m_dest/m_specificID sit at 0xD8/0xC4 in ours (per iwd2r.pdb) vs
0xCA/0xB6 in the exe (this listing: 0x540-0x476, 0x52C-0x476), and
CBaldurChitin m_cMessageHandler at 0x45C4 vs 0x4980.  Inputs are therefore
written at each side's own offsets (exe: src /* XXXX */ comments via
layout.exe_offsets_dir; ours: iwd2r.pdb via layout.our_offsets, pdb path
derived from the image under test), and the fake chitin pointer is placed
per side so the embedded handler lands on the same address C+0x4980 on both
images -- the AddMessage `this` arg then compares equal without masking any
function-level behavior (both sides compute handler = chitin + own offset;
only the constant differs, and it is setup, unrecorded).

Stubbed:
    operator new  bump_new (set-new-null switches it to a plain ret 0 ->
                  the NULL arm: both sides still call AddMessage(NULL, 0)
                  and return ACTION_DONE)
    AddMessage    stub, NOT inline_ok: its args are the observable -- the
                  handler `this` (blk+0x4980) and the message pointer, a
                  bump-heap block that normalizes to the same heap offset
                  on both sides (c448d50 precedent)

vptr_norm is on: the constructors store their own image's vtable pointer
at +0 of the fresh heap block -- per-image values, so the zap (extended to
heap allocations) compares "a vptr was stored at +0", not the address.
ours' out-of-line CMessage base ctor additionally zero-stores members and
restores the vptr (MSVC two-step construction), so the write SEQUENCE is
longer on ours; final state, calls and return still match -- expect
EQUAL(state), not EQUAL.

Returns 'u16' -- `SHORT FadeFromColor()` (src/CGameAIBase.h); the exe reads
its ACTION_DONE word at 0x8485C4 (.rdata = 0xFFFF), ours returns the
ACTION_DONE constant (-1); compared at 16 bits.
"""

import struct

CASE = {
    'name': 'CGameAIBase::FadeFromColor', 'short': 'CGameAIBase::FadeFromColor',
    'exe': 0x467900, 'ours': 'CGameAIBase::FadeFromColor',
    'convention': 'thiscall', 'this_class': 'CGameAIBase', 'this_size': 0x5A0,
    'members': ('m_id', 'm_curAction'), 'field_mapped': False,
    'extra': {'new_orig': 0x7FC95B,
              'new_ours': ('map', '??2@YAPAXI@Z'),
              'addmsg_orig': 0x4F7500,
              'addmsg_ours': ('map',
                              '?AddMessage@CMessageHandler@@QAEFPAVCMessage@@H@Z'),
              'chitin_orig': 0x8CF6DC,
              'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A')},
    'returns': 'u16',
    'vptr_norm': True,
}

_SUBS = {}          # side -> CAIAction sub-offsets, computed once per image


def _subs(side, pe):
    """Per-side offsets of the CAIAction fields this function touches, plus
    the CBaldurChitin m_cMessageHandler offset (layout reconciliation)."""
    if side not in _SUBS:
        from pathlib import Path
        import layout
        src = Path(__file__).resolve().parents[3] / 'src'
        if side == 'orig':
            exe = layout.exe_offsets_dir('CAIAction', src)
            handler = layout.exe_offsets_dir('CBaldurChitin', src)['m_cMessageHandler']
            _SUBS[side] = {'dest': exe['m_dest'], 'spec': exe['m_specificID'],
                           'handler': handler}
        else:
            pdb = Path(pe.path).with_suffix('.pdb')
            ours = {n: o for n, (o, _s) in layout.our_offsets(pdb, 'CAIAction').items()}
            chitin = layout.our_offsets(pdb, 'CBaldurChitin')
            _SUBS[side] = {'dest': ours['m_dest'], 'spec': ours['m_specificID'],
                           'handler': chitin['m_cMessageHandler'][0]}
    return _SUBS[side]


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [])
    sub = _subs(side, pe)
    # Fake chitin: exe inlines lea ecx,[chitin+0x4980]; ours'
    # GetMessageHandler() returns & m_cMessageHandler at its own (divergent)
    # offset.  Place the pointer per side so BOTH handlers land on the same
    # address; the target lives in the blk scratch area, which final_state
    # does not snapshot and the AddMessage stub never dereferences.
    chitin = BLK_LO + 0x2000 + (0x4980 - sub['handler'])
    assert BLK_LO <= chitin < BLK_LO + 0x8000, hex(chitin)
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))
    off = ctx['off'][side]
    m.set_this(off['m_id'], struct.pack('<I', inp['id']))
    base = off['m_curAction']                       # CAIAction m_curAction
    m.set_this(base + sub['dest'], struct.pack('<i', inp['x']))          # .m_dest.x
    m.set_this(base + sub['dest'] + 4, struct.pack('<i', inp['y']))      # .m_dest.y
    m.set_this(base + sub['spec'], struct.pack('<I', inp['spec']))       # .m_specificID
    m.add_stub({'name': 'operator new', 'kind': 'code',
                'addr': addrs['new_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0,
                'action': 'plain' if inp.get('new_null') else 'bump_new',
                'ret': 0, 'inline_ok': True})
    m.add_stub({'name': 'CMessageHandler::AddMessage', 'kind': 'code',
                'addr': addrs['addmsg_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'action': 'plain', 'ret': 0})
    return m


SETS = {
    'set1-fade': dict(x=0x12, y=0x34, spec=0x5678, id=0x1234),
    'set2-zero': dict(x=0, y=0, spec=0, id=0),
    'set3-ff': dict(x=0xFF, y=0xFF, spec=0xFFFFFFFF, id=0xFFFFFFFF),
    'set4-trunc': dict(x=0x100, y=0x1FF, spec=0x12345600, id=0x89ABCDEF),
    'set5-new-null': dict(x=1, y=2, spec=3, id=4, new_null=True),
}
