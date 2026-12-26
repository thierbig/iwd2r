"""0x5195B0 CBlood::CBlood(pArea, nX, nY, nZ, nDirection, nType, nCharacterHeight).

VC6 ctor, thiscall, 7 stack args (28 bytes: ptr,4x int padded, short, short,
long), returns this in eax (mov eax,esi; ret 0x1C at 0x51967D).  Body:
CPtrList member ctors on the two particle lists, then the arg stores.

exe 0x5195B0 (plain SEH push -1/push 0x819356/fs:[0] at 0x5195B0-0x5195C5):
- 0x5195CD push 0xA; lea edi,[esi+4]; call 0x7FB239 (CPtrList::CPtrList(10),
  runs REAL -- trivial member ctor, no imports) then [edi]=0x84D618
  (CTypedPtrList<CPtrList,CParticle*> vtable) at 0x5195DA;
- 0x5195E0-0x5195F4 same for this+0x20 (m_lstSplashParticles);
- arg stores 0x5195FA-0x519621: [esp+0x1C..0x28] -> [esi]=pArea, +0x44/+0x48
  (m_pos CPoint at 0x44), +0x4C (m_posZ), [esp+0x34]->+0x74 m_nCharHeight
  (0x51961E), [esp+0x2C] word -> +0x6E m_nDirection (0x519621);
- 0x51962A word [esi+0x50]=0 (m_nTimeStamp); 0x519630-0x51963E the three
  colors 0x246D/0x2A9F/0xF32B4 -> +0x52/+0x56/+0x5A; 0x519645 word
  [0x85EB60] -> +0x70 m_particleType (static default), 0x519658 word
  [esp+0x30] -> +0x72 m_bloodType, 0x51965C byte [esi+0x78]=1
  (m_bLeavePool);
- 0x51965F call 0x519C40 (CalcBoundingRect, ecx=this), 0x519666 call
  0x51A500 (GenerateParticles, ecx=this) -- both big, stubbed void on both
  sides; not the subject of this row (their own rows/owners verify them).

ours ??0CBlood@@QAE@PAVCGameArea@@HHHFGH@Z (cookie SEH frame): identical
member stores in a different order -- the two CPtrList inits are INLINED
(0x494AD9-0x494B3B: head/tail/count/free/blocks zeroed, +0x1C/+0x38=0xA
blockSize, vtable 0xC4B62C at +4/+0x20), m_refPoint +0x3C/+0x40 and
m_rBounding +0x5E..+0x6A extra-zeroed (exe leaves them untouched; the
zero-filled this makes final state equal), same colors, particleType read
from its own static ?CONNECT@CParticle@@2GB (0xC639C8) via movzx,
epilogue restores fs:[0] and ret 0x1C at 0x494BEB.

Fixtures: this = kept 0x7C blk (zero-filled); seven 4-byte val arg cells;
word [0x85EB60] (exe) / word at ('map','?CONNECT@CParticle@@2GB') (ours)
both seeded with the set's ptype value; pArea parked as a fixed fixture
constant (only stored, never dereferenced -- both callees stubbed).

Stubs: CalcBoundingRect + GenerateParticles recorded both sides (thiscall
0 args, pop 0, default ret 0).  Everything else real.  vptr_norm=True: the
exe stores 0x84D618/0x84D618 and ours 0xC4B62C/0xC4B62C (both sides'
in-image vtables -> zapped) and the real exe CPtrList ctor may store its
own in-image vtable before the overwrite.

Expected verdict: EQUAL per set (same final this contents; return eax =
this blk address on both sides).  Driven: default spawn, gush-type with
nonzero ptype, zero-everything, negative coordinate + small char height,
max dir/type words, nonzero ptype=7.
"""

import struct

EXE_CBR = 0x519C40              # CBlood::CalcBoundingRect
EXE_GEN = 0x51A500              # CBlood::GenerateParticles
EXE_PTYPE = 0x85EB60            # exe static particle-type default
PARK = 0x10040000               # parked pArea value (fixture region)

CASE = {
    'name': 'CBlood::CBlood',
    'short': 'Blood ctor: list inits, member stores, particle-type default',
    'exe': 0x5195B0,
    'ours': ('map', '??0CBlood@@QAE@PAVCGameArea@@HHHFGH@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x7C,
    'members': (),
    'field_mapped': False,
    'strings': [],
    'vptr_norm': True,
    'returns': 'u32',
    'extra': {
        'cbr_orig': EXE_CBR,
        'cbr_ours': ('map', '?CalcBoundingRect@CBlood@@QAEXXZ'),
        'gen_orig': EXE_GEN,
        'gen_ours': ('map', '?GenerateParticles@CBlood@@QAEFXZ'),
        'ptype_orig': EXE_PTYPE,
        'ptype_ours': ('map', '?CONNECT@CParticle@@2GB'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x7C)
    cells = [blk_alloc(4) for _ in range(7)]
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x7C,
                [('pArea', cells[0], 4, 'val'), ('x', cells[1], 4, 'val'),
                 ('y', cells[2], 4, 'val'), ('z', cells[3], 4, 'val'),
                 ('dir', cells[4], 4, 'val'), ('btype', cells[5], 4, 'val'),
                 ('ch', cells[6], 4, 'val')])
    m.set_arg('pArea', 0, struct.pack('<I', PARK))
    for name, idx in (('x', 1), ('y', 2), ('z', 3)):
        m.set_arg(name, 0, struct.pack('<i', inp.get(name, 0)))
    m.set_arg('dir', 0, struct.pack('<I', inp.get('dir', 0)))
    m.set_arg('btype', 0, struct.pack('<I', inp.get('btype', 0)))
    m.set_arg('ch', 0, struct.pack('<I', inp.get('ch', 0)))

    def stub(name, addr, nargs, pop):
        m.add_stub({'name': name, 'addr': addr, 'conv': 'thiscall',
                    'nargs': nargs, 'pop': pop, 'default': {'ret': 0}})

    stub('CBlood::CalcBoundingRect', addrs['cbr_' + side], 0, 0)
    stub('CBlood::GenerateParticles', addrs['gen_' + side], 0, 0)
    m.uc.mem_write(addrs['ptype_' + side],
                   struct.pack('<H', inp.get('ptype', 0)))
    return m


SETS = {
    'default': dict(x=100, y=200, z=5, dir=4, btype=1, ch=64, ptype=0),
    'gush': dict(x=1, y=2, z=3, dir=8, btype=2, ch=32, ptype=3),
    'zero': {},
    'negative-x': dict(x=-5, y=-10, z=-1, dir=2, btype=4, ch=0x30, ptype=1),
    'max-words': dict(x=7, y=8, z=9, dir=0xFFFF, btype=0xFFFF, ch=0x7F,
                      ptype=7),
    'ptype7': dict(x=11, y=22, z=33, dir=1, btype=6, ch=0x50, ptype=7),
}
