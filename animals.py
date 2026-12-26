"""Original animal cast. A row specifies its rig, palette, features and search terms."""

from dataclasses import dataclass
from math import cos, sin, pi


@dataclass(frozen=True)
class Animal:
    group: str
    name: str
    hindi: str
    alias: str
    face: str
    ear: str
    fur: str
    light: str
    features: tuple[str, ...]


# Use '_' in compound names. Additional rows automatically join the cast picker,
# director, renderer and API. Run make_cast.py after adding rows for new previews.
CATALOG = """
[Farm]
buffalo भैंस bhains tara round 49445a fb9e86
cow गाय gai calf side fff0d0 f6a697 patches horns
bull बैल bail calf side 814233 d79474 horns tuft
ox सांड saand calf side b6b6b9 f2c39e longhorn
goat बकरी bakri calf floppy e7c493 fdebd3 beard slimhorn
sheep भेड़ bhed calf side 694b50 f6cbad wool
ram मेढ़ा medha calf side b89069 ffdfbc wool curlhorn
pig सूअर suar pig triangle f58691 ffc1bf
horse घोड़ा ghoda long upright b25430 fbc994 blaze crest
donkey गधा gadha long tall 919099 f9ebe3 crest
mule खच्चर khacchar long tall 694638 e8caa0 blaze
camel ऊँट oont long rounded d99848 ffe0a9 tuft
llama लामा lama long upright e5a363 ffecc8 wool
alpaca अल्पाका alpaka soft upright fff0cc f8bb92 wool
[Pets]
dog कुत्ता kutta dog floppy d4843d ffe5b6 blaze
puppy पिल्ला pilla dog fold ffc166 fff2cc patch
cat बिल्ली billi cat triangle e98a38 fff3d8 tabby
kitten बिलौटा bilauta cat triangle 9995b1 fff2e1 blaze
rabbit खरगोश khargosh bunny tall fff6e6 f2c0bd
hamster हैम्स्टर hamster soft rounded eb9954 fff3dd blaze
guinea_pig गिनीपिग guineapig soft fold f2c163 fff2d2 patches
mouse चूहा chuha mouse disc 9990ad fce1ca
rat मूषक mushak mouse rounded 6b6575 f1d0b6
ferret फेरेट ferret dog rounded c3926b fff0cb mask
husky हस्की husky dog triangle 575975 e9f0ff blaze cheeks
pug पग pug dog fold e1af77 544247 mask
dalmatian डालमेशियन dalmatian dog floppy fbf4e2 f8e2cf spots
[Safari]
lion शेर sher cat rounded f8ac32 ffe4ab mane
lioness शेरनी sherni cat rounded e89a3c fff0ba cheeks
tiger बाघ bagh cat rounded f58129 fff3d3 stripes cheeks
white_tiger सफेदबाघ safedbagh cat rounded f7f5ef d3ddeb stripes cheeks
leopard तेंदुआ tendua cat rounded ecaa46 ffe5ad spots
cheetah चीता cheeta cat rounded fbc252 ffe8bf spots tears
jaguar जगुआर jaguar cat rounded e78c3b ffd694 rosettes cheeks
panther पैंथर blackpanther cat rounded 292742 665882
hyena लकड़बग्घा lakadbaggha dog disc be814e 684136 spots crest
elephant हाथी haathi trunk fan 859bc6 b9c9e6 tusks
giraffe जिराफ jiraf long side fbc043 ffe2a5 patches ossicones
zebra ज़ेब्रा zebra long upright f7f0de 5b5260 stripes crest
rhino गैंडा gainda calf side 8592a0 bbcbd3 nosehorn
hippo दरियाईघोड़ा daryai calf rounded 9985a2 d8a0a4 tusks
wildebeest विल्डबीस्ट wildbeest long side 746363 53464b longhorn beard
gazelle चिंकारा chinkara long side e2a065 ffe5ad slimhorn blaze
antelope मृग mrig calf side a95e36 fcf3d4 spiral
[Jungle]
monkey बंदर bandar ape disc 9b5232 ffc188 tuft
chimpanzee चिंपैंजी chimp ape disc 493736 f6ab82
gorilla गोरिल्ला gorilla ape rounded 403a50 928790 cheeks crest
orangutan वनमानुष vanmanush ape rounded d05320 f2af7e mane
panda पांडा panda soft rounded fdf8e9 fdebd1 mask
red_panda लालपांडा redpanda soft triangle ba4525 ffeac5 mask cheeks blaze
bear भालू bhalu soft rounded 7a452f e3a875
sloth स्लॉथ sloth soft none 99664a f8deae mask
lemur लीमर lemur mouse upright 959198 fdf9e9 mask cheeks
koala कोआला koala koala disc 9babc1 e9e9f4 fluff
kangaroo कंगारू kangaroo dog tall c68440 ffdbac
tapir टैपिर tapir long rounded 534553 b6aca1 blaze
bat चमगादड़ chamgadar mouse triangle 504264 de95a3 wings
[Woodland]
deer हिरण hiran long side cd7232 fff1cd antlers spots
reindeer रेनडियर reindeer long side 976042 ffdeb2 antlers rednose
moose मूस moos long rounded 804531 bf8567 antlers
fox लोमड़ी lomdi dog triangle f66220 fff3da cheeks
wolf भेड़िया bhediya dog triangle 7e849c ffeccb cheeks mask
jackal सियार siyar dog upright c07c33 ffdbad mask
raccoon रैकून raccoon soft triangle 92909a ffeccd mask
squirrel गिलहरी gilhari bunny upright b75225 ffe6b8 tuft
chipmunk चिपमंक chipmunk bunny rounded b56930 ffdbb1 stripes
beaver बीवर beaver bunny rounded 854027 e3a86a
badger बिज्जू bijju dog rounded 444053 e3e6ed blaze
hedgehog हेजहॉग hedgehog mouse rounded a25732 ffd7ac spines
porcupine साही saahi mouse rounded 6f4d40 ffce99 spines
boar जंगलीसूअर junglisuar pig triangle 6f4338 eb9b77 tusks crest
polar_bear ध्रुवीयभालू dhruviya soft rounded e9f4fe fafafa
snow_leopard हिमतेंदुआ himtendua cat rounded c7cdd8 f9f4ef spots cheeks
arctic_fox हिमलोमड़ी himlomdi dog triangle eef6ff c0d3ed cheeks
[Birds]
parrot तोता tota beak none 5aba37 f55021 crest
peacock मोर mor beak none 116bbf ffd24b crown fan
owl उल्लू ullu beak triangle 956246 ffb226 mask
eagle चील cheel beak none f6f1d9 f7a519 cheeks
pigeon कबूतर kabutar beak none 8292b5 ffa963 bib
sparrow गौरैया gauraiya beak none bb8457 563939 mask
crow कौआ kauwa beak none 373751 676582
duck बत्तख batakh bill none f7e9bf ff972b tuft
duckling बत्तखबच्चा duckling bill none ffe14d ff8521 tuft
swan हंस hans bill none fffff5 f57924 mask
goose कलहंस kalhans bill none b6c1d2 f5a123
hen मुर्गी murgi beak none f6d5a2 f9ac27 comb
rooster मुर्गा murga beak none f8ead7 f7a421 comb bib
chick चूजा chuza beak none ffda3e ff8c26 tuft
penguin पेंगुइन penguin beak none 242e49 ff9432 bib
flamingo फ्लेमिंगो flamingo bill none f78ba7 373249 tuft
toucan टूकन toucan bill none 353343 ffad26 bib
macaw मकाओ macaw beak none df3633 f9d894 bib
woodpecker कठफोड़वा kathphodwa beak none 32364a f3ac47 crest
kingfisher रामचिरैया ramchiraiya beak none 007cb0 f76a33 bib
[Water]
fish मछली machhli fish none f99524 ffd371 fins
clownfish जोकरमछली clownfish fish none f76e29 ffb45f fins blaze
shark शार्क shark fish none 547fab e3edfa dorsal
dolphin डॉल्फिन dolphin long none 54a9d4 d9f5ff dorsal
whale व्हेल whale fish none 3c6096 9cd7ef spout
seal सील seal cat none a3b8c6 e2edf1
walrus वालरस walrus cat none 95523c e8ad7d tusks
otter ऊदबिलाव oodbilav soft rounded 955535 f3bc75
octopus ऑक्टोपस octopus fish none b453b3 f798c7 tentacles
squid स्क्विड squid fish none f07083 ffbed4 tentacles fins
crab केकड़ा kekda fish none ec4b2c ffa347 claws
turtle कछुआ kachua lizard none 79ba48 dff17e shell
sea_lion समुद्रीसिंह sealion soft none 755344 e5b98d
[Reptiles]
crocodile मगरमच्छ magarmachh reptile none 509449 a8d862 ridges
alligator एलिगेटर alligator reptile none 406c53 9fbe65 ridges tusks
frog मेंढक mendhak frog none 62c535 ddf582
toad भेक bhek frog none 948c48 e7d76b spots
snake साँप saanp lizard none 5aaf46 f5dd7e coils
cobra नाग naag lizard none c78333 ffda8c coils hood
chameleon गिरगिट girgit lizard none 89d744 caf18e crest spots
lizard छिपकली chhipkali lizard none 48be91 cef6a7 spots
iguana इगुआना iguana lizard none 439a78 cce970 ridges
dinosaur डायनासोर dinosaur reptile none 3fb6a8 d6f4a9 ridges spots
triceratops ट्राइसेराटॉप्स triceratops reptile none 789ecd f5dbb8 frill horns nosehorn
[Minibeasts]
bee मधुमक्खी madhumakkhi bug none f8bb33 ffe391 antenna wings bands
butterfly तितली titli bug none cb65a6 ffc2d4 antenna wings
ladybug गुबरैला ladybug bug none 38334b fda47f antenna shell
ant चींटी cheenti bug none c25436 ffa583 antenna
spider मकड़ी makdi bug none 754b99 e48abc legs
snail घोंघा ghongha bug none b5ce47 ffe490 antenna shell
dragonfly व्याधपतंग dragonfly bug none 43c4c7 c1ffe2 antenna wings
caterpillar इल्ली illi bug none 7dc746 ffd97a antenna bands
"""

ANIMALS = {}
for row in CATALOG.strip().splitlines():
    if row.startswith("["):
        group = row[1:-1]
        continue
    key, hindi, alias, face, ear, fur, light, *features = row.split()
    ANIMALS[key] = Animal(
        group, key.replace("_", " ").title(), hindi, alias, face, ear, fur, light, tuple(features)
    )


def cast_options():
    return {k: dict(name=a.name, group=a.group, hindi=a.hindi, alias=a.alias) for k, a in ANIMALS.items()}


DARK = "322534"
MILK = "ffebcc"
PINK = "ed8583"
COATS = ("098678", "e8533c", "5265c7", "8b3fb9", "275fa4", "e08a1c")


def costume(kind):
    return COATS[sum(map(ord, kind)) % len(COATS)]


def ears(h, a, d, beat):
    if a.ear == "none":
        return
    x, y, w, hgt, tilt = {
        "rounded": (0.633, 0.639, 0.258, 0.265, 0.53),
        "disc": (0.789, 0.505, 0.397, 0.388, 0.55),
        "tall": (0.376, 1.025, 0.225, 0.587, 0.25),
        "upright": (0.516, 0.799, 0.216, 0.379, 0.46),
        "triangle": (0.579, 0.673, 0.31, 0.402, 0.54),
        "side": (0.88, 0.351, 0.365, 0.182, 0.0),
        "fan": (0.836, 0.093, 0.53, 0.706, 0.13),
        "floppy": (0.804, 0.058, 0.244, 0.583, 0.21),
        "fold": (0.751, 0.358, 0.269, 0.34, 0.45),
    }[a.ear]
    outer = DARK if ("mask" in a.features and a.face == "soft") or a.ear in ("floppy", "fold") else a.fur
    inner = "ee9991" if a.ear not in ("floppy", "fold") else "91502f"
    ear = h.joint((d * x, y, -0.055), (0, 0.12 * d, -d * (tilt + 0.13 * beat)))
    if a.ear in ("triangle", "upright"):
        for i in range(11):
            r = 1 - i * 0.087
            ear.ball((0, hgt * (i / 7 - 0.27), 0), (w * r, hgt * 0.44 * r, 0.18 * r), outer)
            if i < 9:
                ear.ball(
                    (0, hgt * (i / 7 - 0.31), 0.104 * r), (0.64 * w * r, hgt * 0.32 * r, 0.115 * r), inner
                )
    else:
        ear.ball((0, 0, 0), (w, hgt, 0.205), outer, power=0.77 if a.ear == "fan" else 1.0)
        ear.ball((0, 0, 0.076), (w * 0.715, hgt * 0.77, 0.16), inner)
        if "fluff" in a.features:
            for i in range(10):
                ear.ball((0.35 * cos(i * 0.63), 0.345 * sin(i * 0.63), 0), 0.108, a.fur)


def crown(h, a, d):
    f = a.features
    for i in range(5):
        if "stripes" in f or "tabby" in f:
            h.ball(
                (d * (0.703 - 0.015 * i), 0.28 - 0.14 * i, 0.382),
                (0.218, 0.042, 0.059),
                "763421" if "tabby" in f else DARK,
                (0, d * 0.64, -d * (0.4 - 0.18 * i)),
            )
        if "spots" in f or "rosettes" in f or "patches" in f:
            x = 0.64 + 0.059 * cos(3 * i)
            y = 0.34 - 0.138 * i
            z = 0.766 * max(0.003, 1 - (x / 0.838) ** 2 - (y / 0.877) ** 2) ** 0.5
            r = 0.112 if "patches" in f else 0.048 + 0.019 * sin(i * 8)
            h.ball(
                (d * x, y, z), (r, r * 0.83, 0.042), "8f4423" if a.fur == "fbc043" else DARK, (0, d * 0.72, 0)
            )
            if "rosettes" in f:
                h.ball((d * x, y, z + 0.022), (0.031, 0.03, 0.031), a.fur)
    if "antlers" in f:
        for start, end, r in [
            ((0.35, 0.599, 0), (0.593, 1.05, 0), 0.08),
            ((0.593, 1.03, 0), (0.489, 1.38, 0), 0.056),
            ((0.571, 1.0, 0), (0.92, 1.24, 0), 0.058),
            ((0.418, 0.75, 0), (0.831, 0.923, 0), 0.065),
            ((0.796, 0.89, 0), (0.904, 1.028, 0), 0.049),
        ]:
            h.link((d * start[0], *start[1:]), (d * end[0], *end[1:]), r, "673e30")
    if "ossicones" in f:
        h.link((d * 0.308, 0.685, 0), (d * 0.385, 1.155, 0.01), 0.097, a.fur)
        h.ball((d * 0.385, 1.16, 0.014), 0.129, "874027")
    if "curlhorn" in f:
        for i in range(26):
            angle = 4.72 * i / 25
            h.ball(
                (d * (0.778 + 0.254 * sin(angle)), 0.32 + 0.301 * cos(angle), 0.211 + i * 0.007),
                0.178 - 0.0044 * i,
                "af713f",
            )
    for key in ("horns", "longhorn", "slimhorn", "spiral"):
        if key in f:
            for i in range(16):
                u = i / 15
                x = 0.414 + (0.633 if key == "longhorn" else 0.29) * sin(u * 1.92)
                if key == "spiral":
                    x += 0.06 * sin(8 * u)
                h.ball(
                    (d * x, 0.595 + (0.79 if key in ("slimhorn", "spiral") else 0.48) * u**1.41, -0.112 * u),
                    0.155 - 0.134 * u,
                    "714432" if "slimhorn" in f else "e9b778" if i < 9 else MILK,
                )
    if "antenna" in f:
        h.link((d * 0.225, 0.673, 0), (d * 0.43, 1.1, 0), 0.03, DARK)
        h.ball((d * 0.43, 1.109, 0), 0.091, a.light)
    if "crown" in f:
        h.link((d * 0.048, 0.67, 0), (d * 0.175, 1.055, 0), 0.023, DARK)
        h.ball((d * 0.176, 1.105, 0), (0.078, 0.114, 0.058), "23b692")


def markings(h, a, kind):
    f = a.features
    if "mane" in f or "frill" in f or "spines" in f:
        for i in range(18):
            b = i * 2 * pi / 18
            h.ball(
                (0.849 * sin(b), 0.096 + 0.833 * cos(b), -0.266),
                (0.247, 0.44 if "spines" in f else 0.373, 0.26),
                ("9c3517", "c3501c", "ad431a")[i % 3]
                if "mane" in f
                else a.light
                if "frill" in f
                else "653d32",
                (0, 0, -b),
                material=11,
            )
    if "wool" in f:
        for i in range(13):
            b = i * 0.32 - 1.92
            h.ball((0.76 * sin(b), 0.74 * cos(b), 0.17), 0.217, "fff5d9")
        for i in range(5):
            h.ball(((i - 2) * 0.17, 0.69 + 0.031 * cos(i), 0.466), 0.18, "fff5d9")
    if "tuft" in f or "crest" in f or "comb" in f or "ridges" in f:
        accent = (
            "dd322d"
            if "comb" in f or kind == "woodpecker"
            else a.light
            if "ridges" in f
            else "512b26"
            if "crest" in f
            else a.fur
        )
        for i in range(5):
            h.ball(
                (0.056 * (i - 2), 0.78 + 0.052 * sin(i), 0.432 - 0.232 * i),
                (0.127, 0.255, 0.167),
                accent,
                (0.1, 0.1, -0.37),
                material=11,
            )
    if "blaze" in f:
        h.ball((0, 0.382, 0.562), (0.138, 0.441, 0.145), MILK, (-0.55, 0, 0))
    for d in (-1, 1):
        if "stripes" in f or "tabby" in f:
            for i in range(2):
                h.ball(
                    (d * (0.061 + 0.177 * i), 0.641, 0.519),
                    (0.045, 0.195, 0.038),
                    "843919" if "tabby" in f else DARK,
                    (-0.782, 0, -0.31 * d),
                )
        if "spots" in f or "patches" in f or "rosettes" in f:
            for i in range(3):
                h.ball(
                    (0.17 * d * i, 0.63 + 0.044 * cos(i), 0.503 - 0.025 * i),
                    (0.078, 0.108, 0.068) if "patches" in f else (0.048, 0.052, 0.046),
                    "93422c" if kind == "giraffe" else DARK,
                )
        if "cheeks" in f:
            for i in range(3):
                h.ball(
                    (d * (0.636 - 0.051 * i), -0.263 - 0.1 * i, 0.192),
                    (0.31, 0.124, 0.25),
                    a.light,
                    (0, 0.26 * d, -0.42 * d),
                )
        if "mask" in f or "patch" in f and d < 0 or a.face == "ape" or kind in ("penguin", "macaw"):
            tint = a.light if a.face == "ape" else MILK if kind in ("owl", "penguin", "macaw") else DARK
            h.ball((d * 0.329, 0.068, 0.553), (0.346, 0.406, 0.183), tint, (-0.08, 0.355 * d, -0.393 * d))
        if "tears" in f:
            h.ball((0.329 * d, -0.218, 0.686), (0.045, 0.207, 0.033), DARK, (0, 0, 0.34 * d))
    if "beard" in f:
        h.ball((0, -0.737, 0.47), (0.206, 0.26, 0.152), a.light)
    if "spout" in f:
        for d in (-1, 1):
            for i in range(6):
                h.ball((d * 0.022 * i * i, 0.78 + 0.153 * i - 0.027 * i * i, 0), 0.066 - 0.005 * i, "6cddff")


def muzzle(h, a, kind, beat, t):
    f = a.features
    typ = a.face
    bird = typ in ("beak", "bill")
    no_nose = bird or typ in ("fish", "bug", "lizard", "frog", "trunk")
    length = {
        "long": 0.425,
        "reptile": 0.455,
        "bill": 0.431,
        "beak": 0.353,
        "cat": 0.246,
        "trunk": 0.252,
    }.get(typ, 0.285)
    w = {
        "calf": 0.548,
        "long": 0.456,
        "reptile": 0.587,
        "frog": 0.627,
        "beak": 0.37,
        "bill": 0.537,
        "bug": 0.417,
        "fish": 0.447,
    }.get(typ, 0.484)
    y = -0.392 if not bird else -0.353
    height = 0.245 if bird or typ in ("fish", "bug", "frog") else 0.315
    h.ball(
        (0, y, 0.672),
        (w, height, length),
        a.light,
        power=0.74 if typ in ("bill", "calf", "long", "reptile") else 0.92,
        material=13,
    )
    z = length + 0.645
    if not no_nose:
        if typ in ("long", "calf", "pig", "reptile"):
            if typ == "pig":
                h.ball((0, -0.194, z), (0.228, 0.141, 0.11), PINK)
            for d in (-1, 1):
                h.ball(
                    (d * (0.091 if typ == "pig" else 0.169), -0.192, z + (0.10 if typ == "pig" else -0.059)),
                    (0.045, 0.059, 0.038) if typ == "pig" else (0.065, 0.053, 0.053),
                    DARK,
                    (0, d * 0.39, 0.39 * d),
                )
        else:
            r = 0.118 if typ == "cat" else 0.064 if typ == "ape" else 0.143
            h.ball(
                (0, -0.196, z - 0.019),
                (r, 0.164 if typ == "koala" else 0.09, 0.082),
                "e04449"
                if "rednose" in f
                else PINK
                if kind in ("cat", "kitten", "rabbit", "mouse")
                else DARK,
                power=0.78,
                material=3,
            )
    if typ in ("cat", "mouse", "bunny"):
        for d in (-1, 1):
            for i in range(3):
                h.ball(
                    (d * (0.227 + i * 0.053), -0.303 + 0.032 * (i % 2), z - 0.034 - 0.019 * i),
                    0.015,
                    "81403f",
                )
                h.link(
                    (0.325 * d, -0.322 - 0.05 * i, z - 0.061),
                    (0.752 * d, -0.238 - 0.133 * i, z - 0.11),
                    0.008,
                    "633d42",
                )
    if typ == "trunk":
        # A raised, curved trunk keeps the moving lower lip visible.
        for i in range(23):
            u = i / 22
            h.ball(
                (0.657 * u, -0.173 - 0.11 * sin(pi * u) + 0.203 * u * u, 0.733 + 0.344 * sin(2.1 * u)),
                0.163 - 0.075 * u,
                a.fur,
            )
        h.ball((0.659, 0.036, 1.027), (0.103, 0.091, 0.099), a.fur)
        h.ball((0.67, 0.068, 1.111), 0.042, "494269")
    if "nosehorn" in f:
        for i in range(12):
            h.ball((0, -0.228 + 0.029 * i, z + 0.009 * i), 0.124 - 0.009 * i, MILK)
    if "tusks" in f:
        for d in (-1, 1):
            for i in range(12):
                u = i / 11
                h.ball(
                    (d * (0.366 + 0.172 * u), -0.388 - 0.344 * u + 0.221 * u * u, 0.825 + 0.162 * u),
                    0.081 - 0.005 * i,
                    MILK,
                )


def head(h, kind, blink, beat, worried, t, eyes):
    a = ANIMALS[kind]
    h.ball((0, 0.02, 0), (0.835, 0.875, 0.749), a.fur, power=0.96, material=9)
    for d in (-1, 1):
        ears(h, a, d, beat)
        crown(h, a, d)
    markings(h, a, kind)
    eyes(h, False, blink, beat, worried)
    muzzle(h, a, kind, beat, t)


def body(root, kind, t, beat):
    """Extra anatomy and movement for each rig. Return True to use the biped base."""
    a = ANIMALS[kind]
    f = a.features
    if "hood" in f:
        root.ball((0, -0.452, -0.279), (1.062, 1.09, 0.217), a.fur)
    if "fan" in f:
        for i in range(-9, 10):
            b = i * 0.226
            tail = root.joint((0, -1.47, -0.78), (0, 0, b), 1)
            tail.ball((0, 1.53, 0), (0.268, 1.386, 0.078), ("007674", "189e87")[i % 2])
            for j, color in enumerate(("e3a934", "11b9bf", "18357e")):
                tail.ball((0, 2.609, 0.052 + j * 0.024), (0.19 - j * 0.05, 0.245 - 0.053 * j, 0.041), color)
    if "shell" in f:
        color = "ec4326" if kind == "ladybug" else "9a502b" if kind == "snail" else "386945"
        root.ball((0, -1.62, -0.278), (0.91, 0.958, 0.479), color)
        for d in (-1, 1):
            for i in range(3):
                root.ball((d * (0.8 - 0.06 * abs(i - 1)), -1.91 + i * 0.303, -0.044), 0.076, DARK)
    if a.group == "Birds" or "wings" in f:
        for d in (-1, 1):
            wing = root.joint(
                (d * 0.459, -1.278, -0.188), (0, 0.17 * d, d * (0.49 + 0.29 * beat + 0.24 * sin(t * 4)))
            )
            if a.group == "Birds":
                for k in range(4):
                    wing.ball(
                        (d * k * 0.118, -0.511 + 0.046 * k, 0.146),
                        (0.161, 0.568, 0.173),
                        a.fur,
                        (0, 0, d * 0.128 * k),
                    )
            else:
                col = "584378" if kind == "bat" else "e84e6c" if kind == "butterfly" else "96e8f4"
                for k in (-1, 1):
                    wing.ball((d * 0.45, 0.49 * k, -0.21), (0.43, 0.687, 0.121), col, (0, 0, -d * 0.715 * k))
                    wing.ball(
                        (d * 0.54, 0.539 * k, -0.123), (0.225, 0.347, 0.09), a.light, (0, 0, -d * 0.715 * k)
                    )
    if "legs" in f or "claws" in f:
        for d in (-1, 1):
            for j in range(3):
                y = -1.45 - j * 0.276
                x = d * (1.18 - 0.079 * j)
                root.link((0, y, -0.06), (x, y + 0.261, 0), 0.067, a.fur)
                root.link(
                    (x, y + 0.261, 0), (x + 0.15 * d, y - 0.166 + 0.109 * sin(t * 4 + j), 0), 0.065, a.fur
                )
            if "claws" in f:
                root.ball((1.118 * d, -0.914 + 0.091 * beat, 0.1), (0.281, 0.255, 0.232), a.fur)
    if "coils" in f:
        for i in range(7):
            root.ball(
                (0.143 * sin(i + 3 * t), -1.024 - 0.279 * i, -0.055),
                (0.444 + 0.046 * i, 0.358, 0.399),
                a.light if i % 2 else a.fur,
            )
        return False
    if "tentacles" in f:
        root.ball((0, -0.709, 0), (0.667, 0.648, 0.579), a.fur)
        for i in range(8):
            b = i * pi / 4
            for j in range(13):
                u = j / 12
                r = 0.374 + 0.867 * u
                root.ball(
                    (
                        r * cos(b),
                        -0.936 - 0.978 * u + 0.255 * u * sin(6 * u + t * 3 + i) + 0.116 * beat,
                        r * sin(b),
                    ),
                    0.174 - 0.107 * u,
                    a.fur,
                )
        return False
    if "dorsal" in f or "fins" in f:
        for d in (-1, 1):
            root.ball(
                (d * 0.847, -0.469, 0.0),
                (0.36, 0.142, 0.108),
                a.light,
                (0, 0, d * (0.47 + 0.235 * sin(6 * t))),
            )
            root.ball(
                (d * 0.292, -1.48, -0.45), (0.371, 0.161, 0.124), a.fur, (0, 0, d * (0.45 + 0.3 * beat))
            )
        root.ball((0, -0.837, -0.214), (0.533, 0.626, 0.45), a.fur)
        root.ball((0, 0.763, -0.25), (0.187, 0.487, 0.143), a.fur, (0, 0, 0.48))
        return False
    if a.group == "Birds":
        root.ball((0, -1.53, 0), (0.679, 0.969, 0.47), a.fur)
        root.ball((0, -1.59, 0.223), (0.532, 0.784, 0.321), MILK if "bib" in f else a.light)
        for d in (-1, 1):
            foot = (d * 0.254, -2.716 + 0.079 * sin(6 * t) * beat * d, 0.101)
            root.link((d * 0.224, -2, 0), foot, 0.092, "ec7823")
            root.ball(foot, (0.217, 0.119, 0.339), "f69331")
        return False
    if "bands" in f:
        for i in range(5):
            root.ball((0, -1.135 - 0.227 * i, -0.09), (0.714, 0.188, 0.539), a.fur if i % 2 else DARK)
    if kind in (
        "fox",
        "squirrel",
        "cat",
        "tiger",
        "lion",
        "raccoon",
        "monkey",
        "dog",
        "wolf",
        "red_panda",
        "chipmunk",
        "lemur",
    ):
        for i in range(14):
            u = i / 13
            r = 0.112 if kind not in ("squirrel", "fox", "red_panda", "raccoon") else 0.221
            root.ball(
                (0.293 + 0.844 * sin(u * 1.89) + 0.083 * sin(t * 3 + u * 3), -2.211 + 1.062 * u * u, -0.46),
                r,
                a.light
                if u > 0.84
                else DARK
                if kind in ("raccoon", "lemur", "tiger") and i % 5 < 2
                else a.fur,
            )
    return True
