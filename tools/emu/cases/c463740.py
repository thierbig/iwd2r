"""0x463740 CGameAIBase::ClearActions(CGameObject* target) -> SHORT -- queue
a CMessageClearActions(this m_id -> m_sourceId, target id -> m_targetId).

exe (listing /tmp/task127/x463740.txt):
    0x463742 mov edi,[esp+0xc] the one stack arg (target); 0x463746 test +
    0x46374a jne; NULL arm 0x46374c-0x463754 returns word [0x8485CA]
    (ACTION_ERROR) with NO allocation.  Else 0x463757 push 0xC /
    0x463759 call 0x7FC95B operator new; 0x463761 test + 0x463763 je skips
    ONLY the ctor stores (new-NULL still falls through to AddMessage).
    Inline ctor: 0x463765 mov ecx,[edi+0x5c] (target->GetId() inlined,
    CGameObject::m_id /* 005C */), 0x463768 mov edx,[esi+0x5c] (this m_id),
    stores 0x46376b [msg+8]=this id / 0x46376e [msg+4]=target id --
    i.e. m_sourceId=caller(this m_id), m_targetId=target, exactly the
    CMessage(caller, target) field mapping (GetTarget/GetSource inline
    accessors, src/CMessage.h); 0x463771 [msg]=own vtable 0x848BCC.
    AddMessage(msg, FALSE) 0x46377b-0x463789: push FALSE, push msg, edx =
    [0x8CF6DC], lea ecx,[edx+0x4980] -- handler is an embedded member,
    GetMessageHandler() inlined; call 0x4F7500.  0x46378e mov ax,word
    [0x8485C4] == ACTION_DONE.

ours (src/CGameAIBase.cpp:4215-4225): `new CMessageClearActions(m_id,
target->GetId())` -- ctor out-of-line (src/CMessage.cpp:11623, empty body,
forwards to CMessage(caller, target) so caller=m_id lands in m_sourceId(+8)
and target=target->GetId() in m_targetId(+4), matching the exe's two stores
above); target->GetId() is the non-virtual accessor (src/CGameObject.h:83,
executes real and unwatched, reading target at its own m_id offset) and
GetMessageHandler() out-of-line (pure &m_cMessageHandler).  The SHORT
overload is resolved by mangled map name -- the other overload is the
virtual void ClearActions(BOOL) (src/CGameAIBase.h:62 vs :117).

Stubbed:
    operator new  bump_new (set-new-null switches it to a plain ret 0 ->
                  the NULL arm: both sides still call AddMessage(NULL, FALSE)
                  and return ACTION_DONE)
    AddMessage    stub, NOT inline_ok: its args are the observable -- the
                  handler `this` (blk+0x4980 after per-side placement) and
                  the message pointer, a bump-heap block that normalizes to
                  the same heap offset on both sides (c467970 precedent)

vptr_norm is on: the constructors store their own image's message vtable
(exe 0x848BCC) at msg+0; ours' out-of-line CMessage ctor is MSVC two-step
construction (zero-stores then vptr restore), so the write SEQUENCE is
longer on ours -- expect EQUAL(state), not EQUAL.

Returns 'u16' -- SHORT (src/CGameAIBase.h); exe reads its ACTION_DONE /
ACTION_ERROR words at 0x8485C4/0x8485CA (.rdata), ours returns the
constants; compared at 16 bits.
"""

import struct

CASE = {
    'name': 'CGameAIBase::ClearActions', 'short': 'CGameAIBase::ClearActions',
    'exe': 0x463740,
    'ours': ('map', '?ClearActions@CGameAIBase@@QAEFPAVCGameObject@@@Z'),
    'convention': 'thiscall', 'this_class': 'CGameAIBase', 'this_size': 0x5A0,
    'members': ('m_id',), 'field_mapped': False,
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

_SUBS = {}          # side -> {tid, handler}, computed once per image


def _subs(side, pe):
    """Per-side offsets: CGameObject::m_id (the target id source) and the
    CBaldurChitin m_cMessageHandler offset (layout reconciliation)."""
    if side not in _SUBS:
        from pathlib import Path
        import layout
        src = Path(__file__).resolve().parents[3] / 'src'
        if side == 'orig':
            _SUBS[side] = {
                'tid': layout.exe_offsets_dir('CGameObject', src)['m_id'],
                'handler': layout.exe_offsets_dir(
                    'CBaldurChitin', src)['m_cMessageHandler']}
        else:
            pdb = Path(pe.path).with_suffix('.pdb')
            _SUBS[side] = {
                'tid': layout.our_offsets(pdb, 'CGameObject')['m_id'][0],
                'handler': layout.our_offsets(
                    pdb, 'CBaldurChitin')['m_cMessageHandler'][0]}
    return _SUBS[side]


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    tgt_cell = blk_alloc(4)
    target = blk_alloc(0x40)               # fake CGameObject, only m_id read
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('target', tgt_cell, 4, 'val')])
    sub = _subs(side, pe)
    m.set_arg('target', 0,
              struct.pack('<I', target if inp['target'] else 0))
    m.uc.mem_write(target + sub['tid'], struct.pack('<I', inp['tid']))
    # Fake chitin: exe inlines lea ecx,[chitin+0x4980]; ours'
    # GetMessageHandler() returns & m_cMessageHandler at its own (divergent)
    # offset.  Place the pointer per side so BOTH handlers land on the same
    # address; the AddMessage `this` arg then compares equal without
    # masking any function-level behavior (c467970 precedent).
    chitin = BLK_LO + 0x2000 + (0x4980 - sub['handler'])
    assert BLK_LO <= chitin < BLK_LO + 0x8000, hex(chitin)
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))
    off = ctx['off'][side]
    m.set_this(off['m_id'], struct.pack('<I', inp['id']))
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
    's01-success': dict(target=1, tid=0x1234, id=0x5678),
    's02-zero-ids': dict(target=1, tid=0, id=0),
    's03-max-ids': dict(target=1, tid=0xFFFFFFFF, id=0xFFFFFFFF),
    's04-null-target': dict(target=0, tid=0xDEAD, id=0xBEEF),
    's05-new-null': dict(target=1, tid=2, id=3, new_null=True),
    's06-mixed-ids': dict(target=1, tid=0x89ABCDEF, id=0x10000),
}
