"""0x4679E0 CGameAIBase::SpawnPtActivate(this, CGameObject* pTarget).

exe (annotate 0x4679E0):
    pTarget NULL (test esi,esi @0x4679E5) -> return word [0x8485CA]
    (= ACTION_ERROR, -2)
    virtual GetObjectType() (call [eax+4] @0x4679FB) vs byte [0x84C506]
    (= 0x20, TYPE_SPAWNING) -> mismatch returns ACTION_ERROR
    gate: cmp word [esi+0xF4],0 @0x467A11 -- m_spawningObject.m_activated;
    the message is sent ONLY when it equals 0
    new(0xE) via 0x7FC95B; NULL -> msg = NULL (xor eax,eax @0x467A41) and
    AddMessage is still called; else inline ctor: [msg]=0x848CE4 (vtable),
    msg+4 = [esi+0x5C] (pTarget->m_id), msg+8 = [edi+0x5C] (this->m_id),
    byte msg+0xC = 1 (bActivate TRUE)
    AddMessage(msg, 0): ecx=[0x8CF6DC]+0x4980; call 0x4F7500
    return word [0x8485C4] (= ACTION_DONE, -1)

ours (src/CGameAIBase.cpp) runs the same shape with the message ctor
out-of-line (CMessage.cpp) and GetMessageHandler() out-of-line
(CBaldurChitin.cpp); both execute real and unwatched, so AddMessage is the
only entry in the call list (full rationale in c467880).

Layout reconciliation (field_map rule, applied to setup constants): the
target's fields sit at different offsets per side -- exe CGameObject m_id
0x5C vs ours 0x64; gate word = m_spawningObject (exe 0x6E / ours 0x78) +
m_activated (0x86 both) = 0xF4 exe vs 0xFE ours; m_objectType 0x4 on both.
Inputs are written at each side's own offsets (exe: src /* XXXX */ comments
via layout.exe_offsets_dir; ours: iwd2r.pdb via layout.our_offsets, pdb
path derived from the image under test), and the fake chitin pointer is
placed per side so BOTH handlers land on C+0x4980 -- the AddMessage `this`
arg then compares equal without masking any function-level behavior (same
trick as c467880).

The virtual GetObjectType gate is faked with a synthetic vtable: the
target's vtable pointer aims at 16 slots all holding STUB_PAGE+0x800, a
code stub mapped on both sides (fires before fetch) that returns the set's
type byte -- any slot-index divergence between the images cannot matter,
and the type byte is additionally stored at the target's m_objectType
offset in case ours devirtualized the call.  Target and vtable live in the
blk scratch area: written during setup via mem_write (never enters the
write log), read-only during the run, and not snapshotted by final_state.

Stubbed:
    operator new  bump_new (new_null switches it to a plain ret 0 -> the
                  NULL arm: both sides still call AddMessage(NULL, 0) and
                  return ACTION_DONE)
    AddMessage    stub, NOT inline_ok: its args are the observable -- the
                  handler `this` (blk+0x4980) and the message pointer, a
                  bump-heap block that normalizes to the same heap offset
                  (c448d50 precedent)
    GetObjectType synthetic fake-vtable stub, inline_ok

Returns 'u16': the exe reads its return as a word out of .rdata (upper
EAX holds garbage), ours returns the constant; compared at 16 bits.

Message sets expect EQUAL(state): ours' out-of-line CMessage base ctor
zero-stores members and restores the vptr (MSVC two-step construction), so
the write SEQUENCE is longer on ours; state, calls and return still match.
No-message, wrong-type and NULL-target sets expect plain EQUAL.
"""

import struct

CASE = {
    'name': 'CGameAIBase::SpawnPtActivate', 'short': 'CGameAIBase::SpawnPtActivate',
    'exe': 0x4679E0, 'ours': 'CGameAIBase::SpawnPtActivate',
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
    """Per-side offsets of the target CGameObject/CGameSpawning fields this
    function touches, plus the CBaldurChitin m_cMessageHandler offset
    (layout reconciliation)."""
    if side not in _SUBS:
        from pathlib import Path
        import layout
        src = Path(__file__).resolve().parents[3] / 'src'
        if side == 'orig':
            obj = layout.exe_offsets_dir('CGameObject', src)
            spawn = layout.exe_offsets_dir(
                'CGameSpawning', src)['m_spawningObject']
            act = layout.exe_offsets_dir(
                'CAreaFileRandomMonsterSpawningPoint', src)['m_activated']
            handler = layout.exe_offsets_dir(
                'CBaldurChitin', src)['m_cMessageHandler']
        else:
            pdb = Path(pe.path).with_suffix('.pdb')
            obj = {n: o for n, (o, _s)
                   in layout.our_offsets(pdb, 'CGameObject').items()}
            spawn = layout.our_offsets(
                pdb, 'CGameSpawning')['m_spawningObject'][0]
            act = layout.our_offsets(
                pdb, 'CAreaFileRandomMonsterSpawningPoint')['m_activated'][0]
            handler = layout.our_offsets(
                pdb, 'CBaldurChitin')['m_cMessageHandler'][0]
        _SUBS[side] = {'tid': obj['m_id'], 'tobj': obj['m_objectType'],
                       'tact': spawn + act,
                       'handler': handler}
    return _SUBS[side]


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    argslot = blk_alloc(4)
    target = blk_alloc(0x100)
    vtbl = blk_alloc(0x40)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('target', argslot, 4, 'val')])
    sub = _subs(side, pe)
    # Fake vtable + target fields (blk scratch: setup writes are unlogged,
    # the run only reads them, final_state does not snapshot blk).
    for i in range(16):
        m.uc.mem_write(vtbl + 4 * i, struct.pack('<I', STUB_PAGE + 0x800))
    m.uc.mem_write(target, struct.pack('<I', vtbl))
    m.uc.mem_write(target + sub['tobj'], struct.pack('<B', inp['type']))
    m.uc.mem_write(target + sub['tid'], struct.pack('<I', inp['tid']))
    m.uc.mem_write(target + sub['tact'], struct.pack('<H', inp['act']))
    m.set_arg('target', 0,
              struct.pack('<I', 0 if inp.get('tgt_null') else target))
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
    'set1-send': dict(type=32, act=0, tid=0x1111, id=0x2222),
    'set2-null-target': dict(type=32, act=0, tid=1, id=1, tgt_null=True),
    'set3-wrongtype': dict(type=49, act=0, tid=1, id=1),
    'set4-type0': dict(type=0, act=0, tid=1, id=1),
    'set5-typeff': dict(type=0xFF, act=0, tid=1, id=1),
    'set6-act1-skip': dict(type=32, act=1, tid=1, id=1),
    'set7-actffff-skip': dict(type=32, act=0xFFFF, tid=1, id=1),
    'set8-new-null': dict(type=32, act=0, tid=1, id=1, new_null=True),
    'set9-ids-edge': dict(type=32, act=0, tid=0xFFFFFFFF, id=0),
}
