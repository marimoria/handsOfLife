"""
constants.py
Project-wide constants: window settings, color palette, word banks,
L-system rules, and ASCII art assets.
"""

# Window / Simulation
WIDTH: int = 1280
HEIGHT: int = 720
FPS: int = 60

MAX_SEG: int = 350
MAX_BERRY: int = 150
CAM_R_MIN: float = 1.2
CAM_R_MAX: float = 5.0
L_ANG: float = 25.0  # L-system branching angle (degrees)

# Color Palette
C_BLUE: tuple = (76, 93, 215)
C_PURP: tuple = (38, 11, 104)
C_MAG: tuple = (194, 49, 201)
C_DARK: tuple = (29, 2, 37)
C_LBLU: tuple = (104, 162, 235)
C_WHITE: tuple = (245, 245, 255)
C_NEON_G: tuple = (57, 255, 20)
C_NEON_R: tuple = (255, 30, 80)
C_BG: tuple = (12, 10, 18, 190)

RAINBOW: list[tuple] = [
    (255, 0, 100),
    (255, 150, 0),
    (255, 255, 0),
    (0, 255, 100),
    (0, 150, 255),
    (150, 0, 255),
]

# Word Banks
LIFE_WORDS: list[str] = [
    "life",
    "born",
    "breath",
    "joy",
    "love",
    "play",
    "hope",
    "dream",
    "laugh",
    "feel",
    "soul",
    "body",
    "touch",
    "light",
    "warmth",
    "dance",
    "song",
    "home",
    "grow",
    "bond",
    "trust",
    "bliss",
    "peace",
    "thrive",
    "heart",
    "mind",
    "rise",
    "spark",
    "bloom",
    "youth",
    "smile",
    "taste",
    "see",
    "hear",
    "move",
    "create",
]

DEATH_WORDS: list[str] = [
    "age",
    "slow",
    "tired",
    "grey",
    "ache",
    "fade",
    "scar",
    "time",
    "sorrow",
    "wither",
    "hollow",
    "brittle",
    "frail",
    "old",
    "cough",
    "thin",
    "cold",
    "alone",
    "loss",
    "grief",
    "bitter",
    "rust",
    "dust",
    "numb",
    "shadow",
    "dusk",
    "sigh",
    "pale",
    "bones",
    "husk",
    "still",
    "ash",
    "dark",
    "void",
    "decay",
    "final",
]

# Word definitions shown in the Lexicon Panel.
# Each entry: (short_definition, life_or_death_tag)
WORD_LORE: dict[str, tuple[str, str]] = {
    # LIFE
    "life": ("the condition of growth & response", "LIFE"),
    "born": ("the moment existence begins", "LIFE"),
    "breath": ("first & last act of the living", "LIFE"),
    "joy": ("peak resonance of the soul", "LIFE"),
    "love": ("entanglement beyond logic", "LIFE"),
    "bloom": ("expansion at optimal conditions", "LIFE"),
    "heart": ("pulse generator of the organism", "LIFE"),
    "soul": ("non-biological signal signature", "LIFE"),
    "grow": ("iterate toward higher complexity", "LIFE"),
    "spark": ("the ignition event", "LIFE"),
    "hope": ("forward-error-correction module", "LIFE"),
    "mind": ("emergent pattern in neural lattice", "LIFE"),
    # DEATH
    "decay": ("entropy wins; structure dissolves", "DEATH"),
    "fade": ("signal attenuation over time", "DEATH"),
    "void": ("null state -- absence of data", "DEATH"),
    "ash": ("residue after combustion cycle ends", "DEATH"),
    "sorrow": ("grief.exe -- unresolved memory leak", "DEATH"),
    "rust": ("oxidation of once-vital structure", "DEATH"),
    "dust": ("terminal fragmentation of matter", "DEATH"),
    "alone": ("disconnected node -- no peer signal", "DEATH"),
    "shadow": ("light occluded; warmth blocked", "DEATH"),
    "wither": ("resource starvation cascade", "DEATH"),
    "grief": ("loss-response loop with no exit", "DEATH"),
    "final": ("last packet transmitted", "DEATH"),
}

# L-System Rules
RULES: dict[str, list[tuple[str, float]]] = {
    "X": [
        ("F[+X][-X]FX", 0.40),
        ("F[-X]FX", 0.05),
        ("F[+X]FX", 0.05),
        ("F[++X][-X]FX", 0.10),
        ("F[+X][--X]FX", 0.10),
        ("F[+X][-X]FA", 0.15),
        ("F[+X][-X]FB", 0.15),
    ],
    "F": [("FF", 0.85), ("FFF", 0.05), ("F", 0.10)],
}

# ASCII Art Assets
ASCII_LIFE: list[list[str]] = [
    [
        "  ,d88b.d88b,  ",
        "  88888888888  ",
        "  `Y8888888Y'  ",
        "    `Y888Y'    ",
        "      `Y'      ",
    ],
    [
        '   _,-=""-._   ',
        "  / \\_/ \\_/ \\  ",
        "  >_/_/_\\_\\_<  ",
        '   `""---..."  ',
        "               ",
    ],
]

ASCII_DEATH: list[list[str]] = [
    [
        "     .---.     ",
        "    / o o \\    ",
        "    | \\_/ |    ",
        "    `-----'    ",
        "    _|___|_    ",
    ],
    [
        "   .-----.     ",
        "   \\     /     ",
        "    `>-<'      ",
        "   /     \\     ",
        "   `-----'     ",
    ],
]