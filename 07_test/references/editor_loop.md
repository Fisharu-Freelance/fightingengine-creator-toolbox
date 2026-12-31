# Editor loop

How to see a rebuilt project in the editor.

## Editor loop
Run the character's rebuild script (Paul: `rebuild_paul.py`) → editor **Ctrl+O** `Projects\Paul\character.fedef` again, even if it is open → wait for the switch → check
the Output tab. Don't save Paul in the editor after a rebuild, and don't use Apply Edits / Start Emulator to load one: they use the copy
already open. The emulator can't be stopped while the editor is open (Ctrl+F5 only shows its view); if a rebuild doesn't load, restart the
editor. Read from the editor's code; the reload itself is not confirmed by hand yet.
Opponent: **Emulator Settings > Match Setup… > 2P Opponent** → `Projects\TekkenDummy\character.fedef`.
