# Animation coverage

The current catalogue contains 58 species, 132 variants and 870 animation
choices. The audit checks resource presence and frame counts against engine
profiles; the installer checks all fixed-mode selections. The table below
describes the original VS Code Pets species; see [additional characters](characters.md)
for the rest of the catalogue.

The production C engine ran for 20 virtual minutes per variant in automatic mode with tilt disabled. Observed animations match those reachable from each species' initial state.

The chase run and pose with a ball remain available as fixed animations. Ball throwing, ball physics, and interactive chasing were removed. Interaction between pets from the original extension is not yet implemented. Pet3DS adds spontaneous swipes to variants that have the animation. These can appear during idle periods or at the end of a walk, after which the pet resumes its sequence. Wall, climbing, dropping, and landing states retain their transitions.

Active tilt prioritizes running while the console remains outside the neutral zone. To see the full natural idle and movement sequence, level the console or turn Tilt off.

| Species | Automatic animations | Additional fixed-mode animations |
| --- | --- | --- |
| Bunny | Idle, Lie down, Stand, Swipe, Walk, Run | Chase, With ball |
| Cat | Drop down, Idle, Land, Swipe, Walk, Run, Climb, Wall hang | Chase, With ball |
| Chicken | Idle, Swipe, Walk, Run | Chase, With ball |
| Clippy | Idle, Swipe, Walk, Run | Chase, With ball |
| Cockatiel | Idle, Swipe, Walk, Run | Chase, With ball |
| Crab | Idle, Swipe, Walk, Run | Chase, With ball |
| Deno | Idle, Swipe, Walk, Run | Chase, With ball |
| Dog | Idle, Lie down, Swipe, Walk, Run | Chase, With ball |
| Finley | Idle, Swipe, Walk, Run | Chase, With ball |
| Fox | Idle, Lie down, Swipe, Walk, Run | Chase, With ball |
| Frog | Idle, Swipe, Walk, Run | Chase, With ball |
| Horse | Idle, Stand, Swipe, Walk, Run | Chase, With ball |
| Mod | Idle, Swipe, Walk, Run | Chase, With ball |
| Monkey | Idle, Swipe, Walk | Chase, With ball |
| Morph | Idle, Swipe, Walk, Run | Chase, With ball |
| Panda | Idle, Lie down, Swipe, Walk, Run | Chase, With ball |
| Raccoon | Idle, Lie down, Swipe, Walk, Run | Chase, With ball |
| Rat | Idle, Swipe, Walk, Run | Chase, With ball |
| Rocky | Idle, Swipe, Walk, Run | Chase |
| Rubber duck | Idle, Swipe, Walk, Run | Chase, With ball |
| Skeleton | Idle, Stand, Swipe, Walk | Chase, With ball |
| Snail | Idle, Swipe, Walk, Run | Chase, With ball |
| Snake | Idle, Swipe, Walk, Run | Chase, With ball |
| Squirrel | Drop down, Idle, Land, Stand, Swipe, Walk, Run, Climb, Wall dig, Wall hang, Wall nap | Chase, With ball |
| Totoro | Drop down, Idle, Land, Lie down, Swipe, Walk, Climb, Wall hang | Jump, Chase, With ball |
| Turtle | Idle, Lie down, Swipe, Walk, Run | Chase, With ball |
| Zappy | Idle, Swipe, Walk, Run | Chase, With ball |

In the app, open a pet's editor, select Fixed animation, and use the animation arrows to cycle through its resources. This mode repeats the selected animation. Available animations depend on the species and variant.

The detailed report for each variant is at `build/animation-audit/report.json`. Regenerate it with `.venv/bin/python tools/audit_animations.py`.
