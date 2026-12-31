"""The twenty shots. Directions are in the hero's own frame: x forward, +y their left, z up."""
G = dict(EYE_Joy=0)
LEAP = dict(lu=(.3, .9, .35), ll=(.6, .6, .5), ru=(-.3, -.8, .5), rl=(-.2, -.6, .8), lt=(.85, .1, -.35), lc=(-.35, 0, -.9), rt=(-.55, -.1, -.8), rc=(-.95, 0, -.15))
VICTORY = dict(ru=(.1, -.55, .8), rl=(.1, -.1, 1), lu=(.1, .8, -.45), ll=(.7, -.1, .5), lt=(.05, .2, -1), rt=(-.05, -.2, -1))
WAVE = dict(lu=(.15, .85, .45), ll=(.1, 0, 1), ru=(.1, -.5, -.85), rl=(.5, -.2, -.5), lt=(0, .2, -1), rt=(0, -.2, -1))
CAST = dict(lu=(.85, .45, .05), ll=(1, -.05, .2), ru=(-.1, -.85, -.45), rl=(.55, -.55, .15), lt=(.3, .35, -.88), lc=(.0, .1, -1), rt=(-.4, -.3, -.86), rc=(-.2, -.1, -.97))
GUARD = dict(ru=(.55, -.45, -.6), rl=(.75, .45, .25), lu=(.6, .35, -.45), ll=(.55, -.55, .3), lt=(.45, .4, -.8), lc=(-.05, .1, -1), rt=(-.45, -.35, -.82), rc=(-.25, -.1, -.96))
KNEEL = dict(lt=(.95, .12, -.12), lc=(.02, 0, -1), rt=(.05, -.1, -1), rc=(-1, 0, -.04), lu=(.45, .2, -.85), ll=(.8, -.3, -.3), ru=(.35, -.25, -.9), rl=(.85, .05, -.3))
SIT = dict(lt=(.95, .28, .05), lc=(.15, .06, -1), rt=(.95, -.28, .05), rc=(.3, -.06, -.95), lu=(.25, .3, -.92), ll=(.85, -.25, -.1), ru=(.25, -.3, -.92), rl=(.85, .25, -.1))
PLUNGE = dict(ru=(.35, -.25, .9), rl=(.55, .15, .8), lu=(.35, .3, .88), ll=(.55, -.35, .75), lt=(.75, .15, -.6), lc=(-.75, 0, -.65), rt=(-.25, -.1, -.96), rc=(-.9, 0, -.4))
DASH = dict(lt=(.8, .1, -.55), lc=(.05, 0, -1), rt=(-.65, -.1, -.72), rc=(-.95, 0, -.3), ru=(-.55, -.55, -.6), rl=(-.8, -.35, -.45), lu=(.5, .45, -.55), ll=(.95, -.1, .1))


def s1():
    a = hero("mira", yaw=68, clip="Run", frame=5, weapon=(-.9, 0, .25))
    ground("flat", ["e8573f"]); return a


def s2():
    a = hero("cael", at=(0, 0), yaw=62, pose=LEAP, lean=10, lift=.95, weapon=(-.75, -.2, .65))
    ground("flat", ["d9c7b0"])
    box(-1.2, .2, -3.6, -1.2, 0, .9, "c96f5a"); box(-1.2, .2, 1.15, 3.6, 0, 1.55, "c96f5a")
    box(-8, -7, -6, -4.6, 0, 4.2, "7f9c96"); box(-9, -8, 3, 4.2, 0, 5.4, "7f9c96"); box(-10, -9, -1.5, .3, 0, 2.6, "b9a58f")
    return a


def s3():
    hall()
    return hero("mira", yaw=22, clip="Attack", frame=13, weapon=(.55, .8, .12), face={"ALL_Angry": .35})


def s4():
    a = hero("mira", at=(0, -.62), yaw=12, pose=VICTORY, chibi=True, weapon=(0, -.35, .94), face={"ALL_Joy": 1})
    hero("cael", at=(0, .68), yaw=-14, pose=WAVE, chibi=True, weapon=(.1, -.5, -.86), face={"ALL_Joy": .9})
    ground("flat", ["8fd06a"])
    for x, y, h in ((-6, -3.5, 2.6), (-7, -1.5, 1.8), (-6.5, 2.8, 3), (-8, 4.6, 2.2), (-9, .6, 1.5)): pine(x, y, h, "keep", "3f9a55")
    for x, y, rr in ((-12, -6, 3), (-14, 2, 4), (-12, 8, 3)): rock((x, y, 0), rr, "6fbf5f", 3, .45, 10, .03)
    return a


def s5():
    a = hero("cael", yaw=18, clip="Attack", frame=12, lean=8, face={"ALL_Serious": 1, "MTH_A": .7})
    ground("flat", ["c9bfa8"])
    for n, x, y in (("Backdrop_House_A", -12, -5), ("Backdrop_House_B", -13, 3)): prop(n, x, y, 90)
    return a


def s6():
    a = hero("mira", at=(.2, -.5), yaw=38, clip="Walk", frame=8, face={"ALL_Fun": .5})
    hero("cael", at=(-1.0, .75), yaw=30, clip="Walk", frame=22, face={"ALL_Fun": .4})
    village()
    return a


def s7():
    a = hero("mira", at=(0, -1.0), yaw=80, clip="Attack", frame=12, weapon=(.95, .15, .2), face={"ALL_Angry": .5})
    hero("cael", at=(-.25, 1.05), yaw=-82, pose=GUARD, lean=6, weapon=(.3, .55, .78), face={"ALL_Serious": 1})
    ground("flat", ["d8d4cc"])
    for _ in range(30): rock((random.uniform(-3, .8), random.uniform(-3, 3), .02), random.uniform(.03, .13), "8a8680")
    return a


def s8():
    a = hero("cael", at=(1.2, -1.35), yaw=148, pose=GUARD, lean=10, weapon=(.6, .25, .75), style="lowpoly")
    guardian((-1.9, .9, 0), -20, "Slam", 14, "lowpoly")
    ground("poly", ["79a85a", "c9ab7c"]); woods("lowpoly")
    for _ in range(12): rock((random.uniform(-4, 1), random.choice((-1, 1)) * random.uniform(1.8, 4), .1), random.uniform(.15, .5), "8d93a0")
    return a


def s9():
    a = hero("mira", at=(-.25, -1.05), yaw=62, pose=SIT, style="lowpoly", drop_weapon=True, face={"ALL_Joy": .6})
    hero("cael", at=(-.25, 1.05), yaw=-62, pose=SIT, style="lowpoly", drop_weapon=True, face={"ALL_Fun": .7})
    campfire("lowpoly")
    for s in (-1, 1):
        box(-.65, -.05, s * 1.4 - .35, s * 1.4 + .35, .05, .4, "7a5236")
    ground("poly", ["4f7d5c", "7d9a62"]); woods("lowpoly")
    return a


def s10():
    a = hero("mira", yaw=-24, pose=GUARD, lean=8, weapon=(.15, .9, .4), face={"ALL_Angry": .25})
    ground("flat", ["9fbf72"])
    for x, y, rr in ((-2.4, -2.2, .7), (-3.2, 2.4, 1.0), (-1.2, 2.7, .35), (-5, -3.6, 1.2)): rock((x, y, rr * .3), rr, "a9a6b4", 3, .75, 9, .12)
    for x, y, h in ((-7, -4, 3.4), (-9, -2, 2.6), (-8, 3.4, 3.8), (-10, 6, 3), (-11, .8, 2.2)): pine(x, y, h, "keep", "4f8f6a")
    for _ in range(90):
        x, y = random.uniform(-5, 1.4), random.uniform(-3.5, 3.5)
        rock((x, y, .03), .045, random.choice(("fff2c0", "f2a3b8", "ffffff")), 1, 1, 8, .1)
    return a


def s11():
    a = hero("cael", at=(0, -.35), yaw=30, pose=LEAP, lift=.6, lean=-6, weapon=(-.6, -.5, .6), face={"ALL_Joy": .8})
    ground("tiles", ["d9b48a"], cell=.7)
    prop("Goat", -.6, 1.25, -30)
    for n, x, y, yaw in (("Barrel", -1.6, -1.8, 0), ("Crate", -2.3, -1.2, 25), ("Stall", -4, 2.8, -30), ("Tree", -5, -3.4, 0), ("Lamp", -2.6, 1.2, 0)):
        prop(n, x, y, yaw)
    return a


def s12():
    a = hero("cael", at=(1.5, -.3), yaw=168, pose=KNEEL, head=14, weapon=(.45, -.15, -.88), face={"ALL_Serious": 1})
    guardian((-2.4, .55, 0), -12, "Idle", 20)
    hall(); box(-30, 8, -20, 20, -.3, 0, "4a4458", 10)
    return a


def s13():
    size = .052
    a = hero("mira", at=(.3, -.75), yaw=40, clip="Run", frame=5, style="voxel", size=size, weapon=(-.8, -.4, .45))
    hero("cael", at=(-.5, .7), yaw=30, clip="Run", frame=15, style="voxel", size=size)
    village("voxel", .17, paving=False)
    ground("blocks", ["6fae4f", "c7a97a"], cell=.34)
    return a


def s14():
    a = hero("cael", yaw=22, clip="Attack", frame=15, lean=6, style="voxel", size=.021, weapon=(.45, -.8, -.25), face={"ALL_Serious": 1})
    ground("blocks", ["5f8f4e", "8f8b95"], cell=.25)
    for x, y, h in ((-5, -3, 3), (-6, 2.8, 3.6), (-8, -1, 2.6), (-7, 5, 3)): pine(x, y, h, "voxel", "3f7d55", .12)
    return a


def crystals(size=.09):
    made = []
    for x, y, h, c in ((-2.2, -2.3, 1.3, "6ff0e0"), (-2.6, -1.9, .8, "a78bff"), (-3, 2.2, 1.7, "6ff0e0"), (-2.4, 2.8, .9, "6ff0e0"), (-4.5, .9, 1.0, "a78bff")):
        V = [(x - .2, y, 0), (x, y - .2, 0), (x + .2, y, 0), (x, y + .2, 0), (x + .1, y, h)]
        o = make("cr", V, [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)], aov_mat(8, col=hexc(c)))
        voxelize([(o, [(None, hexc(c), 8)])], size, 0)


def s15():
    a = hero("mira", yaw=30, pose=CAST, style="voxel", size=.036, keephead=True, weapon=(-.35, -.3, .9), face={"ALL_Angry": .4, "MTH_A": .5})
    ground("blocks", ["3f5a78", "6a6488"], cell=.3); crystals()
    return a


def s16():
    hall()
    a = hero("mira", at=(.15, -.5), yaw=-38, pose=GUARD, lean=6, style="voxel", size=.018, keephead=True, weapon=(.45, .2, .87), face={"ALL_Angry": .35})
    hero("cael", at=(-.25, .55), yaw=58, clip="Attack", frame=10, style="voxel", size=.018, keephead=True, face={"ALL_Serious": 1})
    return a


def s17():
    a = hero("mira", at=(.6, -.5), yaw=176, clip="Walk", frame=8, weapon=(.25, .1, .96))
    hero("cael", at=(-.7, .7), yaw=190, clip="Walk", frame=22)
    village("voxel", .15, paving=False)
    ground("blocks", ["74b354", "cdb084"], cell=.34)
    return a


def s18():
    a = hero("mira", at=(1.5, -1.5), yaw=152, pose=DASH, lean=22, weapon=(.93, .15, .33), face={"ALL_Angry": .5})
    hero("cael", at=(.9, 1.6), yaw=215, clip="Attack", frame=10, face={"ALL_Serious": 1})
    guardian((-2.3, .2, 0), 0, "Slam", 16, "voxel", .12)
    ground("blocks", ["7b8a5a", "99909c"], cell=.34)
    for _ in range(50):
        x, y, z = random.uniform(-3.5, 0), random.uniform(-2.2, 2.2), random.uniform(0, 1.3) ** 2
        box(x, x + .14, y, y + .14, z, z + .14, random.choice(("8d8a94", "a39a8c")))
    for x, y, h in ((-7, -4.5, 3.6), (-9, -1.5, 3), (-8, 4.5, 4), (-10, 2, 2.6)): pine(x, y, h, "voxel", "3f6d55", .2)
    return a


def s19():
    a = hero("mira", at=(0, -.65), yaw=14, pose=VICTORY, chibi=True, style="voxel", size=.036, weapon=(0, -.35, .94), face={"ALL_Joy": 1})
    hero("cael", at=(0, .7), yaw=-18, pose=LEAP, lift=.35, chibi=True, style="voxel", size=.036, weapon=(.2, .6, .78), face={"ALL_Joy": 1})
    ground("blocks", ["8fd45f", "e8c98a"], cell=.28)
    for x, y, h in ((-4, -2.8, 2), (-5, 2.6, 2.4), (-7, -1, 3), (-7, 4.5, 2)): pine(x, y, h, "voxel", "3fa45c", .14)
    for _ in range(110):
        x, y, z = random.uniform(-2, 1), random.uniform(-2.6, 2.6), random.uniform(.9, 2.8)
        box(x, x + .045, y, y + .045, z, z + .045, random.choice(("ff5a7a", "ffd23f", "4fd0ff", "9b7bff")), 8)
    return a


def s20():
    a = hero("mira", at=(0, 0), yaw=42, pose=PLUNGE, lean=28, lift=1.25, style="voxel", size=.026, keephead=True, weapon=(.82, .1, -.56), face={"ALL_Angry": .6, "MTH_A": .8})
    ground("blocks", ["2f4a66", "575078"], cell=.3); crystals(.11)
    for _ in range(60):
        t = random.uniform(0, math.tau); rr = random.uniform(.6, 2.2); z = random.uniform(.02, .5) ** 1.5
        box(rr * math.cos(t), rr * math.cos(t) + .09, rr * math.sin(t), rr * math.sin(t) + .09, z, z + .09, "6a6488")
    return a


def S(build, cam, look, lens=45, **k): return dict(build=build, cam=cam, look=look, lens=lens, **k)


SHOTS = {
    1: S(s1, (5.6, .1, 1.1), (0, .15, 1.0)), 2: S(s2, (7.2, -.2, 1.2), (0, 0, 1.55), 42), 3: S(s3, (3.4, .15, 1.15), (0, .35, 1.12), 45),
    4: S(s4, (5.0, 0, 1.25), (0, .03, .82)), 5: S(s5, (3.3, -.2, .55), (0, 0, 1.2), 40, roll=7), 6: S(s6, (4.8, .7, 1.45), (-.4, .1, 1.1), 40),
    7: S(s7, (5.6, 0, 1.15), (0, 0, 1.0), 45), 8: S(s8, (7.4, -1.2, 3.1), (-.6, -.05, 1.75), 38), 9: S(s9, (5.6, 0, 2.3), (-.4, 0, .65), 45),
    10: S(s10, (4.6, -.1, 1.4), (0, .05, .92), 45), 11: S(s11, (5.8, .2, 1.5), (0, .15, 1.22), 42), 12: S(s12, (1.6, -8.2, 1.25), (-.75, -.05, 1.55), 37, sun=(.45, -.7, .55)),
    13: S(s13, (5.6, 1.4, 2.0), (-.6, .05, 1.0), 40), 14: S(s14, (4.0, -.5, 1.3), (0, .05, 1.03), 45), 15: S(s15, (4.4, .4, 1.25), (0, .15, 1.05), 45),
    16: S(s16, (3.9, 0, 1.0), (0, .02, 1.12), 43), 17: S(s17, (4.4, -1.1, 2.15), (-1.5, .15, 1.15), 32), 18: S(s18, (7.0, 0, 2.3), (-.6, 0, 1.35), 40),
    19: S(s19, (5.6, 0, 1.35), (0, 0, 1.12), 42), 20: S(s20, (5.8, -.2, .8), (0, .15, 1.95), 38, roll=-8),
}
