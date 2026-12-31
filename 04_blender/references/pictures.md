# Pictures

How to get pictures of moves, menus and stages without the editor.

## Pictures without the editor
The match player photographs itself; its window stays hidden while it does (`fightingengine_sokol.exe --assets PACK --roster PACK/roster.json --gpu-skin
--screenpack PACK/Screenpacks/Default --render-size 960x540 --capture-frame out.bmp` plus one of these):
- `--capture-after-frame N`: a menu picture. `--ui-key confirm --ui-steps 1` first presses keys in the menu.
- `--capture-match-frame N`: frame N of the fight. A fight has to be started first: send the keys to the program's own (hidden) window.
- Easiest for one move: in a copy of the exported pack add an event `when match.frame == 30`, `goto` the move, to `Characters/Player/internal/rules/03-actor_callbacks.ferules` (slot 9). Attack keys sent to the window did not arrive.
Loading takes up to 40 s. Set `ready_frames` and `intro_frames` in the pack's roster.json to 1, or the first seconds are the intro.
