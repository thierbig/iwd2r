"""0x453510 CMessage95::GetCommType() -> SHORT.

Three-instruction image getter (exe 0x453510..0x453514):
    mov ax, word ptr [0x84820A] ; ret
The image word is 2 (CMessage::BROADCAST); each side reads its own
image, so no fixture -- the comparison surface is the u16 return alone.
this is never touched; this_size is CMessage95's exe extent (0x14, see
c4f6b80), no members declared.

One set per message class whose vtable holds this body (slot 1), run through
both vtables (world.overrider): how a message is delivered is a property of the
class, and the delivery constant is all this body says.

CMessageUnsummon and CMessageRemoveSummonLink have this slot too; ours keeps the two
classes for the wire only and posts CMessage89 and CMessage96 instead (src/CMessage.h).
"""
import world

CASE = world.case(0x453510, 7, 'CMessage95', 'CMessage95::GetCommType', slot=0x4)

CLASSES = """
    CMessage95 CMessageFloatText CMessageVerbalConstant CMessageSetActive
    CMessageSetAreaExplored CMessageSetSequence CMessage92 CMessageToggleInterface
    CMessageUpdateReaction CMessageStartScroll CMessageSpawnPtActivate CMessageStaticStart
    CMessageSetProtagonist CMessageVisualEffect CMessageVisibilityMapMove CMessageDropPath
    CMessageSetPath CMessageChangeDirection CMessageClearGroupSlot CMessageSetAISpeed
    CMessageSetCurrentActionId CMessageSetDirection CMessageSetLastAttacker CMessage51
    CMessageSetTimeStop CMessageColorUpdate CMessageFireProjectile
""".split()

SETS = {cls: {'seed': 0, 'cls': cls} for cls in CLASSES}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
