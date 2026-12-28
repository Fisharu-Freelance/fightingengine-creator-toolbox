# KOF: Maximum Impact: knowledge

Problems met while reading this game, and the fix.

| Symptom | Cause | Fix |
|---|---|---|
| Hands and face float beside the body | every mesh has its own origin | use the matrix of each mesh: its bind matrix times the inverse of the bone |
| `_full` model has nameless bones and a strange root | that file stores no names | names from the costume's first model without the chest bones; hip from colour 1 |
| Animation jumps between keys | "previous key" is a byte offset, not a number of keys. Negative = first key | read it as bytes |
| Feet slide in moves that travel | the script's travel uses X for forward, and counts sideways opposite to the animation | `kofmi_clips.py` turns the side direction; feet move less than 1 cm per frame now |
| Clip slides although the hip already moves | hip height is in the animation, travel in the script | only forward and side go on `Root` |
| Rising Tackle looks upside down | it is: Terry spins on his head | nothing |
| Sounds are cut off after 0.25 s | one sound has several parts | read the part list of the pak |
| Chains lead to animations without an input | they exist only inside a chain | see `chains.csv` |
