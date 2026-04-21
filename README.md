# Hands of Life

> _A tree made of words we associate plants with! Grows and dies within your hands :)_

---

## Description and Philosophy

**Hands of Life** is an interactive visual piece built in Python. It uses your webcam to track both hands and maps their gestures to the life cycle of a tree. Open your right hand slowly and the tree grows upward, branching outward, each segment carrying a word drawn from a bank of life-themed language. Reach full bloom and then close your fist slowly, and the tree begins to die. The colours shift, and every single word on every single branch changes.

This project was inspired by how we culturally view plants. Trees and flowers are a symbolism for basically everything. We grieve and celebrate with the same flowers, breathe and die with the same nature. How can we let something so beautiful, with its fragile balance, die in our hands so easily?

The central idea is that a tree built entirely from words becomes a living poem. During growth, the branches carry words like _breath_, _bloom_, _spark_, and _love_. During decay, those same branches carry _rust_, _hollow_, _ash_, and _void_.

There is no button to press and no menu to navigate. Your body is the only interface.

---

## Credits

Built by **Maria Amanda Devina**.

Heavily inspired by [@the.poet.engineer](https://www.instagram.com/the.poet.engineer/) at Instagram.

Dependencies:

- [Pygame](https://www.pygame.org/) - windowing, rendering, and the main event loop
- [OpenCV](https://opencv.org/) - webcam capture and frame processing
- [MediaPipe](https://developers.google.com/mediapipe) - real-time hand landmark detection (Google)
- [NumPy](https://numpy.org/) - array operations used internally by MediaPipe

Hand tracking model: `hand_landmarker.task` from the [MediaPipe Models repository](https://developers.google.com/mediapipe/solutions/vision/hand_landmarker).

---

## How to Run

### 1. Install dependencies

```bash
pip install pygame opencv-python mediapipe numpy
```

### 2. Download the hand tracking model

Run this once before the first launch. It downloads the ~1 MB MediaPipe model file into the project directory:

```bash
python download_tracker_model.py
```

If the download fails, the script prints the manual download URL and the exact path to save it to.

### 3. Launch

```bash
python word_tree.py
```

A 1280x720 window will open. If a webcam is detected, the camera feed appears as the background and hand tracking activates immediately. If no webcam is found or MediaPipe is not installed, the app runs in keyboard-only mode with a solid dark background. The tree still renders and all visuals work, but gesture control is unavailable.

### Controls

| Input                             | Action                      |
| --------------------------------- | --------------------------- |
| Right hand, open wide             | Grow the tree               |
| Right hand, close fist after peak | Trigger decay               |
| Left hand, move wrist left/right  | Orbit the tree horizontally |
| Left hand, move wrist up/down     | Adjust elevation angle      |
| Left hand, pinch thumb and index  | Zoom in/out                 |
| `Escape` or `Q`                   | Quit                        |

---

## File Structure

```
hands-of-life/
|-- word_tree.py               # Entry point and main game loop
|-- tree.py                    # L-system grammar and 3D tree geometry
|-- tracker.py                 # Webcam capture and hand landmark tracking
|-- rendering.py               # 3D projection, colour functions, drawing helpers
|-- overlay.py                 # All HUD widgets (title box, lexicon, bars, etc.)
|-- constants.py               # All constants, colours, word banks, ASCII art
|-- download_tracker_model.py  # One-time model downloader
|-- hand_landmarker.task       # MediaPipe hand model (downloaded by above script)
```

---

## How It Works

### L-Systems: How the Tree Is Generated

An L-system is a formal grammar, basically a set of rewriting rules that you apply over and over to a starting string. You start with one character called the **axiom**, and each time you apply the rules, each character gets replaced by a new sequence of characters. After several rounds of this, you end up with a very long string that encodes the full structure of a plant.

In this project, the axiom is the single character `X`. The rules are applied five times. Each character in the resulting string maps to a drawing instruction for a virtual cursor that moves around the screen:

| Character | What it does                                 |
| --------- | -------------------------------------------- |
| `F`       | Move forward and draw a branch               |
| `X`       | Do nothing (structural placeholder)          |
| `+`       | Turn left 25 degrees                         |
| `-`       | Turn right 25 degrees                        |
| `[`       | Save current position and start a sub-branch |
| `]`       | Return to the last saved position            |
| `A` / `B` | Place a flower here                          |

The `[` and `]` characters are what create the forking. Every time the cursor saves its position and goes off in a new direction, that becomes a new branch. When it hits `]`, it goes back to where it was and can fork again. This is how one trunk turns into many branches.

The rules are also **stochastic**, meaning each character has several possible replacements and one is chosen at random. This is what gives the tree an organic, non-symmetrical shape. The random seed is fixed though (42 and 43), so the tree always looks the same across runs.

Here are some tutorials I watched to understand this!

📺 **Watch:** [Introduction to L Systems: Generating Procedural Plants](https://www.youtube.com/watch?v=3Mu0--aGfqg)

📺 **Watch:** [Procedural Plant Generation with L-Systems by SimonDev](https://www.youtube.com/watch?v=feNVBEPXAcE)

---

### The Word Banks

Every branch segment gets assigned a word. The word is not randomly picked at display time. It is calculated from the branch's position in the tree using this formula:

```
word_index = (depth * 17 + segment_count * 3) % len(pool)
```

`depth` is how many forks deep the segment is from the trunk. `segment_count` is how many segments have been drawn so far. The constants 17 and 3 are offset values to stop words from repeating in obvious patterns. The result always lands on a specific word in the word bank, so the same branch always gets the same word.

There are two word banks defined in `constants.py`:

**LIFE_WORDS** (36 words): life, born, breath, joy, love, play, hope, dream, laugh, feel, soul, body, touch, light, warmth, dance, song, home, grow, bond, trust, bliss, peace, thrive, heart, mind, rise, spark, bloom, youth, smile, taste, see, hear, move, create

**DEATH_WORDS** (36 words): age, slow, tired, grey, ache, fade, scar, time, sorrow, wither, hollow, brittle, frail, old, cough, thin, cold, alone, loss, grief, bitter, rust, dust, numb, shadow, dusk, sigh, pale, bones, husk, still, ash, dark, void, decay, final

When the tree transitions from life to death, the same formula runs against `DEATH_WORDS` instead. The branch positions and angles stay exactly the same. Only the word at each position changes. A branch that said _bloom_ now says _hollow_.

---

### Hand Tracking

The project uses **MediaPipe**, a library made by Google, to detect your hands through the webcam in real time. It finds 21 specific points called landmarks on each hand: the wrist, every knuckle row, and every fingertip.

Three gestures are derived from those landmark positions:

**Right hand openness** controls tree growth. The program calculates the average distance between your wrist (landmark 0) and each of your five fingertips (landmarks 4, 8, 12, 16, 20). A closed fist gives a small average distance. A fully open hand gives a large one. That value gets normalized to a 0 to 1 range and is used directly as the growth value.

**Left hand wrist position** controls the camera angle. The X coordinate of the left wrist maps to the horizontal rotation of the view. The Y coordinate maps to the vertical tilt. Moving your left hand across the frame rotates the view around the tree.

**Left hand pinch distance** controls zoom. The distance between the left thumb tip (landmark 4) and index finger tip (landmark 8) maps to how close or far the camera is from the tree.

All three values are smoothed before being applied, so small jitters in hand position do not make the tree shake around.

Here are some tutorials I watched to understand this!

📺 **Watch:** [Hand Tracking with MediaPipe and OpenCV, Step-by-Step](https://www.youtube.com/watch?v=RRBXVu5UE-U)

📺 **Watch:** [Create a Hand Tracker in Python using MediaPipe & OpenCV](https://www.youtube.com/watch?v=1lN4L74BwWo)

---

### 3D Projection

The tree exists in a 3D coordinate space but your screen is 2D, so the program has to project those 3D points down to 2D pixels. This project uses **orthographic projection**, which means every point is projected straight onto the screen without any perspective distortion. Unlike perspective projection, things do not get smaller the further away they are. Every branch appears at the same scale regardless of depth. This was an intentional choice to keep the tree looking flat and diagrammatic.

To make the tree rotatable, the program applies two rotation steps before projecting:

1. **Azimuth rotation** spins the point around the vertical Y axis. This is what produces the horizontal orbit when you move your left hand left or right.
2. **Elevation rotation** tilts the point around the horizontal X axis. This is what produces the up/down viewing angle.

After both rotations, the X and Y components of each point become its screen position. The Z component (depth) is kept and used for sorting: segments further from the viewer are drawn first, so closer segments appear on top.

📺 **Watch:** [Python: 3D Rendering from Scratch (Projection and Rotation)](https://www.youtube.com/watch?v=sSQIwIx8uT4)

---

### Growth and Decay Logic

The life cycle is controlled by three variables in the main loop: `growth` (a float between 0 and 1), `dying` (a boolean), and `_peak` (a boolean that acts as a latch).

When the right hand openness rises above 0.05, `growth` tracks it through a smoother. Once `growth` hits 0.95 or above, `_peak` is set to true. This arms the decay trigger but does not fire it yet. If `_peak` is true and the hand openness then drops below 0.6, `dying` is set to true. When `growth` falls back to 0.05 or below, both `_peak` and `dying` reset and the cycle can begin again.

Decay can only be triggered after the tree has reached full bloom. A hand that never fully opens cannot trigger death. When `dying` flips to true, the tree rebuilds using DEATH_WORDS instead of LIFE_WORDS. The branch geometry is identical but every word in the tree changes.
