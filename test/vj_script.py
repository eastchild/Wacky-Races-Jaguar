"""vj_script.py OUT.json ["btn+btn:frames,..."] [champ|tt|endur]: Neuro recipe (test/vj_neuro.py) from a cold boot through
the GB menus to the first race of the ARCADE FUN challenge (Arkansas): 700 frames (boot logos), then A
x 8 every 154 frames (intro skip, language, ARCADE, racer, challenge, course card; the last presses
fall in the countdown, harmless). The countdown starts ~frame 1550, the race ~1800. Then the extra
steps (default "b:4000": B held; an empty button list = wait). Prints the frame where they begin.
champ: the first CHAMPIONSHIP race instead (title Down x2; A x3: racer, card), Arkansas too.
tt: TIME TRIAL (title Down x3; A x4: racer, course, card).
endur: the first ENDURANCE race (title Down; A x3: racer, card)."""
import json, sys

steps = []


def add(buttons, n):
    while n > 0:
        steps.append({'buttons': buttons, 'frames': min(n, 90)})
        n -= 90


add([], 700)
if sys.argv[3:] == ['endur']:  # intro skip, language, Down, ENDURANCE, racer, course card
    for b, n in (('a', 150), ('a', 150), ('down', 40), ('a', 200), ('a', 250), ('a', 150)):
        add([b], 4)
        add([], n)
elif sys.argv[3:] == ['tt']:  # intro skip, language, Down x3, TIME TRIAL, racer, course, card
    for b, n in (('a', 150), ('a', 150), ('down', 40), ('down', 40), ('down', 40), ('a', 200), ('a', 250), ('a', 250), ('a', 150)):
        add([b], 4)
        add([], n)
elif sys.argv[3:] == ['champ']:  # intro skip, language, Down x2, CHAMPIONSHIP, racer, course card
    for b, n in (('a', 150), ('a', 150), ('down', 40), ('down', 40), ('a', 200), ('a', 250), ('a', 150)):
        add([b], 4)
        add([], n)
else:
    for _ in range(8):
        add(['a'], 4)
        add([], 150)
start = sum(s['frames'] for s in steps)
for k in (sys.argv[2] if len(sys.argv) > 2 else 'b:4000').split(','):
    b, n = k.split(':')
    add([x for x in b.split('+') if x], int(n))
json.dump([['button_sequence', {'steps': steps[i:i + 20]}] for i in range(0, len(steps), 20)], open(sys.argv[1], 'w'))
print(start)
