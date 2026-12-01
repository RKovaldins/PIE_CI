# PIE direct-state render rule v0.1

## Rule

Rendered images are **direct system-state representations by default**.

Exact mechanics are described **inside the system**:
- source tool
- source grammar
- render spec
- receipt
- companion packet

not dumped as a wall of text into the image itself.

## Default

Default render mode:
- `direct_state_representation`

Meaning:
- the image is a direct face of current system state
- the companion packet says what question it answers, what state it came from, what mechanics generated it, and what would make it a wrong-face render

## Separate allowed face

Allowed but separate:
- `composite_explanatory_face`

Meaning:
- collage
- orientation aid
- explanation-heavy picture

This is allowed, but it must be typed separately and must not silently replace the direct-state artifact.

## Applies to

- CA renders
- hex/dec state projections
- doodle renders
- comparison screens
- any other system-generated visualization face

## Doodle clause

For doodles, exact mechanics are the doodle grammar.

So the image should be a readable direct face of the grammar state.
The explanation belongs in the system packet, not smeared across the drawing.

## Wrong-face conditions

A render is wrong-face if:
- it contains so much explanatory text that it stops being a direct state face
- a collage is presented as though it were the default direct-state output
- the generating mechanics exist only in narration and not in system files
- multiple states are mixed without a typed comparison rule

## Compression

Short version:
- direct render = state
- packet = mechanics
- collage = separate face
