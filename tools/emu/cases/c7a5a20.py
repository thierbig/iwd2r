"""Case 0x7A5A20 -- CNetwork::CloseSession(BOOLEAN bAIResponsible).

exe: bAIResponsible == 1 goes straight to OnCloseSession (0x7A5A60).  Any
other value first tells the engine (virtual slot +0x74 of g_pChitin,
OnMultiplayerSessionToClose, 0x7A5A33), sleeps SleepEx(1000, 0) and calls
OnCloseSession only when m_bConnectionEstablished is still 1 (0x7A5A43).

Every virtual slot of the engine object is a stub that records its offset, so
the slot is compared.  In `closed-meanwhile` the sleep clears the session flag,
which shows that the flag is read after it.
"""
import struct

import network_fixture

SLOTS = 0x100 // 4

CASE = {
    'name': 'CNetwork::CloseSession',
    'short': 'close now, or announce, wait a second and close if still open',
    'exe': 0x7A5A20,
    'ours': ('map', '?CloseSession@CNetwork@@QAEXE@Z'),
    'convention': 'thiscall',
    'this_class': 'CNetwork',
    'this_size': 0xF82,
    'members': ('m_bConnectionEstablished',),
    'field_mapped': False,
    'extra': {
        'chitin_orig': 0x8CF6D8, 'chitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'sleep_orig': 0x84733C, 'sleep_ours': ('map', '?SleepEx@@YAIIH@Z'),
        'onclose_orig': 0x7A5A60, 'onclose_ours': ('map', '?OnCloseSession@CNetwork@@QAEXXZ'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import STUB_PAGE

    m, lib = network_fixture.machine(side, pe, addrs, ctx, CASE,
                                     dict(m_bConnectionEstablished=inp['open']),
                                     [('bAIResponsible', 'val', inp['ai'])])
    chitin = lib.big_block(4)
    vtable = lib.big_block(4 * SLOTS)
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(chitin, struct.pack('<I', vtable))
    for i in range(SLOTS):
        at = STUB_PAGE + 0x800 + 4 * i
        m.uc.mem_write(vtable + 4 * i, struct.pack('<I', at))
        m.add_stub({'name': f'g_pChitin virtual +0x{4 * i:X}', 'kind': 'code', 'addr': at,
                    'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                    'action': lambda _m, a: (0, [a[0] == chitin])})

    flag = m.this_addr + ctx['off'][side]['m_bConnectionEstablished']

    def sleep(mach, a):
        if inp.get('drop'):
            mach.uc.mem_write(flag, b'\0')
        return 0, [a[0], a[1]]

    exe = side == 'orig'
    m.add_stub({'name': 'SleepEx', 'kind': 'iat' if exe else 'code', 'addr': addrs['sleep_' + side],
                'conv': 'stdcall' if exe else 'cdecl', 'nargs': 2, 'pop': 8 if exe else 0,
                'action': sleep})
    m.add_stub({'name': 'OnCloseSession', 'kind': 'code', 'addr': addrs['onclose_' + side],
                'conv': 'thiscall', 'nargs': 0, 'pop': 0})
    return m


SETS = {
    'ai': dict(ai=1, open=1),
    'ai-no-session': dict(ai=1, open=0),
    'player': dict(ai=0, open=1),
    'player-no-session': dict(ai=0, open=0),
    'player-session-2': dict(ai=0, open=2),
    'ai-2': dict(ai=2, open=1),
    'closed-meanwhile': dict(ai=0, open=1, drop=1),
}
