# Resample a 96 fps four_sim.py run into the reel timeline: real time (24 fps) until SLOW0, then SLOWX-times slow motion until SLOW1,
# then real time until END. Writes a json shake_render.py can play (+ 't' = sim time of each output frame, 'slow' flags).
# usage: python3 four_timeline.py IN.json OUT.json  (env SLOW0 SLOW1 SLOWX END)
import json, sys, os
E = os.environ.get; S = json.load(open(sys.argv[1])); SF = S['params']['SFPS']
S0, S1, X, END = float(E('SLOW0')), float(E('SLOW1')), int(E('SLOWX', 4)), float(E('END'))
idx = []; t = 0.; slow = []
while t < END - 1e-9:
    sl = S0 <= t < S1; idx.append(min(len(S['frames']) - 1, int(round(t * SF)))); slow.append(sl); t += (1 / 24) / (X if sl else 1)
O = dict(S); O['frames'] = [S['frames'][i] for i in idx]; O['table'] = [S['table'][i] for i in idx]; O['levels'] = [S['levels'][i] for i in idx]
O['t'] = [i / SF for i in idx]; O['slow'] = slow; json.dump(O, open(sys.argv[2], 'w')); print('frames', len(idx))
