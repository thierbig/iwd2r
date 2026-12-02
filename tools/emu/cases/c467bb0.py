"""0x467BB0 CGameAIBase::StaticStart(this, CGameObject* pTarget, BOOL bStart).

exe (annotate 0x467BB0):
    pTarget NULL (test esi,esi @0x467BB5) -> return word [0x8485CA]
    (= ACTION_ERROR, -2)
    virtual GetObjectType() (call [eax+4] @0x467BCB) vs byte [0x84C508]
    (= 0x30, TYPE_STATIC) -> mismatch returns ACTION_ERROR
    gate: cl = byte [esi+0xA2] (m_header.m_dwFlags, low byte only);
    ebx = [esp+0x14] (bStart, the SECOND stack arg); and ecx,8;
    cmp ebx,ecx @0x467BF1 -- the message is sent ONLY when
    bStart == (m_dwFlags & 8)  (bStart is compared as a full dword, so
    TRUE(1) never matches bit 8: the send arm is reachable only with
    bStart == 0 & bit clear, or bStart == 8 & bit set)
    new(0xE) via 0x7FC95B; NULL -> msg = NULL (xor eax,eax @0x467C1A),
    AddMessage still called; else inline ctor: [msg]=0x848D1C (vtable),
    msg+4 = [esi+0x5C] (pTarget->m_id), msg+8 = [edi+0x5C] (this->m_id),
    byte msg+0xC = bl (bStart's low byte -- can be 8, not just 0/1)
    AddMessage(msg, 0): ecx=[0x8CF6DC]+0x4980; call 0x4F7500
    return word [0x8485C4] (= ACTION_DONE, -1); ret 8 (two stack args)

ours (src/CGameAIBase.cpp) runs the same shape -- new CMessageStaticStart
(bStart, m_id, target->GetId()) -- with the ctor out-of-line and
GetMessageHandler() out-of-line; AddMessage is the only entry in the call
list (full rationale in c467880).

Layout reconciliation: fields written at each side's own offsets -- exe
CGameObject m_id 0x5C vs ours 0x64; flags dword = m_header (exe 0x6E /
ours 0x78) + m_dwFlags (0x34 both) = 0xA2 exe vs 0xAC ours; m_objectType
0x4 on both (exe: src /* XXXX */ comments via layout.exe_offsets_dir;
ours: iwd2r.pdb via layout.our_offsets, pdb path derived from the image
under test).  The exe compares the flags BYTE (& 8 of a byte equals & 8 of
the dword, so the byte read cannot diverge from our dword read -- pinned
by the flags-high set).  The fake chitin pointer is placed per side so
BOTH handlers land on C+0x4980 (same trick as c467880).

The virtual GetObjectType gate is faked with a synthetic vtable: the
target's vtable pointer aims at 16 slots all holding STUB_PAGE+0x800, a
code stub mapped on both sides (fires before fetch) that returns the set's
type byte -- slot-index divergence between the images cannot matter, and
the type byte is additionally stored at the target's m_objectType offset
in case ours devirtualized the call.  Target and vtable live in the blk
scratch area: written during setup via mem_write (never enters the write
log), read-only during the run, not snapshotted by final_state.

Stubbed:
    operator new  bump_new (new_null switches it to a plain ret 0 -> the
                  NULL arm: both sides still call AddMessage(NULL, 0) and
                  return ACTION_DONE)
    AddMessage    stub, NOT inline_ok: its args are the observable
    GetObjectType synthetic fake-vtable stub, inline_ok

Returns 'u16': the exe reads its return as a word out of .rdata (upper
EAX holds garbage), ours returns the constant; compared at 16 bits.

Message sets expect EQUAL(state) (ours' out-of-line CMessage base ctor
makes the write SEQUENCE longer; state/calls/return match).  No-message,
wrong-type and NULL-target sets expect plain EQUAL.
"""

import struct

CASE = {
    'name': 'CGameAIBase::StaticStart', 'short': 'CGameAIBase::StaticStart',
    'exe': 0x467BB0, 'ours': 'CGameAIBase::StaticStart',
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

_SUBS = {}      # side -> target/chitin offsets, computed once per image


def _subs(side, pe):
    """Per-side offsets of the target CGameObject/CGameStatic fields this
    function touches, plus the CBaldurChitin m_cMessageHandler offset
    (layout reconciliation)."""
    if side not in _SUBS:
        from pathlib import Path
        import layout
        src = Path(__file__).resolve().parents[3] / 'src'
        if side == 'orig':
            obj = layout.exe_offsets_dir('CGameObject', src)
            stat = layout.exe_offsets_dir('CGameStatic', src)['m_header']
            flags = layout.exe_offsets_dir(
                'CAreaFileStaticObject', src)['m_dwFlags']
            handler = layout.exe_offsets_dir(
                'CBaldurChitin', src)['m_cMessageHandler']
        else:
            pdb = Path(pe.path).with_suffix('.pdb')
            obj = {n: o for n, (o, _s)
                   in layout.our_offsets(pdb, 'CGameObject').items()}
            stat = layout.our_offsets(pdb, 'CGameStatic')['m_header'][0]
            flags = layout.our_offsets(
                pdb, 'CAreaFileStaticObject')['m_dwFlags'][0]
            handler = layout.our_offsets(
                pdb, 'CBaldurChitin')['m_cMessageHandler'][0]
        _SUBS[side] = {'tid': obj['m_id'], 'tobj': obj['m_objectType'],
                       'tflags': stat + flags,
                       'handler': handler}
    return _SUBS[side]


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    argtgt = blk_alloc(4)
    argb = blk_alloc(4)
    target = blk_alloc(0x100)
    vtbl = blk_alloc(0x40)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('target', argtgt, 4, 'val'), ('bstart', argb, 4, 'val')])
    sub = _subs(side, pe)
    # Fake vtable + target fields (blk scratch: setup writes are unlogged,
    # the run only reads them, final_state does not snapshot blk).
    for i in range(16):
        m.uc.mem_write(vtbl + 4 * i, struct.pack('<I', STUB_PAGE + 0x800))
    m.uc.mem_write(target, struct.pack('<I', vtbl))
    m.uc.mem_write(target + sub['tobj'], struct.pack('<B', inp['type']))
    m.uc.mem_write(target + sub['tid'], struct.pack('<I', inp['tid']))
    m.uc.mem_write(target + sub['tflags'], struct.pack('<I', inp['flags']))
    m.set_arg('target', 0,
              struct.pack('<I', 0 if inp.get('tgt_null') else target))
    m.set_arg('bstart', 0, struct.pack('<I', inp['bstart']))
    # Fake chitin so both handlers land on C+0x4980 (see docstring).
    chitin = BLK_LO + 0x2000 + (0x4980 - sub['handler'])
    assert BLK_LO <= chitin < BLK_LO + 0x8000, hex(chitin)
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))
    off = ctx['off'][side]
    m.set_this(off['m_id'], struct.pack('<I', inp['id']))
    m.add_stub({'name': 'GetObjectType (fake vtable)', 'kind': 'code',
                'addr': STUB_PAGE + 0x800, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'action': 'plain',
                'ret': inp['type'], 'inline_ok': True})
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
    'set1-send-false': dict(type=48, flags=0, bstart=0, tid=0x1111, id=0x2222),
    'set2-send-8': dict(type=48, flags=8, bstart=8, tid=0x3333, id=0x4444),
    'set3-null-target': dict(type=48, flags=0, bstart=0, tid=1, id=1,
                             tgt_null=True),
    'set4-wrongtype': dict(type=32, flags=0, bstart=0, tid=1, id=1),
    'set5-true-flags0': dict(type=48, flags=0, bstart=1, tid=1, id=1),
    'set6-true-flags8': dict(type=48, flags=8, bstart=1, tid=1, id=1),
    'set7-false-flags8': dict(type=48, flags=8, bstart=0, tid=1, id=1),
    'set8-false-flagsff': dict(type=48, flags=0xFFFFFFFF, bstart=0,
                               tid=1, id=1),
    'set9-new-null': dict(type=48, flags=0, bstart=0, tid=1, id=1,
                          new_null=True),
    'set10-type0': dict(type=0, flags=0, bstart=0, tid=1, id=1),
    'set11-flags-high': dict(type=48, flags=0x108, bstart=8, tid=1, id=1),
}
