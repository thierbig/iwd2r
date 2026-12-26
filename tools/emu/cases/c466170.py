"""0x466170 CGameAIBase::TriggerActivation(CGameTrigger* target) -> SHORT.

Toggle a trigger's active flag and broadcast the new state: NULL target
-> word ds:0x8485ca (ACTION_ERROR, exe 0x466179), else
m_curAction.m_specificID (exe 0x46617b mov eax,[ebx+0x52c]) picks the
arm -- nonzero CLEARS bit 0x100 of target->m_dwFlags (exe 0x466187:
mov eax,[esi+0x5d6] / and eax,0xfffffeff), zero SETS it (or eax,0x100)
-- store back (exe 0x46619a), then new CMessageTriggerStatus (20 bytes,
exe 0x46619d push 0x14 / call 0x7fc95b) whose exe-inlined ctor writes
vtable 0x848c3c, +4 m_targetId = target->m_id ([esi+0x5c]), +8
m_sourceId = this->m_id ([ebx+0x5c]), +0xc m_dwFlags, +0x10
m_trapDetected (word [esi+0x614]) and +0x12 m_trapActivated (word
[esi+0x612]) -- exactly ours' CMessageTriggerStatus ctor order
(src/CMessage.cpp:22267, header offsets 000c/0010/0012) -- and
AddMessage(pMessage, FALSE) on the handler (exe 0x4661c7:
mov eax,[0x8cf6dc] / lea ecx,[eax+0x4980] / call 0x4f7500 =
CMessageHandler::AddMessage(CMessage*, BOOL), src/CMessage.cpp:10606),
return ACTION_DONE (word ds:0x8485c4, exe 0x4661d8).

Offsets are grounded in ours' headers as exe comments + static_asserts:
CGameTrigger m_dwFlags 0x5d6 / m_trapActivated 0x612 / m_trapDetected
0x614 (src/CGameTrigger.h 47-70), CBaldurChitin m_cMessageHandler 0x4980
(src/CBaldurChitin.h 193), CGameAIBase m_curAction 0x476 with
CAIAction::m_specificID inner 0xB6 (src/CAIAction.h pack(2) asserts) so
the totals agree at 0x52c on both sides.

Stub asymmetries the case absorbs:
- the exe INLINES GetMessageHandler (the 0x4661c0 lea) while ours calls
  the out-of-line CBaldurChitin::GetMessageHandler
  (src/CBaldurChitin.cpp:2580) -- ours-only inline_ok stub whose default
  ret aims at the exe-layout handler address chitin+0x4980, so the
  AddMessage receiver lane compares UNMASKED and proves the seam;
- the exe INLINES the CMessageTriggerStatus ctor (direct stores at
  0x4661a8-0x4661c5) while ours calls the real out-of-line ctor -- both
  write the same fields into the same operator-new block;
- target->GetId() (non-virtual, src/CGameObject.h:83): the exe reads
  [esi+0x5c] directly (0x4661ab) while ours may call it -- ours-only
  inline_ok stub returning the seeded target id;
- operator new runs through the bump_new model on BOTH sides (exe
  0x7fc95b, ours ??2@YAPAXI@Z), so the message block lands at one
  shared address, is zero-filled, and every ctor store is recorded and
  compared; the 0x14 size argument is compared unmasked, pinning
  sizeof(CMessageTriggerStatus) == 0x14 on both sides.

NOT driven: the exe's operator-new-failure path (NULL -> AddMessage
(NULL, FALSE), exe 0x4661e2 xor eax,eax) -- ours' operator new throws
instead of returning NULL (message_fixture.py precedent), so the set
cannot run on both machines; recorded here as a deliberate lane skip,
not a deviation of ours' code.

The flag toggle is the control-flow gate: input-driven (specificID
zero/nonzero), proven by sets 2-9 -- each side's store into the shared
target blob is write-recorded, so a wrong arm shows up as a DIFF on the
0x100 bit while every other bit must survive untouched.
"""

import struct

_CHITIN_HANDLER = 0x4980     # exe CBaldurChitin m_cMessageHandler, /* 4980 */

_GEO = {}                # side -> offset dict


def _geo(side, pe):
    """CGameObject m_id / CGameTrigger flag+trap offsets per side: exe
    from the src /* XXXX */ comments (vanilla literals, never rot); ours
    live from the build PDB so a main-side layout move fails loudly."""
    if side not in _GEO:
        from pathlib import Path
        import layout
        src = Path(__file__).resolve().parents[3] / 'src'
        if side == 'orig':
            _GEO[side] = {
                'mid': layout.exe_offsets_dir('CGameObject', src)['m_id'],
                'flags': layout.exe_offsets_dir(
                    'CGameTrigger', src)['m_dwFlags'],
                'tact': layout.exe_offsets_dir(
                    'CGameTrigger', src)['m_trapActivated'],
                'tdet': layout.exe_offsets_dir(
                    'CGameTrigger', src)['m_trapDetected'],
            }
        else:
            pdb = Path(pe.path).with_suffix('.pdb')
            _GEO[side] = {
                'mid': layout.our_offsets(pdb, 'CGameObject')['m_id'][0],
                'flags': layout.our_offsets(
                    pdb, 'CGameTrigger')['m_dwFlags'][0],
                'tact': layout.our_offsets(
                    pdb, 'CGameTrigger')['m_trapActivated'][0],
                'tdet': layout.our_offsets(
                    pdb, 'CGameTrigger')['m_trapDetected'][0],
            }
    return _GEO[side]


CASE = {
    'name': 'CGameAIBase::TriggerActivation',
    'short': 'AIBase::TriggerActivation',
    'exe': 0x466170,
    'ours': 'CGameAIBase::TriggerActivation',
    'convention': 'thiscall',
    'this_class': 'CGameAIBase',
    'this_size': 0x5A0,
    'members': ('m_curAction',),
    'field_mapped': True,
    'vptr_norm': True,      # ours' ctor vtable store vs exe's 0x848c3c
    'extra': {'chitin_orig': 0x8CF6DC,
              'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
              'opnew_orig': 0x7FC95B,
              'opnew_ours': ('map', '??2@YAPAXI@Z'),
              'addmsg_orig': 0x4F7500,
              'addmsg_ours': ('map',
                              '?AddMessage@CMessageHandler@@QAEFPAVCMessage@@H@Z'),
              'gmh_ours': ('map',
                           '?GetMessageHandler@CBaldurChitin@@QAEPAVCMessageHandler@@XZ'),
              'getid_ours': ('map', '?GetId@CGameObject@@QAEHXZ')},
    'returns': 'u16',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    off = ctx['off'][side]
    geo = _geo(side, pe)
    this = blk_alloc(CASE['this_size'])
    target = blk_alloc(0x800)
    chitin = blk_alloc(0x2000)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('target', target, 4, 'val')])
    m.set_arg('target', 0,
              struct.pack('<I', target if inp['target'] else 0))

    # this: m_id and m_curAction.m_specificID (exe 0x476+0xB6 = 0x52c,
    # ours the same total via its own live offsets)
    m.uc.mem_write(this + geo['mid'], struct.pack('<i', inp['this_id']))
    m.set_this(off['m_curAction'] + 0xB6,
               struct.pack('<I', inp['specificId'] & 0xFFFFFFFF))

    # target: ids + flags + trap words, seeded at each side's own offsets
    for key, val in (('flags', inp['flags']), ('tact', inp['trap_act']),
                     ('tdet', inp['trap_det'])):
        m.uc.mem_write(target + geo[key], struct.pack('<I', val)
                       if key == 'flags' else struct.pack('<H', val))
    m.uc.mem_write(target + geo['mid'], struct.pack('<i', inp['tgt_id']))

    # chitin: only deref is the handler seam (exe lea [eax+0x4980])
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))

    # operator new: bump_new model both sides -> one shared zero-filled
    # 0x14-byte message block; the size arg is compared unmasked.
    m.add_stub({'name': 'operator new', 'kind': 'code',
                'addr': addrs['opnew_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0, 'action': 'bump_new'})
    # CMessageHandler::AddMessage(CMessage*, BOOL): recorded, queue NOT
    # driven; receiver compared unmasked (chitin+0x4980 both sides).
    m.add_stub({'name': 'CMessageHandler::AddMessage', 'kind': 'code',
                'addr': addrs['addmsg_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'default': {'ret': 1}})
    if side == 'ours':
        # exe inlines the lea; ours calls the getter -- inline_ok keeps
        # the call list comparable and hands AddMessage the exe-layout
        # handler address so the receiver lane matches.
        m.add_stub({'name': 'CBaldurChitin::GetMessageHandler',
                    'kind': 'code', 'addr': addrs['gmh_ours'],
                    'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                    'inline_ok': True,
                    'default': {'ret': chitin + _CHITIN_HANDLER}})
        # exe reads target->m_id directly (0x4661ab mov ecx,[esi+0x5c]);
        # ours may call the out-of-line getter.
        m.add_stub({'name': 'CGameObject::GetId', 'kind': 'code',
                    'addr': addrs['getid_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': inp['tgt_id']}})
    return m


_SET = dict(target=True, this_id=0x30201, tgt_id=0x50403,
            specificId=7, flags=0x1, trap_act=0x1111, trap_det=0x2222)

SETS = {
    # 1. NULL target -> ACTION_ERROR, zero calls (no new, no AddMessage)
    's01-null-target': dict(_SET, target=False),
    # 2. specificID 0 -> SET arm: flags 0x1 gains 0x100 -> 0x101
    's02-setbit': dict(_SET, specificId=0, flags=0x1),
    # 3. specificID nonzero -> CLEAR arm: 0x1ff loses 0x100 -> 0xff
    's03-clearbit': dict(_SET, specificId=0x1234, flags=0x1ff),
    # 4. CLEAR arm on flags 0: stays 0 (and cannot invent bits)
    's04-clearbit-empty': dict(_SET, specificId=1, flags=0x0),
    # 5. SET arm is a no-op when bit 0x100 is already on; high bits keep
    's05-or-noop': dict(_SET, specificId=0, flags=0x80000100),
    # 6. CLEAR arm boundary: 0xffffff00 & ~0x100 = 0xfffffe00
    's06-and-keep-high': dict(_SET, specificId=0x80000000, flags=0xffffff00),
    # 7. message id lanes: +8 m_sourceId = this m_id, +4 m_targetId =
    #    target m_id (distinct values pin the field order)
    's07-message-ids': dict(_SET, this_id=0x11223344, tgt_id=0x55667788,
                            flags=0x2, specificId=3),
    # 8. trap word boundaries: 0xffff and 0x0000 both carried into the
    #    message (+0x12 m_trapActivated / +0x10 m_trapDetected)
    's08-trap-words-edge': dict(_SET, trap_act=0xffff, trap_det=0x0000,
                                flags=0x100, specificId=2),
    # 9. SET arm on all-ones flags: or is a no-op, message carries them
    's09-flags-all-ones': dict(_SET, specificId=0, flags=0xffffffff),
}
