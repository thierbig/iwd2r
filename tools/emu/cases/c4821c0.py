"""CASE 0x4821C0 CCreatureFile::~CCreatureFile (ours
??1CCreatureFile@@QAE@XZ, src/CCreatureFile.cpp:8; the empty `{}` body is
right: the derived dtor folds with the CResHelper<CResCRE,1009> template
dtor on BOTH compilers -- exe 0x4821C0 has VC6's inlined template teardown,
ours 0x4a7c10 has the identical body via COMDAT fold ??1?$CResHelper
(MSVC /Ob2+ICF), same guard / same three calls / same 0x542 cDimm offset).

exe body 0x4821C0-0x48220B vs ours 0x4a7c10-0x4a7c90:
  if (pRes /* [this+4] */ != NULL)
    if (cResRef /* [this+8] 8 bytes */ != "")        <- exe op!= 0x78ab40
                                                       (8-byte case-insensitive
                                                       loop, ret 4, returns 1 on
                                                       UNEQUAL / 0 on equal;
                                                       ours ??9CResRef@@QBEHPBD@Z
                                                       0x6f0f50 via ILT 0x40a420,
                                                       "" literal ours 0xc494eb
                                                       vs exe empty-CResRef
                                                       global 0x8c5cf8)
      if (bLoading /* [this+0] */)
        pRes->CancelRequest()                        <- exe 0x77e370 (CRes::
          thunk: g_pChitin->cDimm.<0x782550>(pRes); bare ret)
                                                       ours ?CancelRequest@CRes@
                                                       @QAEHXZ 0x6e9df0 via ILT
                                                       0x41dafc
        bLoading = 0
      g_pChitin->cDimm.ReleaseResObject(pRes)        <- exe 0x787ce0
                                                       ours ?ReleaseResObject@
                                                       CDimm@@QAEXPAVCRes@@@Z
                                                       0x4b9550 via ILT 0x40e70f
  pRes = 0
  ret  (thiscall, no stack args both sides)

Fixture: this = the 0x10-byte CResHelper subobject (bLoading +0, pRes +4,
cResRef +8, identical layout both sides -- the template's pack(2) moves
nothing); g_pChitin planted (exe [0x8cf6d8] / ours ('map',?g_pChitin@@3P
AVCChitin@@A)) so the compared ReleaseResObject this arrives as
chitin+0x542 on BOTH sides, pinning the cDimm offset.  pRes is planted as a
constant nobody dereferences (the dtor only forwards it; all three callees
are stubbed -- the real CancelRequest/ReleaseResObject bodies would walk
CDimm's key table, which is not planted).

Compared stub pairs at real per-side addresses (same name both sides):
- 'ne'     CResRef::operator!=      exe 0x78ab40    ours 0x6f0f50
           thiscall 1 arg pop 4; arg0 = &this->cResRef compared, arg1 =
           pushed "" literal (exe 0x8c5cf8 / ours 0xc494eb) masked; ret
           scripted per set and DRIVES the release arm.
- 'crq'    CRes::CancelRequest      exe 0x77e370    ours 0x6e9df0
           thiscall 0 args pop 0; arg0 (ecx) = pRes compared.
- 'rrel'   CDimm::ReleaseResObject  exe 0x787ce0    ours 0x4b9550
           thiscall 1 arg pop 4; arg0 (ecx) = chitin+0x542 compared, arg1 =
           pRes compared.

Ours carries a security-cookie + SEH frame (fs:[0] push/pop, cookie
[0xeb3640]) the exe lacks -- frame traffic, invisible to the compare; the
state compare sees [this+0]=0 (bLoading arm only) and [this+4]=0 always.

Sets: dt-none (pRes=0 -> straight tail, no calls) / dt-empty (cResRef equal
to "" -> ne rets 0 -> no release despite bLoading=1) / dt-loading (full
teardown: CancelRequest + [this]=0 + ReleaseResObject) / dt-idle (bLoading=
0 -> ReleaseResObject only, no [this] store).
"""
import struct

CASE = {
    'name': 'CCreatureFile::~CCreatureFile',
    'short': 'CCFDtor',
    'exe': 0x4821C0,
    'ours': ('map', '??1CCreatureFile@@QAE@XZ'),
    'convention': 'thiscall',
    'this_class': 'CCreatureFile',
    'this_size': 0x10,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'image': [],
    'extra': {
        'ne': 0x78AB40,
        'ne_ours': ('map', '??9CResRef@@QBEHPBD@Z'),
        'crq': 0x77E370,
        'crq_ours': ('map', '?CancelRequest@CRes@@QAEHXZ'),
        'rrel': 0x787CE0,
        'rrel_ours': ('map', '?ReleaseResObject@CDimm@@QAEXPAVCRes@@@Z'),
        'chitin': 0x8CF6D8,
        'chitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
    },
}

PRES = 0x1F800000

W = dict(pres=PRES, loading=1, ref=b'CHR1000\x00', neq=1)
SETS = {
    'dt-none': dict(W, pres=0),
    'dt-empty': dict(W, ref=bytes(8), neq=0),
    'dt-loading': dict(W),
    'dt-idle': dict(W, loading=0),
}


def build(side, inp, pe, addrs, ctx):
    from machine import Machine, blk_alloc

    pack = struct.pack
    a = lambda n: addrs[n if side == 'orig' else n + '_ours']

    this = blk_alloc(0x10)
    chitin = blk_alloc(0x800)
    m = Machine(side, pe, addrs['orig' if side == 'orig' else 'ours'],
                'thiscall', this, 0x10, [])
    m.uc.mem_write(a('chitin'), pack('<I', chitin))
    m.uc.mem_write(this + 0, pack('<I', inp['loading']))
    m.uc.mem_write(this + 4, pack('<I', inp['pres']))
    m.uc.mem_write(this + 8, inp['ref'][:8].ljust(8, b'\x00'))

    for spec in (
        {'name': 'ne', 'addr': a('ne'), 'conv': 'thiscall', 'nargs': 1,
         'pop': 4, 'arg_masks': [0, 0], 'rets': [inp['neq']]},
        {'name': 'crq', 'addr': a('crq'), 'conv': 'thiscall', 'nargs': 0,
         'pop': 0, 'arg_masks': [0], 'default': {'ret': 0}},
        {'name': 'rrel', 'addr': a('rrel'), 'conv': 'thiscall', 'nargs': 1,
         'pop': 4, 'arg_masks': [0, 0], 'default': {'ret': 0}},
    ):
        m.add_stub(spec)

    return m
