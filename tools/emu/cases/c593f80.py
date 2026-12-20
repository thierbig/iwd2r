"""0x593F80 CButtonData::CButtonData() -- no-arg ctor, pack(2), sizeof 0x3C.

exe 0x593F80 (148 bytes, returns this in eax at 0x59400B):
- 0x593F89 call 0x78A960 (CResRef ctor: [ecx]=0/[ecx+4]=0, leaf) on m_icon
  +0; 0x593F8E-0x593F93 same on m_launcherIcon +0xC;
- the embedded CAbilityId at +0x1A is INLINED (same field set as ours'
  CAbilityId ctor 0x504630, same TU so VC6 auto-inlined): 0x593F98 CResRef
  ctor on m_abilityId.m_res (+0x1A+6=+0x20), 0x593FA2-0x593FB9 words
  +0x1A/+0x1C/+0x1E = -1 (m_itemType/m_itemNum/m_abilityNum);
- 0x593FBD call 0x78AD40 (CResRef::operator=(char const*) -- sret arg1,
  src arg2 = "" at 0x8C5CF8, 8-char uppercase-braces copy) on m_res, ecx
  = +0x20; 0x593FD0-0x593FE3 the remaining CAbilityId scalars: word +0x28
  = 0 (m_targetType), dwords +0x2A/+0x2E/+0x32 = -1 (field_10/14/18),
  bytes +0x36/+0x37 = 0 (m_nClass/field_1D), word +0x38 = 0 (field_1E);
- 0x593FE7 second operator=("") on m_launcherIcon (ecx = +0xC); 0x593FF4
  call 0x78AC30 (CResRef::operator=(const CResRef&) by value -- copies
  arg2->this and this->sret arg1) with this = m_icon, arg2 = the BY-VALUE
  RETURN slot of the previous operator= call: compiler chaining of
  `m_icon = ""` through the previous call's return (same field values);
- tail 0x593FF9-0x594007: m_launcherName +0x14 = -1, m_name +8 = -1,
  m_count +0x18 word = 0, m_bDisabled +0x3A = 0, m_bDisplayCount +0x3B = 1.

ours ??0CButtonData@@QAE@XZ (0x4970A0, cookie SEH frame): identical field
set reached through real sub-ctor CALLS instead of inline stores -- CResRef
ctor 0x40E435 on m_icon/m_launcherIcon, real call 0x420450 to ours'
CAbilityId ctor 0x497010 for the whole +0x1A block (VC6 inlined it; MSVC
keeps ours as a call -- compiler traffic, not a finding), operator=
0x407347 on m_launcherIcon then m_icon.  ours' source never names
m_abilityId; the implicit member construction supplies it, and the field
set matches exe's inlined block exactly.  The two operator= calls and the
store order differ from the exe (ours has no by-value-return chaining) --
store-order DIFFs fall to the state compare; every byte 0x00-0x3B is
written by both sides (pack(2) leaves no padding gaps).

Fixtures: this = 0x3C blk.  No args, no stubs -- every callee is a leaf
that touches only this-block + stack + in-image string constants
(exe "" at 0x8C5CF8, ours at 0xC494EB; the PE image is mapped).  The
'dirty' set fills the this block with 0xAA first: both sides must
overwrite EVERY byte, proving full initialization (the CBlood zero-this
precedent hides an uninit field only when the field's value is 0; -1
patterns here make the dirty run the stronger check).

Expected verdict: EQUAL or EQUAL(state) per set; return eax = this.
Driven: clean zeroed this, 0xAA-poisoned this.
"""

CASE = {
    'name': 'CButtonData::CButtonData',
    'short': 'ButtonData ctor: resref ctors, embedded CAbilityId, scalars',
    'exe': 0x593F80,
    'ours': ('map', '??0CButtonData@@QAE@XZ'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x3C,
    'members': (),
    'field_mapped': False,
    'strings': [],
    'returns': 'u32',
    'extra': {},
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x3C)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x3C, [])
    if inp.get('poison'):
        m.uc.mem_write(this, bytes([inp['poison']]) * 0x3C)
    return m


SETS = {
    'clean': {},
    'dirty': {'poison': 0xAA},
}
