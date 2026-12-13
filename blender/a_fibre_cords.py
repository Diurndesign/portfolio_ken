"""Re-route the 6 aqua OM4 patch cords of ports 8-10 like a real install.

Each cord leaves its LC boot straight, drops with a soft bend (fibre minimum bend radius), then the six
cords run flat together on top of the horizontal cable manager toward the left side of the rack, and go
down along the left post. Run in Blender on A_leds_on.blend, A_leds_off.blend and A_datacenter.blend, then save.
"""
import bpy
from mathutils import Vector


def catmull(P, step=0.0015):
    P = [Vector(p) for p in P]; P = [P[0] + (P[0] - P[1])] + P + [P[-1] + (P[-1] - P[-2])]
    out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        n = max(2, int((p2 - p1).length / step))
        for s in range(n):
            t = s / n; t2 = t * t; t3 = t2 * t
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3))
    out.append(P[-2]); return out


def reroute():
    cords = []
    for i in (8, 9, 10):
        for k in (0, 1):
            o = bpy.data.objects.get(f'om4_cord{i}_{k}')
            if not o:
                continue
            sp = o.data.splines[0]
            p0 = Vector(sp.bezier_points[0].co) if sp.type == 'BEZIER' else Vector(sp.points[0].co[:3])
            cords.append((p0.x, o, p0))
    cords.sort(key=lambda c: c[0])
    XL = -0.2475                                   # just outside the 19" ears, along the left post
    for j, (cx, o, p0) in enumerate(cords):
        yj = 7.6295 - 0.0022 * j                   # side by side, 2.2 mm apart (2 mm cords)
        zr = 1.4352 + 0.0004 * (j % 2)             # resting on top of the cable manager (z 1.4326)
        ctrl = [p0, (cx, 7.637, 1.4563), (cx, yj + 0.0045, 1.4505), (cx, yj, 1.4430), (cx - 0.004, yj, 1.4372), (cx - 0.013, yj, zr),
                ((cx + XL) / 2, yj, zr), (XL + 0.012, yj, zr), (XL + 0.002, yj, zr - 0.004), (XL - 0.001, yj, zr - 0.016),
                (XL - 0.0012, yj, 1.30), (XL - 0.0012, yj, 1.05)]
        pts = catmull(ctrl)
        cd = o.data
        while cd.splines:
            cd.splines.remove(cd.splines[0])
        sp = cd.splines.new('POLY'); sp.points.add(len(pts) - 1)
        for q, p in zip(sp.points, pts):
            q.co = (p.x, p.y, p.z, 1)
    return len(cords)


if __name__ == '__main__':
    print('re-routed', reroute())
