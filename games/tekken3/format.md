# Tekken 3 (PlayStation, USA, SLUS-00402): where a fighter is

Read from a disc image, not converted yet. Worked out from the data itself; the outer frame of the model file agrees with the notes of the public project Tekken3Recompiled (`tools/MODEL_MAP.md`).

- Track 1 is raw (2352 bytes per sector, data from byte 24). The file system lists `SLUS_004.02` (the program) and `TEKKEN3.BNS` (the archive).
- **File table:** in the program at byte 0x14C28: pairs of (first sector, bytes), sector counted from the start of `TEKKEN3.BNS`. 255 pairs follow from there; more stand before it.
- **One costume = four files in a row:** model (`3DMK`), sounds (starts with `pBAV`), a 130 KB file (textures?), a 310 KB file (motions?). Files 66 to 69 and 70 to 73 come first, so probably Paul's two costumes; the red gi has to be recognised by its pictures.
- **Model file:** number of rows (27), one unknown number, `3DMK`, then rows of 56 bytes from byte 0x18. All offsets count from byte 8. Per row, 14 whole numbers:
  0 vertices (x, y, z, 0 as 16-bit numbers; millimetres), 1 second vertex block (hands only), 2 and 3 not worked out (normals?), 4 faces (not worked out: small counts, then bytes that look like picture coordinates and point numbers), 5 to 7 joint position relative to the parent, 8 parent (-1 = none), 12 = drawn.
- Row 1 chest, 3 hips, 5 to 7 and 8 to 10 legs, 11 to 14 and 15 to 18 arms, 19 head (20 a second head part in the other costume).

**Next steps:** read the faces; find the picture of file 68 (`TIM` blocks or raw 4/8-bit); then bind each part to one bone of today's Paul (rigid parts, no weights needed) and keep his moves.
