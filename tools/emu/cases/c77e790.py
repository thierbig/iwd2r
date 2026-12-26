"""0x77E790 CResWave::Demand -- top up the wave data: CRes::Demand for
the raw bytes, then (unless a good parse is already cached with more
than one demand outstanding) clear the four parsed fields and re-run
the magic-dispatched parser.

exe 0x77E790 (thiscall, `ret`).  Walk (listing-verified):
`call 0x77e390` 0x77e795 = CRes::Demand (SEH frame, cDimm call
0x783d00, CS lock -- stubbed watched, never driven here), NULL ->
`return edi` 0x77e79e/0x77e7fd; reparse gate 0x77e7a2-0x77e7b6:
m_pWaveData `[esi+0x60]` == 0 OR m_nDemandCount `[esi+0x40]` <= 1
(`cmp ...,ecx` ecx=1 0x77e7ae) OR m_bParsed `[esi+0x54]` == 0; the
not-taken arm (`jne 0x77e7fd`) returns pData unparsed.  Reparse
0x77e7b8-0x77e7c1 clears m_pWaveFormatEx `[esi+0x64]`, m_pWaveData
`[esi+0x60]`, m_nWaveNormalSize `[esi+0x58]`, m_nWaveCompressedSize
`[esi+0x5c]` -- ours zeroes the same four inside its out-of-line
CResWave::Parse (exe inlined Parse into Demand; ours' real Parse body
executes natively and reaches the same watched parse stubs).  Magic
`mov eax,[edi]` 0x77e7c4: 'WAVC' 0x43564157 0x77e7c6 ->
`mov [esi+0x50],ecx(1)` 0x77e7e5 (m_bCompressed) + `call 0x77e940`
0x77e7eb (ParseCompressedWave, case 0x77E940); 'RIFF' 0x46464952
0x77e7cd -> `mov [esi+0x50],ebx(0)` 0x77e7db + `call 0x77e8a0`
0x77e7de (ParseNormalWave); else `xor eax,eax` 0x77e7d4.  Result
`mov [esi+0x54],eax` 0x77e7f2 (m_bParsed); zero -> `return NULL`
0x77e7f7-0x77e7fc, else `return edi` 0x77e7fd.

Both parse callees are stubbed watched on both sides (their bodies are
their own rows: 0x77E940 case c77e940.py, 0x77E8A0 ours' ParseNormalWave
with the chunk-walk fix), so the fixture proves Demand's dispatch, gate
and m_bParsed plumbing, not the parsers.  CRes::Demand is stubbed
watched with a scripted pointer: its body (file I/O through the live
Chitin, ~350 bytes of SEH) is out of fixture reach; both sides get the
identical bump-block address so the compared arg/ret tokens match.

Sets: 'wavc-ok' (WAVC data, parse 1 -> m_bCompressed=1, m_bParsed=1,
return pData), 'riff-ok' (RIFF data, parse 1 -> m_bCompressed=0),
'junk-parse' (bad magic -> m_bParsed=0, return NULL, preseeded
m_bCompressed=1 must survive untouched), 'parse-fail-wavc' (WAVC, parse
0 -> NULL), 'cached' (m_pWaveData set + m_bParsed=1 + demands 2 ->
early return, no parse call, fields NOT cleared), 'demands-1-reparse'
(same cache state but demands 1 -> the `cmp [esi+0x40],1 / jle` arm
forces the reparse), 'demand-null' (CRes::Demand stub returns NULL ->
only call in the stream, immediate return 0).

Precedents: c77e940 (same class, buf ref-arg, bump-blk scripted stubs),
c77e710 (fake-chitin plant not needed here -- CRes::Demand is stubbed
before it can touch g_pChitin).
"""

import struct
from pathlib import Path

# Frozen exe-side addresses (listing-verified).  Ours resolves live
# through the build map by symbol.
EXE = {
    'cdemand': 0x77E390,  # CRes::Demand (stubbed watched)
    'pcw': 0x77E940,      # CResWave::ParseCompressedWave (case 0x77E940)
    'pnw': 0x77E8A0,      # CResWave::ParseNormalWave
}

OURS = {
    'cdemand': ('map', '?Demand@CRes@@QAEPAXXZ'),
    'pcw': ('map', '?ParseCompressedWave@CResWave@@QAEHPAX@Z'),
    'pnw': ('map', '?ParseNormalWave@CResWave@@QAEHPAX@Z'),
}

CASE = {
    'name': 'CResWave::Demand',
    'short': 'CResWave::Demand',
    'exe': 0x77E790,
    'ours': ('map', '?Demand@CResWave@@QAEPAXXZ'),
    'convention': 'thiscall',
    'this_class': 'CResWave',
    'this_size': 0x68,
    'members': ('m_bCompressed', 'm_bParsed', 'm_nWaveNormalSize',
                'm_nWaveCompressedSize', 'm_pWaveData', 'm_pWaveFormatEx'),
    'field_mapped': False,
    'extra': {**{k + '_orig': v for k, v in EXE.items()},
              **{k + '_ours': v for k, v in OURS.items()}},
    'returns': 'u32',
}


def _wavc(normal, compressed, offset, ch, bits, samples, payload=b''):
    return (b'WAVC' + b'V1.0'
            + struct.pack('<III', normal, compressed, offset)
            + struct.pack('<HHH', ch, bits, samples) + payload)


def _riff(payload=b'\xaa' * 4):
    body = b'WAVE' + b'fmt ' + struct.pack('<IHHIIHH', 16, 1, 2, 22050,
                                           88200, 4, 16) + b'data' \
        + struct.pack('<I', len(payload)) + payload
    return b'RIFF' + struct.pack('<I', len(body)) + body


SETS = {
    # WAVC data, parser claims success: m_bCompressed=1, m_bParsed=1.
    'wavc-ok': dict(data=_wavc(0x1000, 0x800, 18, 2, 16, 22050,
                               payload=b'\xaa' * 40),
                    parse_ret=1, demand_null=False, preseed=None),
    # RIFF data: m_bCompressed=0 arm.
    'riff-ok': dict(data=_riff(), parse_ret=1, demand_null=False,
                    preseed=None),
    # Bad magic: m_bParsed=0, return NULL; the preseeded m_bCompressed=1
    # must survive (neither side writes +0x50 on this arm).
    'junk-parse': dict(data=b'JUNK' + b'\0' * 32, parse_ret=1,
                       demand_null=False, preseed={'compressed': 1}),
    # WAVC but the parser fails: return NULL, m_bParsed=0.
    'parse-fail-wavc': dict(data=_wavc(1, 2, 0, 1, 8, 8000,
                                       payload=b'\0' * 8),
                            parse_ret=0, demand_null=False, preseed=None),
    # Good parse already cached and demands 2 > 1: early return, no
    # parse call, the four parsed fields keep their values.
    'cached': dict(data=_riff(), parse_ret=1, demand_null=False,
                   preseed={'cached': True}),
    # Same cache state but demands == 1: the `cmp [esi+0x40],1 / jle`
    # arm forces a full reparse (fields cleared, parser called).
    'demands-1-reparse': dict(data=_riff(), parse_ret=1, demand_null=False,
                              preseed={'cached': True, 'demands': 1}),
    # CRes::Demand yields nothing: return 0 without touching anything.
    'demand-null': dict(data=_riff(), parse_ret=1, demand_null=True,
                        preseed=None),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    suffix = '_orig' if side == 'orig' else '_ours'
    a = {k: addrs[k + suffix] for k in EXE}
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    buf = blk_alloc(len(inp['data']))
    m = Machine(side, pe, addrs[side], CASE['convention'], this, size,
                [('data', buf, len(inp['data']), 'ref')])
    m.set_arg('data', 0, inp['data'])

    # Live-check ours against the exe literals: m_bCompressed `[esi+0x50]`
    # 0x77e7e5, m_bParsed `[esi+0x54]` 0x77e7f2, m_nWaveNormalSize
    # `[esi+0x58]` 0x77e7be, m_nWaveCompressedSize `[esi+0x5c]` 0x77e7c1,
    # m_pWaveData `[esi+0x60]` 0x77e7a2, m_pWaveFormatEx `[esi+0x64]`
    # 0x77e7b8, m_nDemandCount `[esi+0x40]` 0x77e7ae.
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        cw = layout.our_offsets(pdb, 'CResWave')
        assert cw['m_bCompressed'][0] == 0x50, cw['m_bCompressed']
        assert cw['m_bParsed'][0] == 0x54, cw['m_bParsed']
        assert cw['m_nWaveNormalSize'][0] == 0x58, cw['m_nWaveNormalSize']
        assert cw['m_nWaveCompressedSize'][0] == 0x5C, cw['m_nWaveCompressedSize']
        assert cw['m_pWaveData'][0] == 0x60, cw['m_pWaveData']
        assert cw['m_pWaveFormatEx'][0] == 0x64, cw['m_pWaveFormatEx']
        cr = layout.our_offsets(pdb, 'CRes')
        assert cr['field_40'][0] == 0x40, cr['field_40']

    pre = inp['preseed'] or {}
    if 'cached' in pre:
        cacheblk = blk_alloc(8)
        m.uc.mem_write(cacheblk, b'\xcd' * 8)
        m.set_this(0x60, struct.pack('<I', cacheblk))  # m_pWaveData
        m.set_this(0x54, struct.pack('<I', 1))         # m_bParsed
        m.set_this(0x40, struct.pack('<I', pre.get('demands', 2)))
    if 'compressed' in pre:
        m.set_this(0x50, struct.pack('<I', pre['compressed']))

    # --- watched callees (the compared stream) --------------------------
    # CRes::Demand: scripted pointer (its body walks the live Chitin's
    # resource lists -- out of fixture reach; identical address both
    # sides keeps the ret token comparable).
    m.add_stub({'name': 'CRes::Demand', 'kind': 'code', 'addr': a['cdemand'],
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'default': {'ret': 0 if inp['demand_null'] else buf}})
    # The two parsers, per-set scripted result (their bodies are their
    # own rows).
    m.add_stub({'name': 'CResWave::ParseCompressedWave', 'kind': 'code',
                'addr': a['pcw'], 'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'default': {'ret': inp['parse_ret']}})
    m.add_stub({'name': 'CResWave::ParseNormalWave', 'kind': 'code',
                'addr': a['pnw'], 'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'default': {'ret': inp['parse_ret']}})
    return m
