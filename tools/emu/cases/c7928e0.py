"""emu case 0x7928E0 MainAIThread (the AI thread entry forwarder).

Pure one-call forward (survey-101b TRIVIAL row): the exe reads g_pChitin
(ds:0x8CF6D8), pushes its one void* argument, and tail-calls the virtual
slot [vtable+0x34] (listing: `mov ecx,[0x8cf6d8] / mov edx,[esp+4] /
push edx / mov eax,[ecx] / call [eax+0x34] / ret`, end 0x7928F1);
ours (?MainAIThread@@YAXPAX@Z, CChitin.obj) is the same shape.

Fixture: the fake CChitin record is planted in the bump heap at each
side's own g_pChitin global (exe literal 0x8CF6D8, ours the
map-resolved ?g_pChitin@@3PAVCChitin@@A) -- both the global store and
the record are HOST-side mem_write plants, so they never enter the
write log and never reach the compare; the record's [0] points at the
vtable laid out at record+4, whose slot +0x34 holds each side's REAL
CBaldurChitin::MainAIThread virtual (exe 0x4242B0, ours
?MainAIThread@CBaldurChitin@@UAEXPAX@Z).  That callee is the
never-terminating AI loop (exempt, evidence 4242B0.md), so it is
stubbed at its own address with the SAME name on both sides (thiscall
void(void*), ret 4 callee-clean) and the forwarded argument is what
the compare actually pins -- sets vary it.

ours-only mechanical glue, one-sided inline_ok: iwd2r added the AI
thread's id note before the loop runs (evidence 7928E0.md Notes: "the
wrapper notes the AI thread's id before it runs the loop, so
CChitin::ShutDown's wait ... can tell whether it runs on that thread").
That is ?GetCurrentThreadId@@YAIXZ (platform wrapper), std::
_Atomic_reinterpret_as<_Atomic_padded<unsigned int>,unsigned int>, and
std::_Atomic_address_as (the g_mainAIThreadId store) -- all stubbed
inline_ok; the store target is an image global, so nothing compared
changes either way.
"""

CASE = {
    'name': 'MainAIThread',
    'short': 'mait-forward',
    'exe': 0x7928E0,
    'ours': ('map', '?MainAIThread@@YAXPAX@Z'),
    'convention': 'cdecl',
    'this_class': None,
    'this_size': 8,
    'members': (),
    'field_mapped': False,
    'extra': {
        'g_pchitin': 0x8CF6D8,
        'g_pchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'mait': 0x4242B0,
        'mait_ours': ('map', '?MainAIThread@CBaldurChitin@@UAEXPAX@Z'),
        'tid': ('map', '?GetCurrentThreadId@@YAIXZ'),
        'interp': ('map', '??$_Atomic_reinterpret_as@HI@std@@YAHABI@Z'),
        'astore': ('map',
                   '??$_Atomic_address_as@HU?$_Atomic_padded@I@std@@@std@@'
                   'YAPCHAAU?$_Atomic_padded@I@0@@Z'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    anchor = blk_alloc(8)
    arg = blk_alloc(4)
    m = Machine(side, pe, addrs[side], CASE['convention'], anchor, 8,
                [('userInfo', arg, 4, 'val')])
    m.set_arg('userInfo', 0, struct.pack('<I', inp['arg']))

    gaddr = addrs['g_pchitin'] if side == 'orig' else addrs['g_pchitin_ours']
    mait = addrs['mait'] if side == 'orig' else addrs['mait_ours']
    # fake CChitin record in the bump heap (host-planted, so outside the
    # write log and invisible to the state compare, like the image):
    # [record] = vtable (= record+4), vtable slot +0x34 (record+0x38) =
    # the real virtual target; the global holds the record address.
    record = blk_alloc(0x40)
    m.uc.mem_write(record, struct.pack('<II', record + 4, 0))
    m.uc.mem_write(record + 0x38, struct.pack('<I', mait))
    m.uc.mem_write(gaddr, struct.pack('<I', record))

    # the AI loop itself: stubbed at its REAL address, same name both
    # sides; the forwarded argument is compared (arg_masks [0]: bitwise
    # mask of 0 zeroes the this record pointer -- every later entry keeps
    # full width -- so the void* arg compares raw).
    m.add_stub({'name': 'CChitin::MainAIThread', 'kind': 'code',
                'addr': mait, 'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [0]})

    if side != 'orig':
        # ours-only thread-id glue (docstring), one-sided inline_ok.
        # _Atomic_address_as returns its arg; the caller then `xchg
        # [eax], esi`-stores the noted id into g_mainAIThreadId (listings
        # 0x49EEAD..0x49EEB5).  That store is iwd2r's documented addition
        # (kept divergence), so the stub returns a scratch STACK slot
        # instead: the store lands in the dropped 'stack' region and the
        # write lists stay aligned (the exe forwarder makes no writes).
        # Plain-stub returns ride 'default': {'ret': v} -- a bare 'ret'
        # is ignored for action='plain' (machine.py _apply_stub else).
        from machine import STACK_LO
        m.add_stub({'name': 'GetCurrentThreadId', 'kind': 'code',
                    'addr': addrs['tid'], 'conv': 'cdecl', 'nargs': 0,
                    'pop': 0, 'default': {'ret': 0x1990}, 'inline_ok': True})
        m.add_stub({'name': 'std::_Atomic_reinterpret_as', 'kind': 'code',
                    'addr': addrs['interp'], 'conv': 'cdecl', 'nargs': 1,
                    'pop': 0, 'ret': 'arg0', 'inline_ok': True})
        m.add_stub({'name': 'std::_Atomic_address_as store', 'kind': 'code',
                    'addr': addrs['astore'], 'conv': 'cdecl', 'nargs': 1,
                    'pop': 0, 'default': {'ret': STACK_LO + 0x1000},
                    'inline_ok': True})
    return m


import struct

SETS = {
    'forward-zero': dict(arg=0x1234),
    'forward-other': dict(arg=0xBEEF0),
}
