"""Solve the flight deck's landmarks in space from the points clicked on photographs (#76).

Run it with Blender's Python, which has numpy (no Blender needed):

    /Applications/Blender.app/Contents/Resources/5.3/python/bin/python3.13 blender/reference/solve_canopy.py

It reads canopy-points.json (the clicks, made with scripts/landmarks/) and the photos' sizes from
canopy-photos.json, and writes canopy-fit.json: every landmark's place in the airframe's frame
(x to starboard, y forward, z up, metres), every photo's camera, and how far each click is from
where the solution puts it.

The method is bundle adjustment. Each photo has a pinhole camera with its own place, direction and
focal length. The aircraft is taken to be symmetrical: a landmark clicked on the port side and on
the starboard side is one point and its mirror image, and the centreline's landmarks have x = 0.
That makes a port photo and a starboard photo a stereo pair. The photographs cannot give the size,
the level or where the origin is: those come from the published span and length and the cabin
windows' line (known()).
"""

import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))

# A rough place for every landmark, starboard side, from the model as it is: only to start from.
GUESS = {
    'ws_foot': (0, 3.42, 2.50), 'ws_head': (0, 3.38, 2.93),
    'ws_lo': (0.74, 2.50, 2.49), 'ws_hi': (0.74, 2.48, 2.72),
    'ws_tip_lo': (0.84, 2.46, 2.49), 'ws_tip_hi': (0.84, 2.44, 2.72),
    'sf_lo_f': (0.76, 2.44, 2.31), 'sf_hi_f': (0.74, 2.44, 2.71),
    'sf_lo_a': (0.80, 2.17, 2.31), 'sf_hi_a': (0.78, 2.17, 2.71),
    'sa_lo_f': (0.80, 2.13, 2.31), 'sa_hi_f': (0.78, 2.13, 2.71),
    'sa_lo_k': (0.80, 1.95, 2.28), 'sa_lo_a': (0.81, 1.60, 2.28), 'sa_hi_a': (0.80, 1.60, 2.55),
    'rf_fo': (0.60, 3.10, 2.88), 'rf_fi': (0.20, 3.15, 3.00),
    'rf_ai': (0.20, 2.40, 3.04), 'rf_ao': (0.62, 2.40, 2.86),
    'roof_wing': (0.70, 2.10, 2.85),
    'ring_top': (0, 4.00, 2.45), 'ring_bottom': (0, 4.00, 1.45), 'ring_side': (0.50, 4.00, 1.95),
    'cap': (0.50, 3.80, 2.30), 'badge': (0.78, 2.90, 2.00), 'panel_top': (0.72, 3.20, 2.30),
    'belly_front': (0.50, 3.50, 1.55),
    'hub': (0, 4.90, 1.95), 'eng_hub': (3.10, 3.00, 2.10), 'wheel': (3.22, 1.95, 0.46),
    'cw_fu': (0.81, 1.30, 2.50), 'cw_fl': (0.81, 1.30, 2.10),
    'wing_tip': (11.28, 0.9, 3.4), 'wing_le_root': (0.8, 2.1, 3.2), 'wing_te_root': (0.8, -1.9, 3.1),
    'cwl_la': (0.8, -1.7, 2.1), 'cwl_ua': (0.8, -1.7, 2.5), 'stab_tip': (2.9, -9.0, 2.95),
    'fin_top': (0, -9.8, 4.6), 'rudder_te': (0, -10.3, 3.8), 'rudder_foot': (0, -10.2, 2.9),
    'tailwheel': (0, -9.5, 0.2), 'wheel_ground': (3.22, 1.95, 0.0),
}
# The photographs alone leave the size, the level and the position open, and with every lens's
# focal length unknown they leave the aircraft free to stretch along the fuselage. They are fixed
# by the 4-AT-E's published span and length (NC8407 is a 4-AT-E), by taking the cabin windows'
# sills and heads to be level from the first window to the last, and by putting the nose
# propeller's hub where the model has it.
HALF_SPAN = 22.56 / 2  # 74 ft
LENGTH = 15.19  # 49 ft 10 in, from the nose propeller's hub to the rudder's trailing edge
HUB = (0, 4.90, 1.95)
MODEL = {'eng_hub': (3.10, 3.00, 2.10), 'wheel': (3.22, 1.95, 0.46)}  # for comparison only


def known(p):
    """The residuals of what is known about the aircraft, for the points p."""
    at = lambda n: p[NAMES.index(n)]  # noqa: E731
    return np.array([
        (at('hub')[1] - HUB[1]) / 0.005, (at('hub')[2] - HUB[2]) / 0.005,
        (at('wing_tip')[0] - HALF_SPAN) / 0.03,
        (at('hub')[1] - at('rudder_te')[1] - LENGTH) / 0.05,
        (at('cw_fl')[2] - at('cwl_la')[2]) / 0.02, (at('cw_fu')[2] - at('cwl_ua')[2]) / 0.02,
    ])


OUTLIER = 2.0  # a click further than this from the solution, as a percentage of the width, is left out
CENTRE = {'ws_foot', 'ws_head', 'ring_top', 'ring_bottom', 'hub', 'fin_top', 'rudder_te', 'rudder_foot', 'tailwheel'}
NAMES = sorted(GUESS)


def rodrigues(r):
    """The rotation matrix of the axis-angle vector r."""
    angle = np.linalg.norm(r)
    if angle < 1e-12:
        return np.eye(3)
    k = r / angle
    K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
    return np.eye(3) + math.sin(angle) * K + (1 - math.cos(angle)) * K @ K


def to_axis_angle(R):
    angle = math.acos(max(-1.0, min(1.0, (np.trace(R) - 1) / 2)))
    if angle < 1e-9:
        return np.zeros(3)
    axis = np.array([R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1]]) / (2 * math.sin(angle))
    return axis * angle


def look_at(eye, target, up=(0, 0, 1)):
    """World-to-camera rotation for a camera at eye looking at target: x right, y down, z ahead."""
    z = np.asarray(target, float) - eye
    z /= np.linalg.norm(z)
    x = np.cross(z, up)
    x /= np.linalg.norm(x)
    return np.stack([x, np.cross(z, x), z])


def project(cam, X, size):
    """Pixels of the points X (n, 3) in the camera cam = (rx, ry, rz, cx, cy, cz, log f): f is the
    focal length as a share of the picture's width."""
    R = rodrigues(cam[:3])
    p = (X - cam[3:6]) @ R.T
    z = np.where(np.abs(p[:, 2]) < 1e-6, 1e-6, p[:, 2])
    f = math.exp(min(max(cam[6], -2.5), 3.5)) * size[0]
    return np.stack([size[0] / 2 + f * p[:, 0] / z, size[1] / 2 + f * p[:, 1] / z], axis=1), p[:, 2]


def world(points, key):
    """A landmark's place from the starboard half's array: key is 'S.name', 'P.name' or 'name'."""
    side, _, name = key.rpartition('.')
    p = points[NAMES.index(name)].copy()
    if name in CENTRE:
        p[0] = 0.0
    elif side == 'P':
        p[0] = -p[0]
    return p


def levenberg(residual, x, rounds=60):
    """Minimise |residual(x)|^2 by Levenberg-Marquardt with a numerical Jacobian."""
    lam = 1e-3
    r = residual(x)
    cost = r @ r
    for _ in range(rounds):
        J = np.empty((r.size, x.size))
        for i in range(x.size):
            h = 1e-6 * max(1.0, abs(x[i]))
            step = x.copy()
            step[i] += h
            J[:, i] = (residual(step) - r) / h
        A, g = J.T @ J, J.T @ r
        improved = False
        for _ in range(12):
            try:
                dx = np.linalg.solve(A + lam * np.diag(np.diag(A) + 1e-9), -g)
            except np.linalg.LinAlgError:
                lam *= 10
                continue
            r2 = residual(x + dx)
            if r2 @ r2 < cost:
                x, r, improved = x + dx, r2, True
                gain = cost - r2 @ r2
                cost = r2 @ r2
                lam = max(lam / 5, 1e-9)
                break
            lam *= 5
        if not improved or gain < 1e-10 * cost:
            break
    return x, cost


def soften(r, scale):
    """Huber's weighting, so one bad click does not drag the solution: r in units of scale."""
    a = np.abs(r) / scale
    return np.where(a <= 1, r / scale, np.sign(r) * np.sqrt(np.maximum(2 * a - 1, 1)))


def main():
    clicks = json.load(open(os.path.join(HERE, 'canopy-points.json')))['photos']
    photos = json.load(open(os.path.join(HERE, 'canopy-photos.json')))
    obs = {}
    for file, marks in clicks.items():
        seen = {k: (v['x'], v['y']) for k, v in marks.items() if not v.get('hidden')}
        if len(seen) >= 8:
            obs[file] = seen
    files = sorted(obs)
    points = np.array([GUESS[n] for n in NAMES], float)
    rng = np.random.default_rng(1)

    # Each camera alone first, against the rough places: tried from many starts, the best kept.
    cams = {}
    for file in files:
        size, info = photos[file]['size'], photos[file]
        keys = list(obs[file])
        X = np.array([world(points, k) for k in keys])
        uv = np.array([obs[file][k] for k in keys])
        norm = size[0] / 100  # a residual of 1 is a hundredth of the picture's width

        def residual(cam):
            pix, depth = project(cam, X, size)
            r = soften(((pix - uv) / norm).ravel(), 1.0)
            return np.concatenate([r, 50 * np.minimum(depth, 0)])  # behind the camera costs

        best = None
        starts = []
        if info['view'] == 'int':
            for y in (1.2, 1.6, 2.0):
                for z in (2.3, 2.6):
                    for f in (0.35, 0.5, 0.7):
                        starts.append(((0.0, y, z), (0, 4.0, 2.4), f))
        else:
            whole = max(abs(x[1]) for x in X) > 6  # the tail is in the picture
            target = (0, -2.0, 2.3) if whole else (0, 3.0, 2.3)
            for sign in ([1, -1] if info['near'] is None else [{'S': 1, 'P': -1}[info['near']]]):
                for az in ((10, 40, 70, 100, 130, 160, 178) if whole else (15, 35, 55, 75, 95, 115)):
                    for el in ((-70, -40, -8, 5, 20) if whole else (-25, -8, 5, 20)):
                        for dist in ((15, 30, 60) if whole else (5, 10, 20, 40)):
                            a, e = math.radians(az), math.radians(el)
                            eye = np.array([sign * dist * math.sin(a) * math.cos(e), target[1] + dist * math.cos(a) * math.cos(e), 2.3 + dist * math.sin(e)])
                            starts.append((eye, target, None))
        for eye, target, f in starts:
            eye = np.asarray(eye, float)
            if f is None:
                # A focal length that puts the clicks' spread on the points' spread at this distance.
                spread = np.linalg.norm(uv.max(0) - uv.min(0)) / size[0]
                extent = np.linalg.norm(X.max(0) - X.min(0))
                f = max(0.3, min(12.0, spread * np.linalg.norm(eye - np.array(target)) / extent))
            cam = np.concatenate([to_axis_angle(look_at(eye, target)), eye, [math.log(f)]])
            cam, cost = levenberg(residual, cam, rounds=20)
            if best is None or cost < best[1]:
                best = (cam, cost)
        cams[file] = best[0]
        pix, _ = project(best[0], X, size)
        print(f'{file:28s} alone: rms {np.sqrt(np.mean((pix - uv) ** 2)) / norm:5.2f}% of width, f {math.exp(best[0][6]):.2f}, at {np.round(best[0][3:6], 1)}')

    # Then everything together. The rough places hold the size and position, weakly.
    free = [i for i, n in enumerate(NAMES) if any(k.rpartition('.')[2] == n for f in files for k in obs[f])]
    start = points.copy()

    def unpack(x):
        c = {f: x[7 * i:7 * i + 7] for i, f in enumerate(files)}
        p = start.copy()
        p[free] = x[7 * len(files):].reshape(-1, 3)
        return c, p

    def residual(x, prior=0.02):
        c, p = unpack(x)
        out = []
        for f in files:
            size = photos[f]['size']
            keys = list(obs[f])
            X = np.array([world(p, k) for k in keys])
            uv = np.array([obs[f][k] for k in keys])
            pix, depth = project(c[f], X, size)
            out.append(soften(((pix - uv) / (size[0] / 100)).ravel(), 0.5))
            out.append(50 * np.minimum(depth, 0))
        out.append(prior * (p[free] - start[free]).ravel())
        out.append(known(p))
        return np.concatenate(out)

    x = np.concatenate([cams[f] for f in files] + [points[free].ravel()])
    for prior in (0.5, 0.1, 0.02):
        x, cost = levenberg(lambda v: residual(v, prior), x, rounds=80)
        print(f'together, prior {prior}: cost {cost:.2f}')
    cams, points = unpack(x)

    # Leave out the clicks that disagree with everything else, and solve again.
    dropped = []
    for f in files:
        size = photos[f]['size']
        for k in list(obs[f]):
            pix, _ = project(cams[f], world(points, k)[None], size)
            err = np.linalg.norm(pix[0] - obs[f][k]) / size[0] * 100
            if err > OUTLIER:
                dropped.append((f, k, round(float(err), 2)))
                del obs[f][k]
    print('left out:', dropped)
    x, cost = levenberg(lambda v: residual(v, 0.02), x, rounds=80)
    cams, points = unpack(x)

    print('known, in sigmas:', np.round(known(points), 2))
    for n, at in MODEL.items():
        print(f'{n:8s} solved {np.round(points[NAMES.index(n)], 3)}  model {at}')
    for f in files:
        up = -rodrigues(cams[f][:3])[1]
        print(f'  {f:28s} camera up leans {math.degrees(math.atan2(up[1], up[2])):6.1f} deg fore-aft')

    report = {'points': {}, 'cameras': {}, 'residuals': {}, 'left_out': dropped}
    worst = []
    for f in files:
        size = photos[f]['size']
        keys = list(obs[f])
        X = np.array([world(points, k) for k in keys])
        uv = np.array([obs[f][k] for k in keys])
        pix, _ = project(cams[f], X, size)
        err = np.linalg.norm(pix - uv, axis=1) / size[0] * 100
        report['residuals'][f] = {k: round(float(e), 3) for k, e in zip(keys, err)}
        report['cameras'][f] = {'rotation': [round(float(v), 6) for v in cams[f][:3]], 'eye': [round(float(v), 4) for v in cams[f][3:6]],
                                'focal': round(math.exp(cams[f][6]), 4), 'size': size}
        worst += [(float(e), f, k) for k, e in zip(keys, err)]
        print(f'{f:28s} rms {np.sqrt(np.mean(err ** 2)):5.2f}%  worst {keys[int(err.argmax())]} {err.max():.2f}%  f {math.exp(cams[f][6]):.2f}  eye {np.round(cams[f][3:6], 2)}')
    for i in free:
        seen = sum(1 for f in files for k in obs[f] if k.rpartition('.')[2] == NAMES[i])
        report['points'][NAMES[i]] = {'at': [round(float(v), 4) for v in points[i]], 'clicks': seen}
    print('worst clicks:', [(round(e, 2), f, k) for e, f, k in sorted(worst, reverse=True)[:12]])
    json.dump(report, open(os.path.join(HERE, 'canopy-fit.json'), 'w'), indent=1)
    for n in NAMES:
        if n in report['points']:
            print(f"{n:12s} {np.round(points[NAMES.index(n)], 3)}  was {GUESS[n]}  ({report['points'][n]['clicks']} clicks)")


if __name__ == '__main__':
    sys.exit(main())
