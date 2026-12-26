"""0x420E60 CAITrigger::OfType(const CAITrigger&) -> BOOL
(ours ?OfType@CAITrigger@@QBEHABV1@@Z; thiscall ret 4 -- both sides).

exe (annotate.py /tmp/task203w86/420E60.txt): word compare of the
trigger ids ([ecx] vs [edx]) @0x420e67; then the specific ids: equal
@0x420e72 OR the OTHER trigger's id is 0 @0x420e76 passes; then
`CAIObjectType::OfType(this+6, other+6, FALSE, FALSE)` @0x420e83
(receiver this+6, 3 stack args) decides.  Ours src/CAITrigger.cpp:79
is the same expression (static_asserts pin m_triggerCause at +6 in
both images).

Fixture: this and the arg trigger, two 0x56 blocks, planted per side
through ctx['off'] (m_triggerID word +0, m_specificID dword +2);
everything else inert.  The one callee is stubbed COMPARED on both
sides (exe 0x40AFE0 direct, ours via map) with a per-set default ret
-- the 'cause-*' sets flip it to prove the fixture drives the result.

Sets: full match, cause stub FALSE (result flips to 0), id mismatch
(callee NOT called), specific mismatch with the other id nonzero
(callee NOT called), specific mismatch with the other id 0 (the
zero-id passthrough arm -- callee called).
"""
import struct

CASE = {
    'name': 'CAITrigger::OfType',
    'short': 'CAITrigger::OfType id/specific gate + cause OfType',
    'exe': 0x420E60,
    'ours': ('map', '?OfType@CAITrigger@@QBEHABV1@@Z'),
    'convention': 'thiscall',
    'this_class': 'CAITrigger',
    'this_size': 0x56,
    'members': (),
    'field_mapped': False,
    'vptr_norm': False,
    # BOOL is returned in AL on both sides; the exe's early-exit arm leaves
    # DEAD-STORE garbage in eax above al (`mov ax,[ecx]` @0x420e63 loads the
    # id, `xor al,al` @0x420e91 clears only the low byte -> eax=0x00004000 on
    # a FALSE return).  Ours returns a clean 0/1 eax (dead-store precedent,
    # task-175: ours never reproduces stale-register garbage), so the
    # compared width is the defined one, AL -- every arm still runs and the
    # stub-ret flip is still the deciding output.
    'returns': 'u8',
    'extra': {
        'oftype_orig': 0x40AFE0,     # exe CAIObjectType::OfType(const&,BOOL,BOOL)
        'oftype_ours': ('map', '?OfType@CAIObjectType@@QBEHABV1@HH@Z'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    trig = blk_alloc(CASE['this_size'])
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('trig', trig, CASE['this_size'], 'ref')])
    for blk, vals in ((this, inp['t']), (trig, inp['o'])):
        m.uc.mem_write(blk + ctx['off'][side]['m_triggerID'],
                       struct.pack('<h', vals['id']))
        m.uc.mem_write(blk + ctx['off'][side]['m_specificID'],
                       struct.pack('<i', vals['spec']))
    m.add_stub({'name': 'CAIObjectType::OfType', 'kind': 'code',
                'addr': addrs['oftype_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'default': {'ret': inp['cause_ret']}})
    return m


T = dict(id=0x4000, spec=5)

SETS = {
    # id + specific equal, cause says yes
    'all-match':   dict(t=T, o=dict(id=0x4000, spec=5), cause_ret=1),
    # stub ret FLIP: same inputs, cause says no -> result 0
    'cause-false': dict(t=T, o=dict(id=0x4000, spec=5), cause_ret=0),
    # id mismatch short-circuits (callee never called)
    'id-mismatch': dict(t=T, o=dict(id=0x4001, spec=5), cause_ret=1),
    # specific mismatch, other's id nonzero -> FALSE without the callee
    'spec-mismatch': dict(t=T, o=dict(id=0x4000, spec=6), cause_ret=1),
    # specific mismatch but the OTHER trigger's id is 0 -> passthrough arm
    'spec-zero':   dict(t=T, o=dict(id=0x4000, spec=0), cause_ret=1),
}
