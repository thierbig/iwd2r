"""0x77FD60 CResCellHeader::Demand(): demands the data and parses it when it is not
parsed yet or this is the first demand; NULL when the parse did not take."""
import struct

import gfx_model as gm

# Ours takes the resource lock around the parse and the clearing (a deliberate
# DEVIATION); the lock's own calls are stepped over and not recorded.
STUBS = dict(gm.LOCK_STUBS,
             Demand=(0x77E390, '?Demand@CRes@@QAEPAXXZ', 'thiscall', 0),
             Parse=(0x77FF50, '?Parse@CResCellHeader@@QAEHPAX@Z', 'thiscall', 1))
CASE = gm.case(0x77FD60, '?Demand@CResCellHeader@@QAEPAXXZ', 'CResCellHeader::Demand', 'u32', STUBS)
SETS = {f'parsed{p}-demands{d}-ok{ok}-data{data}': dict(p=p, d=d, ok=ok, data=data)
        for p in (0, 1) for d in (0, 1, 2) for ok in (0, 1) for data in (0, 1)}


def build(side, inp, pe, addrs, ctx):
    g = gm.Gfx(side, pe, addrs, ctx, stubs=STUBS)
    res = g.res('CResCellHeader', demands=inp['d'], m_bParsed=inp['p'])
    data = g.blob(b'data') if inp['data'] else 0

    def parse(this, p):
        g.put(this + g.off('CResCellHeader', 'm_bParsed'), inp['ok'].to_bytes(4, 'little'))
        return 1 - inp['ok'], ['data' if p == data and p else p]      # its result is not the test
    g.on('Demand', lambda this: (data, [this == res]))
    g.on('Parse', parse)
    crit = g.blob(b'', 0x20)
    g.poke(res + g.off('CRes', 'field_20'), 'I', crit)
    m = g.start([], this=res)
    # Ours locks the embedded CCriticalSection (deliberate DEVIATION,
    # src/CResCellHeader.cpp:29); the exe takes no lock here, so ours'
    # inlined CSingleLock::Lock dispatches through the crit's vtable
    # (mov eax,[ebx]; push -1; call dword ptr [eax+4] at ours 0x6f9bc8).
    # Plant a fake vtable with slots at BOTH layouts' positions (exe
    # +0x0C/+0x14, ours +0x04/+0x08) so the planted bytes match on both
    # sides; rec=False stubs, the calls leave no recorded trace.
    lock_at = g._model('CCriticalSection::Lock', 'thiscall', 1, lambda *_: 1, rec=False)
    unlock_at = g._model('CCriticalSection::Unlock', 'thiscall', 0, lambda *_: 1, rec=False)
    m.uc.mem_write(crit, struct.pack('<8I', 0, lock_at, unlock_at, 0, lock_at, unlock_at, 0, 0))
    return m
