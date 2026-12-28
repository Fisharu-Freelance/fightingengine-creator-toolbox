# Fighter Maker: the game's rules, and how to build them

**[code]** = read in the program (address given), not yet watched in the running game. **[guess]** = fits, not proven. Open = unknown.

## 1. Health, damage, stun
- Health 200; damage 10 = 5% [code 80075e30, 80072b30]. The options can set another value.
- Damage is the number in the move record, the same for counter hits as far as read [code 8005f92c].
- **Juggle:** hits on an airborne victim do 100, 90, 70, 50, 50 ... % [code, table 800e5270].
- **Block stun** = 1.5 x damage in frames, rounded down [code 8005dcd0]. Jab: 15.
- **Hit stun** = 2 x damage in frames, for the standing reactions 4-15 [code 80060668]. Jab: 20. Staggers, falls and floats last as long as their motion.
- `on_block` and `on_hit` in moves.csv are **calculated** from this: jab +1 and +6. An error of one frame is possible.
- Counter hit = the victim is hit during an own move up to its last active frame; it uses other reactions [code 8005fc18].
- Health that comes back: none found.

## 2. Guard
- Standing guard stops high and mid, crouching guard stops low; high attacks miss a crouching fighter; mid hits it [code 8005dcd0].
- Chip damage: none seen in the guard branch [code, not every path read].
- Unguardable moves, guard breakers against standing or crouching guard: byte 0x53 [code; what exactly the victim does: open].
- Guard button or holding back, and whether fighters guard by themselves: open.
- "Guard impact" (high, mid, low) are the motions of a blocked hit, 14 frames [guess]; whether there is also a parry: open.

## 3. Throws
- Command M+R1, with directions for the strong ones. Six slots a fighter; Skullomania uses four.
- Two of the four have the same command, so one is probably the throw from behind [guess]. Range, start-up, escape: open.
- Missed throw: own motion, 45 frames.

## 4. Meters and forms
None found.

## 5. Movement, falling, stage
- 3D steps and dashes into the background and foreground, run, turn around, ground rolls. No plain jump in the basic motions; jumps are moves of the
  fighter (Skullo Jump, input f+L+R1).
- Getting up: 10 ways from the back and 10 from the belly: in place, rolls in 4 directions, the same with a turn. Inputs: open.
- Down motions are loops; how long one lies: open. Walls, ring out, rounds, clock: open.

## 6. Shared or own data
- Own files for each of the fighters: basic motions, strikes, throws, win and lose, computer behavior.
- Shared by all: reactions, getting up, sounds.
- The editor can put any motion on any body, because all have the same 15 bones. So the "library" is the sum of all fighters' files.
- Strings are links between moves: a follow-up names up to 3 moves it follows, the pose from which it starts and a time window for the input.

## 7. How to build each in FightingEngine
Nothing tried yet. Expected: high / mid / low guard, strings, float reactions and damage scaling are there or were built for Paul.
Needs thought: moves with the back to the opponent, moves while running, stun calculated from damage, background steps.

## 8. Order of work, and open points
1. Stance, walk, jab, Uppercut (float) through all steps first. 2. The string Skullo Combination 1-5. 3. Dives, slides, throws.
Check in the running game first: 60 frames a second, R1, guarding, throw range, back throws, ring out. List: `characters/skullomania/open_items.md`.
