"""0x4F7530 CMessageHandler::AddMessage(CMessage*, BOOL, SHORT) -> SHORT
(ours ?AddMessage@CMessageHandler@@QAEFPAVCMessage@@HF@Z,
src/CMessage.cpp:10572; thiscall ret 0xc, three stack args).

exe decode (0x4F7530-0x4F75FB): `movsx eax, word [esp+0xc]` (comm read at
SHORT width, 0x4F7530), `dec eax; cmp eax,4; ja default` + jump table
0x4F7600 (arms 1..5).  Arm 1 SEND: `call 0x4F7830` Send, tail `ret 0xc`
(0x4F7546-0x4F7550).  Arms 2..5 (0x4F7551-0x4F75F6): bForcePassThrough
BYTE-compared `cmp byte [esp+8],1` (0x4F7553/0x4F757C/0x4F75A5/0x4F75CE);
pass -> AddTail(msg) via 0x7FBE4E (receiver ECX = this, m_messageList at
+0) and `mov ax,1`; else Broadcast(msg, bSelf, bIgnore) via 0x4F7620 with
pairs (1,0)/(0,0)/(1,1)/(0,1) for comm 2/3/4/5.  Default: `or ax,0xffff`
(0x4F75F7) = SHORT -1.  All of that matches our switch arm for arm
(src/CMessage.cpp:10574-10597), including case 2 (BROADCAST): the exe
`break`s out of the switch to the shared pass-through tail, ours folds it
into the case -- same two exits.

Fixture doctrine (c404090/c403fb0): Send / Broadcast / CPtrList::AddTail
are out-of-scope contracts stubbed on BOTH sides under paired names
(exe Send 0x4F7830 / Broadcast 0x4F7620; the MFC import thunk 0x7FBE4E
has no real body in the exe, ours' CPtrList::AddTail lives in
mfc_list.obj/MSVCRT).  Send and Broadcast return distinct sentinels
(0x1357 / 0x2468) so each set's return path is identified by value; the
AddTail arm is identified by the constant 1 the exe and ours both return
after it (mov ax,1) -- a set routed to the wrong stub fails calls_eq.

Width note: the exe byte-tests bForcePassThrough; ours tests the BOOL
dword.  VC6's dead-high-word caller garbage applies only to sub-dword
DECLARED params (the comm SHORT below does get the high-garbage probe),
so a 0x100-force set would compare an input no real caller can produce;
both sides agree on every 0/1 value and the width is not probed.

Expected verdict: EQUAL(state) on all sets (this untouched via the
AddTail stub; only call logs and the SHORT return differ per arm).
"""

import struct

CASE = {
    'name': 'CMessageHandler::AddMessage(CMessage*,BOOL,SHORT)',
    'short': 'AddMessage 3-arg: comm switch, Send/Broadcast/AddTail stubbed with distinct rets',
    'exe': 0x4F7530,
    'ours': ('map', '?AddMessage@CMessageHandler@@QAEFPAVCMessage@@HF@Z'),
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
    },
}

SETS = {
    'send':           dict(comm=1, bf=0),
    'send-bf1':       dict(comm=1, bf=1),
    'send-comm-high': dict(comm=0xABCD0001, bf=0),
    'bc-passthru':    dict(comm=2, bf=1),
    'bc-broadcast':   dict(comm=2, bf=0),
    'bco-passthru':   dict(comm=3, bf=1),
    'bco-broadcast':  dict(comm=3, bf=0),
    'bfo-passthru':   dict(comm=4, bf=1),
    'bfo-broadcast':  dict(comm=4, bf=0),
    'bfco-passthru':  dict(comm=5, bf=1),
    'bfco-broadcast': dict(comm=5, bf=0),
    'default-zero':   dict(comm=0, bf=0),
    'default-9':      dict(comm=9, bf=1),
    'default-neg1':   dict(comm=0xFFFF, bf=0),
}


def build(side, inp, pe, addrs, ctx):
    from machine import Machine, blk_alloc

    a = lambda n: addrs[n + ('_orig' if side == 'orig' else '_ours')]
    this = blk_alloc(0x20)
    msg = blk_alloc(0xC)
    bfc = blk_alloc(4)
    cmc = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x20,
                [('message', msg, 4, 'val'),
                 ('bForce', bfc, 4, 'val'),
                 ('comm', cmc, 4, 'val')])
    m.set_arg('bForce', 0, struct.pack('<I', inp['bf']))
    m.set_arg('comm', 0, struct.pack('<I', inp['comm']))

    def stub(name, addr, nargs, pop, ret=0):
        m.add_stub({'name': name, 'kind': 'code', 'addr': addr,
                    'conv': 'thiscall', 'nargs': nargs, 'pop': pop,
                    'default': {'ret': ret}})
    stub('CMessageHandler::Send', a('send'), 1, 4, ret=0x1357)
    stub('CMessageHandler::Broadcast', a('bcast'), 3, 12, ret=0x2468)
    stub('CPtrList::AddTail', a('addtail'), 1, 4)
    return m
