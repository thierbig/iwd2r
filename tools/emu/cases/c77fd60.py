"""0x77FD60 CResCellHeader::Demand(): demands the data and parses it when it is not
parsed yet or this is the first demand; NULL when the parse did not take."""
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
    return g.start([], this=res)
