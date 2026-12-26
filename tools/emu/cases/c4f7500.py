"""0x4F7500 CMessageHandler::AddMessage(CMessage*, BOOL) -> SHORT
(ours ?AddMessage@CMessageHandler@@QAEFPAVCMessage@@H@Z,
src/CMessage.cpp:10566; thiscall ret 8, two stack args).

exe decode (0x4F7500-0x4F751F): `mov esi,[esp+8]` (message), `mov eax,
[esi]` (vptr), `mov ecx,esi; call [eax+4]` -- the message's VTABLE SLOT 1
GetCommType (0x4F750C) -- then rebuild the 3-arg call: push bForce,
push comm, `mov ecx,edi; call 0x4F7530` (0x4F7518), `ret 8`.  Ours is the
one-line delegation `AddMessage(message, bForcePassThrough,
message->GetCommType())` (src/CMessage.cpp:10568) -- same shape.

Fixture: the message is a 0xC block whose +0 VPTR IS PLANTED per side
with a real image vtable (pre-run mem_write, so it is not in the write
log and the vptr slot does not compare); the REAL GetCommType override
then runs on both sides through slot 1 (exe: AddAction vt 0x847B24 ->
0x40A0D0 `mov ax,[0x848208]` = 1 = SEND; SetVariable vt 0x84882C ->
0x43E170 `mov ax,[0x84820E]` = 4 = BROADCAST_FORCED; comm constants
1/4 == ours CMessage::SEND / CMessage::BROADCAST_FORCED,
src/CMessage.cpp:70-79).  Send / Broadcast / CPtrList::AddTail are
stubbed on both sides as in c4f7530 (distinct rets 0x1357 / 0x2468),
so each set pins a different dispatch path through the REAL 3-arg
callee: SEND -> Send sentinel; BROADCAST_FORCED forced -> AddTail + 1;
BROADCAST_FORCED unforced -> Broadcast(msg,1,1) sentinel (exe pushes
1,1 at 0x4F75C1-0x4F75C5).

Expected verdict: EQUAL(state) on all sets (this and the message block
untouched on both sides; only the return path differs per set).
"""

import struct

CASE = {
    'name': 'CMessageHandler::AddMessage(CMessage*,BOOL)',
    'short': 'AddMessage 2-arg: virtual GetCommType via planted real vptr, then real 3-arg callee',
    'exe': 0x4F7500,
    'ours': ('map', '?AddMessage@CMessageHandler@@QAEFPAVCMessage@@H@Z'),
    'convention': 'thiscall',
    'this_class': 'CMessageHandler',
    'this_size': 0x20,
    'members': (),
    'field_mapped': False,
    'vptr_norm': False,
    'returns': 'u16',
    'extra': {
        'send_orig': 0x4F7830,     # exe CMessageHandler::Send
        'send_ours': ('map', '?Send@CMessageHandler@@QAEFPAVCMessage@@@Z'),
        'bcast_orig': 0x4F7620,    # exe CMessageHandler::Broadcast
        'bcast_ours': ('map', '?Broadcast@CMessageHandler@@QAEFPAVCMessage@@EE@Z'),
        'addtail_orig': 0x7FBE4E,  # exe MFC import CPtrList::AddTail(void*)
        'addtail_ours': ('map', '?AddTail@CPtrList@@QAEPAU__POSITION@@PAX@Z'),
        'vt_aa_orig': 0x847B24,    # exe CMessageAddAction vtable (GetCommType -> SEND)
        'vt_aa_ours': ('map', '??_7CMessageAddAction@@6B@'),
        'vt_sv_orig': 0x84882C,    # exe CMessageSetVariable vtable (GetCommType -> BROADCAST_FORCED)
        'vt_sv_ours': ('map', '??_7CMessageSetVariable@@6B@'),
    },
}

SETS = {
    'send':             dict(vt='aa', bf=0),
    'forced-passthru':  dict(vt='sv', bf=1),
    'forced-broadcast': dict(vt='sv', bf=0),
}


def build(side, inp, pe, addrs, ctx):
    from machine import Machine, blk_alloc

    o = side == 'orig'
    this = blk_alloc(0x20)
    msg = blk_alloc(0xC)
    bfc = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x20,
                [('message', msg, 4, 'ref'),
                 ('bForce', bfc, 4, 'val')])
    # planted vptr: real image vtable, so the slot-1 GetCommType override
    # runs REAL on both sides (not in the write log -> slot not compared)
    m.uc.mem_write(msg, struct.pack('<I', addrs['vt_' + inp['vt'] + ('_orig' if o else '_ours')]))
    m.set_arg('bForce', 0, struct.pack('<I', inp['bf']))

    def stub(name, addr, nargs, pop, ret=0):
        m.add_stub({'name': name, 'kind': 'code', 'addr': addr,
                    'conv': 'thiscall', 'nargs': nargs, 'pop': pop,
                    'default': {'ret': ret}})
    stub('CMessageHandler::Send', addrs['send_ours' if not o else 'send_orig'], 1, 4, ret=0x1357)
    stub('CMessageHandler::Broadcast', addrs['bcast_ours' if not o else 'bcast_orig'], 3, 12, ret=0x2468)
    stub('CPtrList::AddTail', addrs['addtail_ours' if not o else 'addtail_orig'], 1, 4)
    return m
