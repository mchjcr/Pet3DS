"""Audit imported sprites against the reachable states of the production motor."""
import json
from pathlib import Path
import subprocess
import tempfile

from build_assets import ROOT, ACTIONS
from build_home_support import Profile, STATES, SPRITES

HARNESS = r'''
#include "pets.h"
#include "catalogue.h"
#include <assert.h>
#include <stdio.h>
int main(void) {
    for (unsigned v = 0; v < VARIANT_COUNT; v++) {
        Pet pet = {.variant = v, .scale = 1, .automatic = 1, .tilt = 0};
        assert(petLoad(&pet));
        unsigned states = 0, actions = 0;
        for (unsigned frame = 0; frame < 12000; frame++) {
            motionStep(&pet.profile, pet.durations, &pet.motion, 0.1f, 400, 0);
            states |= 1u << pet.motion.state;
            actions |= 1u << pet.profile.sprite[pet.motion.state];
        }
        printf("%u %u %u\n", v, states, actions);
        animationFree(&pet.animation);
    }
    return 0;
}
'''


def main():
    variants = json.loads((ROOT / 'assets/catalogue.json').read_text())['variants']
    metadata = {(v['type'], v['color']): v for v in
                json.loads((ROOT / 'assets/native-catalogue.json').read_text())}
    with tempfile.TemporaryDirectory(prefix='pet3ds-animation-audit-') as directory:
        temp = Path(directory)
        (temp / 'romfs:').symlink_to(ROOT / 'romfs')
        source, binary = temp / 'audit.c', temp / 'audit'
        source.write_text(HARNESS)
        subprocess.run(['cc', '-std=c11', '-Wall', '-Wextra', '-Werror',
                        '-fsanitize=address,undefined', '-I', str(ROOT / 'include'),
                        str(source), str(ROOT / 'source/pets.c'), str(ROOT / 'source/behavior.c'), str(ROOT / 'source/storage.c'),
                        '-o', str(binary)], check=True)
        output = subprocess.check_output([str(binary)], cwd=temp, text=True)
    observed = {int(v): (int(states), int(actions)) for v, states, actions in
                (line.split() for line in output.splitlines())}
    rows = []
    for index, variant in enumerate(variants):
        available = sorted(a['name'] for a in variant['animations'])
        name = variant['type'] + '_' + variant['color']
        data = (ROOT / 'romfs/native' / (name + '.p3p')).read_bytes()
        profile = Profile.from_buffer_copy(data[8:240])
        meta = metadata[(variant['type'], variant['color'])]
        graph = meta['states']
        for state, choices in meta['source_states'].items():
            if 'climbWallLeft' in choices:
                assert graph[state] == choices, (name, state, 'Climb probability changed')
                i = STATES.index(state)
                assert [STATES[profile.next[i][n]] for n in range(profile.nextCount[i])] == choices
        reachable = {STATES[profile.initialState]}
        pending = list(reachable)
        while pending:
            state = pending.pop()
            for target in graph.get(state, []):
                if target not in reachable:
                    reachable.add(target)
                    pending.append(target)
        automatic = sorted({ACTIONS[profile.sprite[STATES.index(state)]] for state in reachable})
        states, actions = observed[index]
        actual = sorted(action for i, action in enumerate(ACTIONS) if actions & (1 << i))
        assert automatic == actual, (name, automatic, actual)
        if 'swipe' in available:
            assert 'swipe' in actual and states & (1 << STATES.index('swipe')), name
            assert graph.get('swipe'), name
        for state in ['climbWallLeft', 'wallHangLeft', 'wallDigLeft', 'wallNap', 'jumpDownLeft', 'land']:
            assert 'swipe' not in graph.get(state, []), (name, state)
        for state in reachable:
            sprite = SPRITES[STATES.index(state)]
            if sprite in available:
                assert ACTIONS[profile.sprite[STATES.index(state)]] == sprite, (name, state)
        for animation in variant['animations']:
            assert (ROOT / 'romfs/pets' / animation['file']).is_file()
            action = ACTIONS.index(animation['name'])
            assert profile.frames[action] == animation['frames']
        rows.append({'species': variant['type'], 'color': variant['color'], 'available': available,
                     'automatic': automatic, 'fixed_only': sorted(set(available) - set(automatic)),
                     'reachable_states': sorted(reachable),
                     'observed_states': [state for i, state in enumerate(STATES) if states & (1 << i)]})
    report = {'status': 'passed', 'species': len({v['type'] for v in variants}),
              'variants': len(variants), 'animations': sum(len(v['animations']) for v in variants),
              'simulation_seconds_per_variant': 1200,
              'conditions': 'Automatic mode with tilt disabled and no touch, ball, or friendship events',
              'variants_detail': rows}
    destination = ROOT / 'build/animation-audit/report.json'
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(report, indent=2) + '\n')
    for species in ['cat', 'dog', 'squirrel']:
        row = next(r for r in rows if r['species'] == species)
        print(species, 'automatic:', ', '.join(row['automatic']), 'fixed-only:', ', '.join(row['fixed_only']))
    print(f"Validated {report['species']} species, {report['variants']} variants, {report['animations']} animations")


if __name__ == '__main__':
    main()
