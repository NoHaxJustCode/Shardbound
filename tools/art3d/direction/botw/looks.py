def L(name, **k):
    base = dict(name=name, mode="soft", shade="8f8ab0", lit="fff6ea", key=[.6, -.45, .66], sky=[(0, "8fbce0"), (.65, "d6e8ee"), (1, "eee6d6")], vig=.2)
    return {**base, **k}

LOOKS = {
    1: L("Flat poster", mode="hard", shade="c9b4c8", lit="ffffff", sky=[(0, "f4d35e"), (1, "f4d35e")], sun=(1060, 360, 270, "fbf1d3"),
         pal=["1b1f3b", "2a9d8f", "f1e9d8", "e8573f", "f2b5a0", "8a5a44", "e9c46a", "9aa0b0"], recolor={10: "e8573f"}, vig=0),
    2: L("Minimalist shapes", mode="hard", shade="a58fb4", lit="ffffff", sky=[(0, "8ecfc9"), (1, "f6d8c4")], sun=(430, 250, 95, "fff4e0"),
         pal=["3d3a5c", "f08a5d", "f9d9b7", "b85c6b", "8fb8ad", "e8c39e", "6b4e5e", "d8d3da"], recolor={10: "ecd3bd"}, vig=.05),
    3: L("Detailed anime", mode="cel", shade="9a8fc4", lit="fffaf2", line=1, inner=True, colline=True, thin=.6, sky=[(0, "1c1840"), (1, "4a3c78")],
         rim=[("5cc8ff", 1, .9), ("ffb45a", -1, .45)], blade="49b8ff", sparks=(150, "9fd8ff"), bloom=.9, dof=(6.5, 8), vig=.4, sat=1.1),
    4: L("Chibi cartoon", mode="hard", shade="b7a6d6", lit="ffffff", line=3, inner=True, thin=1, sky=[(0, "5fc3ff"), (1, "d9f4ff")], clouds="ffffff", hard=True,
         sat=1.3, con=1.06, vig=0, sparks=(24, "fff2a0"), noleaf=False),
    5: L("Comic book", mode="hard", shade="6a5a9a", lit="fff4d8", line=4, inner=True, thin=1, sky=[(0, "f04a3a"), (1, "ffc23d")], halftone=True, speed=True,
         sat=1.3, con=1.15, vig=.1, arc=("ffffff", 150, 385)),
    6: L("Soft painted anime", mode="soft", shade="8f97c8", lit="fff0d8", paint=.14, line=.5, colline=True, la=.6, sky=[(0, "6fa8dc"), (.6, "cfe6ee"), (1, "f6e9cc")],
         clouds="fffaf0", fog=(8, 9, .65, "c4d8e2"), dof=(9, 7), rim=[("fff0c0", -1, .5)], bloom=.9, sat=1.12, vig=.15),
    7: L("Manga ink", mode="hard", shade="707070", lit="ffffff", line=2, inner=True, thin=.9, wobble=7, sky=[(0, "f4f4f4"), (.5, "d0d0d0"), (1, "f0f0f0")],
         manga=True, speed=True, vig=0),
    8: L("Low-poly adventure", shade="7a82b4", lit="fff3da", lo=.25, hi=.9, fog=(9, 14, .55, "bcd8e6"), sky=[(0, "7fc0ea"), (1, "e8f4ea")],
         clouds="ffffff", hard=True, sat=1.12, vig=.15),
    9: L("Low-poly dusk", shade="3d3c78", lit="c79ab0", gain=.92, fog=(8, 12, .7, "3a2f5e"), sky=[(0, "141238"), (.5, "4b3670"), (1, "e08a6a")],
         stars=260, bloom=1.4, sat=1.05, vig=.45, warm=True, sparks=(36, "ffb45a")),
    10: L("Smooth stylised 3D", shade="7d86b8", lit="fff4e2", lo=.2, hi=.95, ao=.2, sheen=.22, sky=[(0, "86bdee"), (1, "f2f1e2")], clouds="ffffff",
          fog=(7, 10, .5, "d4e6ee"), dof=(8, 11), rim=[("fff2cc", -1, .55)], bloom=.7, sat=1.1),
    11: L("Toy and clay", shade="b79cae", lit="fffaf0", lo=.15, hi=1.0, ao=.3, sheen=.45, paint=0, sky=[(0, "f6c9b8"), (1, "fdeedd")],
          fog=(9, 8, .5, "f8ddcc"), dof=(6.8, 16), sat=.95, con=.95, gain=1.04, vig=.12),
    12: L("Dark painted fantasy", shade="23244a", lit="c9b8d0", lo=.3, hi=.95, gain=.95, paint=.3, oil=True, sky=[(0, "07060f"), (.7, "1d2440"), (1, "2c2c48")],
          rim=[("ffb45a", -1, 1.0), ("5a8cff", 1, .7)], fog=(9, 8, .55, "1a2038"), bloom=1.5, sparks=(90, "ffa84a"), vig=.6, con=1.08, grain=.05),
    13: L("Chunky voxel", shade="8288bc", lit="fff4dc", lo=.25, hi=.9, ao=.25, sky=[(0, "6cb8f4"), (1, "d8efff")], clouds="ffffff", hard=True,
          sat=1.18, gain=1.04, vig=.1),
    14: L("Fine voxel", shade="59639a", lit="ffe6bc", lo=.25, hi=.92, ao=.4, sheen=.18, sky=[(0, "f2a66a"), (.6, "f7d9a8"), (1, "cfd9e0")],
          fog=(6, 9, .6, "e8c8a8"), dof=(5.6, 14), rim=[("ffd08a", -1, .8)], bloom=.8, sat=1.08, vig=.3),
    15: L("Voxel body, anime face", shade="5c5a9c", lit="e8e0ff", ao=.25, sky=[(0, "0b0c28"), (1, "2f2a5c")], stars=420, orb="5fe8ff", gbloom=.3,
          rim=[("5fe8ff", 1, .9), ("c08cff", -1, .7)], fog=(7, 10, .6, "1e1c44"), bloom=1.5, vig=.45, sat=1.1),
    16: L("Cel-shaded voxel", mode="hard", shade="8c80bc", lit="fffaf2", line=1.6, sky=[(0, "231c48"), (1, "55427e")],
          rim=[("7fd4ff", 1, .9)], blade="ffb04a", sparks=(90, "cfe4ff"), bloom=.9, sat=1.15, vig=.35, dof=(6.5, 7)),
    17: L("Voxel world, anime heroes", mode="soft", shade="8b8fc4", lit="fff5de", ao=.2, line=1, colline=True, la=.9, inner=False,
          sky=[(0, "62aef0"), (1, "d6eeff")], clouds="ffffff", hard=True, fog=(9, 12, .45, "cfe6fa"), sat=1.15, vig=.12),
    18: L("Anime heroes, voxel boss", mode="cel", shade="6d67a6", lit="fff0d4", line=1.2, colline=True, sky=[(0, "2a1f4a"), (.5, "a8476a"), (1, "f7a866")],
          fog=(9, 11, .55, "a86a7a"), rim=[("ffb060", -1, .9)], bloom=1.4, sparks=(70, "ffc070"), sat=1.1, vig=.35, dof=(10.5, 8)),
    19: L("Chibi voxel", shade="a99ccc", lit="fffdf4", lo=.2, hi=.9, sky=[(0, "8ee0ff"), (1, "fff1f6")], clouds="ffffff", hard=True,
          sat=1.28, gain=1.03, vig=0, bloom=.6),
    20: L("Voxel with anime effects", shade="3a3f86", lit="b9c4ff", ao=.2, sky=[(0, "050720"), (.7, "1c2a66"), (1, "4a3a80")], stars=600,
          blade="6fd8ff", arc=("8fe4ff", 140, 290), sparks=(170, "bfe8ff"), rim=[("5fe0ff", 1, 1.1), ("ff6fa8", -1, .8)], bloom=1.0, gbloom=.3, vig=.45, sat=1.12),
}


def B(name, **k):
    """the soft painterly open-world look"""
    base = dict(shade="7187a6", lit="fff6de", lo=.4, hi=.66, gain=1.03, sky=[(0, "3d7fce"), (.45, "8fc2ea"), (.68, "dcecec"), (1, "f4ecd2")],
                haze=(14, 190, .82, "bcd9ea"), line=.6, colline=True, la=.55, charonly=True, rim=[("fff2c4", -1, .5)], bloom=.55, sat=1.08, vig=.14, faceflat=True)
    return L(name, **{**base, **k})


LOOKS.update({
    31: B("Close up", label=1, dof=(3.6, 12), cumulus=(3, [(330, 340, 210, 90), (1290, 260, 240, 100)]), rim=[("fff2c4", -1, .7)]),
    32: B("Fight", label=2, cumulus=(5, [(260, 210, 190, 70), (1330, 190, 230, 90)]), blade="bfefff", sparks=(40, "ffe7a8")),
    33: B("Town", label=3, cumulus=(8, [(520, 230, 200, 90), (1200, 200, 190, 80)])),
    34: B("Open land", label=4, cumulus=(2, [(170, 175, 170, 80), (760, 120, 120, 45), (1340, 160, 210, 95)]), haze=(18, 330, .82, "b6d3ea")),
})


LOOKS[35] = B("Open land, fuller", label=4, cumulus=(2, [(170, 175, 170, 80), (470, 260, 110, 42), (760, 120, 120, 45), (1090, 230, 90, 36), (1340, 160, 210, 95)]),
              haze=(22, 380, .8, "b6d3ea"), line=.45, la=.4)
