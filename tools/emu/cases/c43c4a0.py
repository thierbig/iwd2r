"""Emu case 0x43C4A0 CBaldurMessage::HandleBlockingMessages.

Body (exe annotate / ours disasm): a pure dispatcher -- sets
m_bInHandleBlockingMessages (this+6 both sides: exe in_ECX+6 in the
evidence decompile; ours 0x676446 mov byte ptr [esi+6], 1), then runs
ten PollSpecificMessageType polls and for each nonzero result calls
the matching handler and deletes the returned buffer:

  poll(type, sub) @0x43c4c8 -> OnResourceDemanded      @0x43c4e0 (0x52,0x44)
  poll(0x4d,0x44) @0x43c50b -> OnSettingsFullDemanded  @0x43c51d
  poll(0x50,0x55) @0x43c549 -> OnUpdateDemandCharacterSlot @0x43c561
  poll(0x50,0x44) @0x43c58d -> OnDemandCharacterSlot   @0x43c5a5
  poll(0x49,0x52) @0x43c5d1 -> OnSwapItemRequest       @0x43c5e9
  poll(0x44,0x52) @0x43c615 -> OnDialogRequestToServer @0x43c62d
  poll(0x58,0x52) @0x43c659 -> OnLeaveAreaLuaRequestToServer @0x43c671
  poll(0x78,0x52) @0x43c69d -> OnLeaveAreaNameRequestToServer @0x43c6b5
  poll(0x4d,0x6e) @0x43c6e1 -> OnDemandSettingsNightmareMode @0x43c6f3
  poll(0x50,0x46) @0x43c71e -> OnDemandCharacterUpdate  @0x43c736 (0x43DC40)
  each nonzero: operator delete 0x7fc984; tail clears this+6, ret.

The exe evidence names OnDemandCharacterUpdate (0x43DC40) for the last
poll -- the historical wrong-handler bug is already fixed in ours
(src/CMessage.cpp calls OnDemandCharacterUpdate there too); the case
pins the call target by arguing it: every handler is a compared
both-side stub, so ours calling OnDemandSettingsNightmareMode in that
slot would leave the OnDemandCharacterUpdate stub uncalled and DIFF.

Fixture: PollSpecificMessageType is a both-side stub with a scripted
'rets' sequence -- [0]*10 with one PTR at index k per 'hit-k' set, so
every set still exercises all ten arg-compares (type/subtype
constants slots 0/1 unmasked; the &nMsgFrom/&dwSize slots masked 0 --
they are caller frame addresses, per-side different) and 'default'
writes fill both caller locals with the set's nMsgFrom/dwSize (stack
region: materializes for the handler push, dropped from the diff).
Each handler stub is a compared both-side stub (receiver + args
unmasked): receiver=this, arg0=nMsgFrom, arg1=PTR, arg2=dwSize as
pushed by each side.  operator delete is a compared both-side 'free'
stub (c4051f0 precedent): exe 0x7fc984, ours ??3@YAXPAX@Z (what the
`delete pData` ILT thunk 0x404b33 targets) -- proving ours frees the
same buffer.  No IAT seams: the body is pure dispatch.

Sets: 'none' (all polls dry) + 'hit-k' k=0..9 (poll k returns PTR;
nMsgFrom/dwSize vary per k so the value flow through the caller
locals is pinned per handler).  this+6 flag toggling is compared by
the write sequence (offset asserted live below).
"""

import struct
from pathlib import Path

HANDLERS3 = (  # (name, exe, ours map symbol): (int nMsgFrom, BYTE* pData, DWORD dwSize)
    'OnResourceDemanded',
    'OnUpdateDemandCharacterSlot',
    'OnDemandCharacterSlot',
    'OnSwapItemRequest',
    'OnDialogRequestToServer',
    'OnLeaveAreaLuaRequestToServer',
    'OnLeaveAreaNameRequestToServer',
    'OnDemandCharacterUpdate',
)
HANDLERS1 = (  # (int nMsgFrom)
    'OnSettingsFullDemanded',
    'OnDemandSettingsNightmareMode',
)

CASE = {
    'name': 'CBaldurMessage::HandleBlockingMessages',
    'short': 'HandleBlockingMessages',
    'exe': 0x43C4A0,
    'ours': ('map', '?HandleBlockingMessages@CBaldurMessage@@QAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CBaldurMessage',
    'this_size': 0xF8,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'extra': {
        'poll_orig': 0x43C390,
        'poll_ours': ('map', '?PollSpecificMessageType@CBaldurMessage@@QAEPAEEEAAHAAI@Z'),
        'del_orig': 0x7FC984,
        'del_ours': ('map', '??3@YAXPAX@Z'),
        **{h + '_orig': a for h, a in (
            ('OnResourceDemanded', 0x429A90),
            ('OnSettingsFullDemanded', 0x42B1F0),
            ('OnUpdateDemandCharacterSlot', 0x42E0C0),
            ('OnDemandCharacterSlot', 0x42F390),
            ('OnSwapItemRequest', 0x4319C0),
            ('OnDialogRequestToServer', 0x434110),
            ('OnLeaveAreaLuaRequestToServer', 0x437950),
            ('OnLeaveAreaNameRequestToServer', 0x438BF0),
            ('OnDemandSettingsNightmareMode', 0x43D810),
            ('OnDemandCharacterUpdate', 0x43DC40),
        )},
        **{h + '_ours': ('map', f'?{h}@CBaldurMessage@@QAE{"EHPAEI" if h in HANDLERS3 else "HH"}@Z')
           for h in HANDLERS3 + HANDLERS1},
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        bm = layout.our_offsets(pdb, 'CBaldurMessage')
        assert bm['m_bInHandleBlockingMessages'][0] == 6

    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    msgblk = blk_alloc(0x40)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])

    poll = addrs['poll_' + side]
    m.add_stub({
        'name': 'CBaldurMessage::PollSpecificMessageType', 'kind': 'code',
        'addr': poll, 'conv': 'thiscall', 'nargs': 5, 'pop': 16,
        # slots: 0=type, 1=subtype, 2=&nMsgFrom, 3=&dwSize (caller frame
        # addresses, per-side -> mask); type/subtype constants compared.
        'arg_masks': [None, None, None, 0, 0],
        'rets': [msgblk if i == inp['hit'] else 0 for i in range(10)],
        # every poll fills the caller locals (stack region: dropped from
        # the diff, materialized for the handler push)
        'default': {'writes': [(2, [inp['msgfrom']]), (3, [inp['dwsize']])]},
    })

    for h in HANDLERS3:
        m.add_stub({'name': 'CBaldurMessage::' + h, 'kind': 'code',
                    'addr': addrs[h + '_' + side], 'conv': 'thiscall',
                    'nargs': 4, 'pop': 12, 'arg_masks': [None] * 4,
                    'default': {'ret': 0}})
    for h in HANDLERS1:
        m.add_stub({'name': 'CBaldurMessage::' + h, 'kind': 'code',
                    'addr': addrs[h + '_' + side], 'conv': 'thiscall',
                    'nargs': 2, 'pop': 4, 'arg_masks': [None] * 2,
                    'default': {'ret': 0}})

    # compared both-side cleanup (c4051f0): arg = the polled buffer
    m.add_stub({'name': 'operator delete', 'kind': 'code',
                'addr': addrs['del_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0, 'action': 'free'})
    return m


BASE = dict(hit=-1, msgfrom=0x21, dwsize=0x40)

SETS = {'none': dict(BASE)}
SETS.update({f'hit-{k}': dict(BASE, hit=k, msgfrom=0x21 + k, dwsize=0x40 + k)
             for k in range(10)})
