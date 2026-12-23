"""People on a Rigify human rig: the approved run, a jump, and any pose in between (run inside Blender).

In a scene script (the rig comes from rigify_rig.build(mesh, "human", landmarks=...)):
    import biped
    b = biped.Biped(rig, mesh)
    f = b.run(1, 40, start=(0, 0), heading=0)          # frames 1-40; the body travels at the right speed, feet do not slide
    b.jump(60, start=(3, 0), distance=1.2, height=.5)  # wind-up, push, true arc, straight-leg landing, crouch, settle
    b.pose(hip=.95, feet={...}, ...); b.key(frame)     # one pose of your own (see pose)
Heading in degrees, 0 = +X (the kit's frame: head +X, left +Y, up +Z). Every frame is keyed on the Rigify controls
(root, torso, hips, chest, neck, head, foot_ik, toe_ik, arm FK), so it can still be edited by hand.

Get a free character ready (Quaternius and other models with a UE-style skeleton: pelvis, thigh_l, calf_l...):
    blender -b --factory-startup -P tools/biped.py -- --prepare hero.glb --out assets/hero.blend
      -> assets/hero.blend (mesh only) and assets/hero_landmarks.json (exact joints)
    python3 kit.py rig hero --kind human
Test it (Workbench, the character alone on a plain background):
    blender -b --factory-startup -P tools/biped.py -- --blend assets/hero_rigified.blend --out DIR
      -> DIR/biped-test.mp4, DIR/biped-sheet.jpg, and knee angles, foot slide and floor numbers
"""
import json, math, os, sys
import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gait

LAND, FULL = .993, .996        # leg length at landing and at push-off, part of straight
X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))


def ry(deg):                   # + = heel up, nose down
    return Matrix.Rotation(math.radians(deg), 3, "Y")


def ease(a, b, u):
    u = max(0., min(1., u))
    return a + (b - a) * u * u * (3 - 2 * u)


def _largest(ok, lo, hi):
    for _ in range(20):
        m = (lo + hi) / 2
        lo, hi = (m, hi) if ok(m) else (lo, m)
    return lo


class Biped:
    def __init__(self, rig, mesh):
        self.rig, self.mesh, self.pb = rig, mesh, rig.pose.bones
        bones = rig.data.bones
        for s in "LR":
            self.pb[f"thigh_parent.{s}"]["IK_FK"] = 0.             # legs: IK, so a planted foot stays planted
            self.pb[f"thigh_parent.{s}"]["IK_Stretch"] = 0.        # a leg never gets longer
            self.pb[f"upper_arm_parent.{s}"]["IK_FK"] = 1.         # arms: FK, so hands travel on arcs
        to = mesh.matrix_world
        co = np.array([rig.matrix_world.inverted() @ (to @ v.co) for v in mesh.data.vertices])
        self.floor = float(co[:, 2].min())
        self.leg = {}
        for s, side in (("L", 1), ("R", -1)):
            hip, knee, ankle = (bones["ORG-" + n + s].head_local.copy() for n in ("thigh.", "shin.", "foot."))
            ball = bones["ORG-toe." + s].head_local.copy()
            low = co[(co[:, 2] < ankle.z) & (co[:, 1] * side > 0) & (abs(co[:, 0] - ankle.x) < 1.6 * (knee - ankle).length)]
            self.leg[s] = dict(hip=hip, ankle=ankle, ball=ball, l1=(knee - hip).length, l2=(ankle - knee).length,
                               heel=low[low[:, 0] < ball.x] - np.array(ball), toe=low[low[:, 0] >= ball.x] - np.array(ball))
        g = self.leg["L"]
        self.hip0 = (self.leg["L"]["hip"] + self.leg["R"]["hip"]) / 2
        self.stand = g["l1"] + g["l2"] + g["ankle"].z - self.floor  # hip joint height with straight legs
        self.width = min(abs(g["hip"].y) * 1.05, .128 * self.stand)
        # hips as high as lets the leg land nearly straight; the foot stays down behind until the leg is nearly straight again
        self.gait = gait.Run(self.stand)
        half = {"L": 0., "R": .5}

        def lands(h):
            self.hip = h
            return max(self._reach(s, c + half[s]) for s in "LR" for c in (-.01, 0., .01)) < LAND

        def pushes(b):
            self.gait = gait.Run(self.stand, -b)
            return max(self._reach(s, c + half[s]) for s in "LR" for c in (.27, .3, gait.STANCE - 1e-6)) < FULL
        self.hip = _largest(lands, .6 * self.stand, 1.1 * self.stand)
        self.gait = gait.Run(self.stand, -_largest(pushes, .2, .7))
        self.speed, self.period = self.gait.speed, self.gait.period

    # ------------------------------------------------------------ feet
    def foot(self, s, ahead, up=0., pitch=0., toes=None, side=None):
        """A foot for pose(): ball `ahead` metres in front of the body, `up` metres above the ground. It is lifted just
        enough that no part of the sole goes under the ground. pitch + = heel up; the toes stay flat unless you say so."""
        g = self.leg[s]
        toes = min(pitch, 0.) if toes is None else toes
        H, T = ry(pitch), ry(toes)
        need = -min((g["heel"] @ np.array(H)[2]).min() if len(g["heel"]) else 0, (g["toe"] @ np.array(T)[2]).min() if len(g["toe"]) else 0)
        y = (self.width if side is None else side) * (1 if s == "L" else -1)
        ball = Vector((self.hip0.x + ahead, y, max(need, up + g["ball"].z - self.floor)))
        return dict(ankle=ball - H @ (g["ball"] - g["ankle"]), H=H, T=T)

    def _run_foot(self, s, u):
        z, up = self.gait.foot(u)
        return self.foot(s, z, up, self.gait.pitch(u), self.gait.toes(u))

    def _reach(self, s, u):
        g, c = self.leg[s], u + (.5 if s == "R" else 0.)
        hip = Vector((self.hip0.x, g["hip"].y, self.hip + self.gait.bob(c)))
        return (self._run_foot(s, u)["ankle"] - hip).length / (g["l1"] + g["l2"])

    # ------------------------------------------------------------ one pose
    def _put(self, name, rot=None, at=None):
        """Control `name` to a rotation measured from its rest pose, and a position, both in the rig's root frame."""
        b = self.pb[name]
        rest = b.bone.matrix_local
        m = (rot @ rest.to_3x3() if rot is not None else (self.root.inverted() @ b.matrix).to_3x3()).to_4x4()
        m.translation = at if at is not None else (self.root.inverted() @ b.matrix).translation
        b.matrix = self.root @ m
        bpy.context.view_layer.update()

    def pose(self, hip, feet, ahead=0., lean=0., twist=0., roll=0., arms=None, look=0., fist=.5, at=(0, 0), heading=0.):
        """hip: height of the hip joints above the ground.  feet: {"L": self.foot(...), "R": ...}.  ahead: hips forward of `at`.
        lean: chest forward, degrees.  twist: chest turns left, hips turn right.  roll: hips drop to the left.
        arms: {"L": (swing, elbow, out)}: swing 0 = hanging, 90 = straight ahead, -40 = back; elbow bend; out from the body.
        look: head down.  fist: 0 open, 1 closed.  at, heading: where the body is.  Returns how far the feet miss (0 = none)."""
        for b in self.pb:
            b.matrix_basis = Matrix()
        self.root = Matrix.Translation((at[0], at[1], 0)) @ Matrix.Rotation(math.radians(heading), 4, "Z")
        r = self.pb["root"]
        r.matrix = self.root @ r.bone.matrix_local
        bpy.context.view_layer.update()
        self._put("torso", ry(lean * .45))
        turn = Matrix.Rotation(math.radians(-twist * .5), 3, "Z") @ Matrix.Rotation(math.radians(-roll), 3, "X")
        self._put("hips", turn @ ry(lean * .3))
        self._put("chest", Matrix.Rotation(math.radians(twist), 3, "Z") @ ry(lean))
        # move the torso until the middle of the two hip joints is where it has to be
        want = Vector((self.hip0.x + ahead, 0, hip + self.floor))
        now = sum((self.root.inverted() @ self.pb["ORG-thigh." + s].head for s in "LR"), Vector()) / 2
        self._put("torso", ry(lean * .45), (self.root.inverted() @ self.pb["torso"].matrix).translation + want - now)
        self._put("neck", ry(lean * .5 + look * .4))
        self._put("head", ry(lean * .15 + look))
        miss = 0.
        for s in "LR":
            f = feet[s]
            ankle = f["ankle"] + Z * self.floor
            self._put("foot_ik." + s, f["H"], ankle)
            self._put("toe_ik." + s, f["T"])
            miss = max(miss, (self.root.inverted() @ self.pb["ORG-foot." + s].head - ankle).length)
            side = 1 if s == "L" else -1
            swing, elbow, out = (arms or {}).get(s, (5, 15, 12))
            chest = Matrix.Rotation(math.radians(twist), 3, "Z") @ ry(lean * .6)

            def way(deg, o):
                a, o = math.radians(deg), math.radians(o)
                return chest @ Vector((math.sin(a) * math.cos(o), side * math.sin(o), -math.cos(a) * math.cos(o)))
            rest = [self.pb[n + s].bone for n in ("upper_arm_fk.", "forearm_fk.")]
            d0, d1 = ((b.tail_local - b.head_local).normalized() for b in rest)
            q = d0.rotation_difference(way(swing, out)).to_matrix()
            self._put("upper_arm_fk." + s, q)
            q = (q @ d1).rotation_difference(way(swing + elbow, -out * .6)).to_matrix() @ q
            self._put("forearm_fk." + s, q)
            for n in ("thumb", "f_index", "f_middle", "f_ring", "f_pinky"):
                m = self.pb.get(f"{n}.01_master.{s}")
                if m:
                    m.scale.y = 1 - (.25 if n == "thumb" else .5) * fist           # Rigify: a shorter master curls the finger
        return miss

    def key(self, frame):
        for n in ["root", "torso", "hips", "chest", "neck", "head"] + [f"{b}.{s}" for s in "LR" for b in (
                "foot_ik", "toe_ik", "upper_arm_fk", "forearm_fk", "thumb.01_master", "f_index.01_master", "f_middle.01_master",
                "f_ring.01_master", "f_pinky.01_master")]:
            b = self.pb.get(n)
            if not b:
                continue
            rot = "rotation_quaternion" if b.rotation_mode == "QUATERNION" else "rotation_euler"
            if rot == "rotation_quaternion":                              # the short way round between two frames
                old = getattr(self, "_last", {}).get(n)
                if old and old.dot(b.rotation_quaternion) < 0:
                    b.rotation_quaternion.negate()
                self.__dict__.setdefault("_last", {})[n] = b.rotation_quaternion.copy()
            for p in ("location", rot, "scale"):
                b.keyframe_insert(p, frame=frame)

    # ------------------------------------------------------------ the run
    def run_pose(self, c, at=(0, 0), heading=0.):
        """c = phase in cycles: the left foot lands at 0, the right one at .5"""
        w = 2 * math.pi * c
        fwd = math.cos(w - .35)                   # + = the left leg is ahead, so the right arm is; a little late (overlap)
        arms = {s: (-12 - 44 * k, 88 - 16 * k, 14) for s, k in (("L", fwd), ("R", -fwd))}
        return self.pose(self.hip + self.gait.bob(c), {"L": self._run_foot("L", c), "R": self._run_foot("R", c + .5)},
                         lean=11 + 1.5 * math.cos(2 * w - 1.), twist=9 * math.cos(w - .2), roll=3 * math.sin(w), arms=arms,
                         look=-6 + 1.5 * math.cos(2 * w - 1.6), fist=.8, at=at, heading=heading)

    def run(self, f0, f1, start=(0, 0), heading=0., phase=0., fps=None):
        """Keys the run on frames f0..f1 and returns (x, y, phase) at f1, to go on from there."""
        fps = fps or bpy.context.scene.render.fps / bpy.context.scene.render.fps_base
        a = math.radians(heading)
        for f in range(f0, f1 + 1):
            t = (f - f0) / fps
            c, d = phase + t / self.period, self.speed * t
            p = (start[0] + d * math.cos(a), start[1] + d * math.sin(a))
            self.run_pose(c, p, heading)
            self.key(f)
        return p[0], p[1], c % 1

    # ------------------------------------------------------------ the jump
    def jump(self, f0, start=(0, 0), distance=1., height=.45, heading=0., fps=None):
        """From standing to standing. Returns {beat: frame}: put dust, sound and camera shake on 'land'."""
        fps = fps or bpy.context.scene.render.fps / bpy.context.scene.render.fps_base
        k, up = self.stand, self.stand * .985
        fly = math.sqrt(8 * height / 9.81)                                # gravity sets the time, not taste
        T = [0., .45, .60, .60 + fly]                                     # crouched, push done (toes leave), landed
        push = .97 * k + .10 * k                                          # hips when the toes leave: leg straight, heel up
        end = T[3] + 1.25
        for f in range(f0, f0 + math.ceil(end * fps) + 1):
            t = (f - f0) / fps
            stag = lambda s: .0 if s == "L" else .035                     # left and right are never the same
            if t < T[1]:                                                  # wind-up: down, arms back
                u = t / .36
                hip, go, lean = ease(up, .64 * k, u), ease(0, -.09 * k, u), ease(2, 52, u)
                arm = lambda s: (ease(5, -62, (t - .05 - stag(s)) / .34), ease(15, 22, u), 12)
                feet = {s: self.foot(s, 0, side=self.width * 1.15) for s in "LR"}
            elif t < T[2]:                                                # push: speeds up until the leg is straight
                u = (t - T[1]) / (T[2] - T[1])
                hip, go, lean = .64 * k + (push - .64 * k) * u ** 1.7, -.09 * k + .26 * k * u ** 1.4, ease(52, 8, u)
                arm = lambda s: (ease(-62, 125, (t - T[1] + .03 - stag(s)) / .22), ease(22, 48, u), ease(12, 24, u))
                feet = {s: self.foot(s, 0, pitch=62 * u ** 1.5, side=self.width * 1.15) for s in "LR"}
            elif t < T[3]:                                                # in the air: constant speed ahead, one parabola up
                u = (t - T[2]) / fly
                hip = push + (.975 * k - push) * u + 4 * height * u * (1 - u)
                go = .17 * k + (distance - .30 * k) * u
                lean = ease(8, 20, u)
                arm = lambda s: (ease(125, 42, (u - .12) / .88), ease(48, 40, u), ease(24, 38, u))
                tuck = math.sin(math.pi * min(1, u / .86)) ** 1.3        # legs open again before he lands
                feet = {}
                for s in "LR":
                    w = max(0., min(1., u * 1.04 - stag(s)))
                    body = 4 * height * u * (1 - u)
                    feet[s] = self.foot(s, ease(0, distance, w), body + .16 * k * tuck, ease(62, -8, w * 1.25), ease(20, -8, w * 1.25), self.width * 1.15)
            else:                                                         # lands on straight legs at full speed, then gives
                t2 = t - T[3]
                v = 4 * height / fly
                low = .60 * k
                if t2 < .20:                                              # falls on at v, stops at the bottom
                    h, d, u = .20, (.975 * k - low), t2 / .20
                    m = min(v * h, 2.6 * d)
                    hip = low + d * (1 + 2 * u) * (1 - u) ** 2 - m * u * (1 - u) ** 2
                else:
                    u = (t2 - .20) / .75
                    hip = ease(low, up, u) + .012 * k * math.sin(math.pi * max(0, min(1, (u - .75) / .5)))
                go = distance - .13 * k * (1 - ease(0, 1, (t2 - .2) / .75))
                lean = ease(20, 54, t2 / .24) if t2 < .24 else ease(54, 2, (t2 - .24) / .75)
                arm = lambda s: ((ease(42, 12, t2 / .26) if t2 < .28 else ease(12, 4, (t2 - .28 - stag(s) * 2) / .8)) + 7 * math.exp(-3 * t2) * math.sin(9 * t2),
                                 ease(40, 14, (t2 - .1) / .8), ease(38, 11, t2 / .9))
                feet = {s: self.foot(s, distance, pitch=ease(-8, 0, (t2 - stag(s) * .5) / .05), side=self.width * 1.15) for s in "LR"}
            self.pose(hip, feet, go, lean, arms={s: arm(s) for s in "LR"}, look=-lean * .55, fist=.5, at=start, heading=heading)
            self.key(f)
        q = lambda x: f0 + round(x * fps)
        return dict(crouch=q(.36), leave=q(T[2]), land=q(T[3]), lowest=q(T[3] + .2), end=f0 + math.ceil(end * fps))

    # ------------------------------------------------------------ numbers
    def knee(self, s):
        a, b, c = (self.pb["ORG-" + n + s].head for n in ("thigh.", "shin.", "foot."))
        return math.degrees((b - a).angle(c - b))

    def lowest(self):
        """height of the lowest point of the skin above the ground, metres"""
        e = self.mesh.evaluated_get(bpy.context.evaluated_depsgraph_get())
        n = np.empty(len(e.data.vertices) * 3, "f")
        e.data.vertices.foreach_get("co", n)
        m = np.array(e.matrix_world)
        return float((n.reshape(-1, 3) @ m[2, :3] + m[2, 3]).min()) - self.floor

    def check(self, n=48):
        on, knees, hips, low, ball, miss = int(gait.STANCE * n), [], [], [], [], 0.
        for i in range(n):
            miss = max(miss, self.run_pose(i / n, (self.speed * self.period * i / n, 0)))
            knees.append(self.knee("L"))
            hips.append((self.pb["ORG-thigh.L"].head.z + self.pb["ORG-thigh.R"].head.z) / 2)
            low.append(self.lowest())
            ball.append(self.pb["ORG-toe.L"].head.copy())
        slide = max((p.xy - ball[0].xy).length for p in ball[1:on + 1])
        return (f"speed {self.speed:.2f} m/s, period {self.period:.2f} s | knee: lands {knees[0]:.0f}, under load {max(knees[:on]):.0f}, "
                f"push-off {knees[on]:.0f}, swing {max(knees):.0f} deg | bounce {100 * (max(hips) - min(hips)):.1f} cm | "
                f"foot slide {1000 * slide:.1f} mm, foot misses {1000 * miss:.1f} mm | lowest skin {1000 * min(low):.1f} mm")


# ---------------------------------------------------------------- a skeleton's joints -> landmarks for rigify_rig.py
def landmarks(j, top, left_toe=None):
    """j: {joint name: (x, y, z)} of a UE-style skeleton (pelvis, spine_01.., thigh_l, index_01_l...) in the kit's frame; top: height of the head."""
    j = {k: Vector(v) for k, v in j.items()}
    head = j["Head"] if "Head" in j else j["head"]
    neck = j["neck_01"]
    up = [j["pelvis"], j["spine_01"], j["spine_02"], j["spine_03"], neck, (neck + head) / 2, head, Vector((head.x, 0, top))]
    B = {("spine" if i == 0 else f"spine.{i:03d}"): (up[i], up[i + 1]) for i in range(7)}
    for s, S in (("l", "L"), ("r", "R")):
        g = lambda n: j[f"{n}_{s}"]
        side = 1 if S == "L" else -1
        knee, ankle, ball = g("calf"), g("foot"), g("ball")
        line = g("thigh").lerp(ankle, (knee - g("thigh")).length / ((knee - g("thigh")).length + (ankle - knee).length))
        knee = Vector((max(knee.x, line.x + .012), knee.y, knee.z))       # a hair in front, so IK bends it forward
        B[f"thigh.{S}"], B[f"shin.{S}"], B[f"foot.{S}"] = (g("thigh"), knee), (knee, ankle), (ankle, ball)
        B[f"toe.{S}"] = (ball, ball + X * (ball - ankle).length * .5)
        B[f"heel.02.{S}"] = (Vector((ankle.x - .05, ankle.y - .035 * side, 0)), Vector((ankle.x - .05, ankle.y + .035 * side, 0)))
        B[f"pelvis.{S}"] = (j["pelvis"], j["pelvis"] + Vector((.08, .1 * side, .12)))
        elbow = g("lowerarm")
        mid = g("upperarm").lerp(g("hand"), .5)
        elbow = Vector((min(elbow.x, mid.x - .008), elbow.y, elbow.z))    # a hair behind
        B[f"shoulder.{S}"], B[f"upper_arm.{S}"] = (g("clavicle"), g("upperarm")), (g("upperarm"), elbow)
        knuckle = (g("middle_01") if f"middle_01_{s}" in j else g("hand") + (g("hand") - elbow) * .3)
        B[f"forearm.{S}"], B[f"hand.{S}"] = (elbow, g("hand")), (g("hand"), g("hand").lerp(knuckle, .8))
        for i, n in enumerate(("index", "middle", "ring", "pinky"), 1):
            if f"{n}_01_{s}" in j:
                p = [g(f"{n}_0{k}") for k in (1, 2, 3)]
                p.append(p[2] + (p[2] - p[1]) * .8)
                B[f"palm.{i:02d}.{S}"] = (g("hand").lerp(p[0], .3), p[0])
                for k in range(3):
                    B[f"f_{n}.{k + 1:02d}.{S}"] = (p[k], p[k + 1])
        if f"thumb_01_{s}" in j:
            p = [g(f"thumb_0{k}") for k in (1, 2, 3)]
            p.append(p[2] + (p[2] - p[1]) * .8)
            for k in range(3):
                B[f"thumb.{k + 1:02d}.{S}"] = (p[k], p[k + 1])
    return {"bones": {n: [list(a), list(b)] for n, (a, b) in B.items()}, "delete": ["face*", "breast.L", "breast.R"]}


def prepare(src, out):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    (bpy.ops.import_scene.fbx if src.lower().endswith(".fbx") else bpy.ops.import_scene.gltf)(filepath=os.path.abspath(src))
    arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
    arm.animation_data_clear()
    arm.data.pose_position = "REST"
    bpy.context.view_layer.update()
    parts = [o for o in bpy.data.objects if o.type == "MESH" and any(m.type == "ARMATURE" for m in o.modifiers)]
    J = {b.name: arm.matrix_world @ b.head_local for b in arm.data.bones}
    if "pelvis" not in J or "thigh_l" not in J:
        sys.exit("no UE-style skeleton in this file (pelvis, thigh_l...). Write the landmarks by hand, or use a Quaternius character")
    left = (J["thigh_l"] - J["thigh_r"]).normalized()                     # turn him: left on +Y
    turn = Matrix.Rotation(math.pi / 2 - math.atan2(left.y, left.x), 4, "Z")
    bpy.ops.object.select_all(action="DESELECT")
    for o in parts:
        w = o.matrix_world.copy()
        o.modifiers.clear()
        o.parent = None
        o.vertex_groups.clear()
        o.data = o.data.copy()
        o.data.transform(turn @ w)
        o.matrix_world = Matrix()
        o.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    if len(parts) > 1:
        bpy.ops.object.join()
    me = bpy.context.view_layer.objects.active
    J = {n: turn @ p for n, p in J.items()}
    z = [v.co.z for v in me.data.vertices]
    down = Matrix.Translation((-J["pelvis"].x, -J["pelvis"].y, -min(z)))
    me.data.transform(down)
    J = {n: down @ p for n, p in J.items()}
    me.name = "Creature"
    for o in list(bpy.data.objects):
        if o is not me:
            bpy.data.objects.remove(o)
    json.dump(landmarks(J, max(z) - min(z)), open(os.path.splitext(out)[0] + "_landmarks.json", "w"), indent=1)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(out))
    print("WROTE", out, "and its landmarks")


def test(blend, out):
    """run, then the jump; the character alone on a plain background"""
    import shutil, subprocess, tempfile
    os.makedirs(out, exist_ok=True)
    bpy.ops.wm.open_mainfile(filepath=os.path.abspath(blend))
    sc = bpy.context.scene
    rig, mesh = bpy.data.objects["Rig"], bpy.data.objects["Creature"]
    for o in bpy.data.objects:
        o.hide_render = o is not mesh
    sc.render.fps = 24
    b = Biped(rig, mesh)
    print("BIPED", b.check(), flush=True)
    b.run(1, 48)
    beats = b.jump(49)
    print("BIPED jump", beats)
    knees = {}
    for f in range(49, beats["end"] + 1):
        sc.frame_set(f)
        knees[f] = (round(b.knee("L")), round(1000 * b.lowest()))
    print("BIPED jump: frame (knee deg, lowest skin mm)", knees, flush=True)
    sc.render.engine = "BLENDER_WORKBENCH"
    sh = sc.display.shading
    sh.light, sh.show_shadows, sh.show_cavity = "STUDIO", False, True
    sh.color_type = "TEXTURE" if any(i.users and i.size[0] for i in bpy.data.images) else ("VERTEX" if mesh.data.color_attributes else "MATERIAL")
    sc.view_settings.view_transform = "Standard"
    sc.world = sc.world or bpy.data.worlds.new("w")
    sc.world.color = (.78, .78, .8)
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 540, 960, 100
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam.data.type, cam.data.ortho_scale = "ORTHO", b.stand * 3.5
    tmp = tempfile.mkdtemp()
    sc.render.image_settings.file_format = "PNG"
    try:
        for f in range(1, beats["end"] + 1):
            sc.frame_set(f)
            x = rig.pose.bones["root"].head.x if f < 49 else .5
            d = Vector((.45, -1, .12)).normalized()                       # side view, a little from the front
            cam.location = Vector((x, 0, b.stand * 1.05)) + d * 8
            cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
            sc.render.filepath = f"{tmp}/f{f:04d}.png"
            bpy.ops.render.render(write_still=True)
        ff = shutil.which("ffmpeg") or "ffmpeg"
        run = lambda *a: subprocess.run([ff, "-y", "-loglevel", "error", *a], check=True)
        run("-framerate", "24", "-i", f"{tmp}/f%04d.png", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "17", f"{out}/biped-test.mp4")
        run("-framerate", "24", "-i", f"{tmp}/f%04d.png", "-vf", r"select='between(n\,0\,15)*not(mod(n\,2))+gte(n\,48)*not(mod(n-48\,3))',scale=200:-1,tile=8x3",
            "-fps_mode", "vfr", "-frames:v", "1", f"{out}/biped-sheet.jpg")
    finally:
        shutil.rmtree(tmp)
    print("WROTE", f"{out}/biped-test.mp4", f"{out}/biped-sheet.jpg")


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--prepare")
    ap.add_argument("--blend")
    ap.add_argument("--out", required=True)
    A = ap.parse_args(sys.argv[sys.argv.index("--") + 1:])
    prepare(A.prepare, A.out) if A.prepare else test(A.blend, A.out)
