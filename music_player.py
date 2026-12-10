"""
Course Number: ENGR 13300
Semester: Fall 2026

Description:
    Creates a simulated iPod-like music player with a click wheel and a small screen. The user can
    browse songs by title, artist or album, and play them with a progress bar and volume control. The player can also shuffle songs, queue them and skip forward or backward.

Assignment Information:
    Assignment:     Individual Project
    Team ID:        LC2 - 20
    Author:         Steven Blanco, blanco30@purdue.edu
    Date:           12/10/2026

Contributors:
    Name, login@purdue [repeat for each]

    My contributor(s) helped me:
    [ ] understand the assignment expectations without
        telling me how they will approach it.
    [ ] understand different ways to think about a solution
        without helping me plan my solution.
    [ ] think through the meaning of a specific error or
        bug present in my code without looking at my code.
    Note that if you helped somebody else with their code, you
    have to list that person as a contributor here as well.

Academic Integrity Statement:
    I have not used source code obtained from any unauthorized
    source, either modified or unmodified; nor have I provided
    another student access to my code.  The project I am
    submitting is my own original work.
"""
"""
Controls
  Drag around the wheel  scroll menus (changes volume on Now Playing)
  Center                 select (play/pause on Now Playing)
  Hold center            add the highlighted song to the queue
  MENU                   go back to the main menu
  << and >>              click: previous/next song, hold: rewind/fast forward
  >||                    play/pause
"""
import math              # angles and distances on the click wheel
import random            # picking the next song when shuffle is on
import time              # timing button holds and the scrolling title
import tkinter as tk     # the window and the drawing canvas
from pathlib import Path # builds the path to the music folder

import pygame            # plays the audio
from player_tools import ask_scheme, ask_tracks, read_tags

# Settings you can change. Names in CAPITAL LETTERS are constants: they never change while running.
MUSIC_FOLDER = Path(__file__).parent / "music"   # the "music" folder next to this script
SKIP_SECONDS = 5               # how far each rewind/fast forward step jumps
HOLD_MS = 600                  # how long a press must last to count as "hold"
TICK_MS = 100                  # how often tick() runs
DIAL_STEP = math.radians(25)   # drag angle needed to move one step
CX, CY = 150, 370              # center of the wheel
INNER, OUTER = 40, 108         # wheel radii
TITLE_CHARS = 22               # longer titles scroll on Now Playing
SCROLL_MS = 250                # time between scroll steps
START_PAUSE = 6                # steps to wait before a title starts moving
FONT = "Consolas"              # try "Courier New", "Lucida Console" or "Helvetica"
ROWS = 6                       # menu rows that fit on the screen

# Values that change while the program runs. They are kept in one dictionary so that the
# functions below can change them without needing "global".
state = {
    "tracks": [],       # song files
    "tags": [],         # title, artist, album, length and track number of each song
    "list": [],         # song indexes shown in the song list
    "playlist": [],     # song indexes that Next moves through
    "groups": [],       # artist or album names being browsed
    "group_key": "",    # "artist" or "album"
    "queue": [],        # indexes waiting to play
    "history": [],      # indexes already played
    "current": None,    # index of the loaded song
    "paused": False,    # True while the song is paused
    "shuffle": False,   # True when Next picks a random song
    "volume": 70,       # 0 to 100
    "offset": 0.0,      # where the last play() call started, in seconds
    "position": 0.0,    # seconds played so far
    "play_start": 0.0,  # when the song started (drives the scrolling title)
    "view": "main",     # "main", "groups", "songs" or "playing"
    "row": {"main": 0, "groups": 0, "songs": 0},  # highlighted row in each menu
    "message": "",      # short note shown under the screen, like "Queued: ..."
    "button": None,     # wheel button being pressed
    "held": False,      # True once a press became a hold or a drag
    "press_time": None, # when a holdable button was pressed
    "last_angle": 0.0,  # angle of the mouse at the last drag event
    "turned": 0.0,      # how far the wheel has been turned since the last scroll step
}

def play(index, remember=True):
    """Load and start song number index."""
    # Remember the song we are leaving so Previous can go back to it (shuffle mode uses this)
    if remember and state["current"] is not None:
        state["history"].append(state["current"])
    # A broken or unsupported file raises pygame.error, so catch it, show a message and carry on
    try:
        pygame.mixer.music.load(str(state["tracks"][index]))
        pygame.mixer.music.play()
    except pygame.error as error:
        state["message"] = f"Could not play file: {error}"
        state["current"] = None
        return
    # Reset everything that depends on how far into the song we are
    state["current"] = index
    state["play_start"] = time.time()
    state["offset"] = 0.0
    state["position"] = 0.0
    state["paused"] = False

def skip(direction):
    """Go to the next song (direction 1) or the previous song (direction -1)."""
    # The playlist is the list of songs we are moving through (an album, an artist or all songs).
    # If none has been chosen yet, use every song.
    playlist = state["playlist"] or list(range(len(state["tracks"])))
    current = state["current"]
    if direction == 1:
        if state["queue"]:
            play(state["queue"].pop(0))  # queued songs come first
        elif state["shuffle"] and len(playlist) > 1:
            # Collect every song except the current one, then pick one at random
            others = []
            for i in playlist:
                if i != current:
                    others.append(i)
            play(random.choice(others))
        elif current in playlist:
            # % wraps around to the first song after the last one
            play(playlist[(playlist.index(current) + 1) % len(playlist)])
        else:
            play(playlist[0])
    elif current is not None:  # Previous, but only if a song is loaded
        if not state["shuffle"] and current in playlist:
            play(playlist[playlist.index(current) - 1], remember=False)  # wraps to the end
        elif state["history"]:
            play(state["history"].pop(), remember=False)
        else:
            play(current, remember=False)

def draw(): # some ideas (pixel values and specific font sizes) from Claude
    """Redraw the whole player from the values in state."""
    canvas.delete("all")  # erase everything, then draw it again from scratch

    # Screen and title bar
    canvas.create_rectangle(25, 25, 275, 235, fill=SCREEN, outline="black", width=3)
    titles = {"main": "Menu", "songs": "Songs", "playing": "Now Playing",
              "groups": state["group_key"].title() + "s"}
    canvas.create_text(150, 43, text=titles[state["view"]], fill=INK, font=(FONT, 12, "bold"))
    canvas.create_line(25, 59, 275, 59, fill=INK)

    if state["view"] != "playing":
        # A menu: the main menu, artist or album names, or song titles.
        # First decide which list of words ("items") to show.
        if state["view"] == "main":
            if state["shuffle"]:
                shuffle = "On"
            else:
                shuffle = "Off"
            items = ["Songs", "Artists", "Albums", f"Shuffle: {shuffle}", "Now Playing"]
        elif state["view"] == "groups":
            items = state["groups"]
        else:
            items = [state["tags"][i]["title"] for i in state["list"]]
        row = state["row"][state["view"]]  # the highlighted row of this menu
        # Only ROWS items fit on the screen, so show a window of the list that keeps the
        # highlighted row near the middle
        first = max(0, min(row - ROWS // 2, len(items) - ROWS))
        for line, index in enumerate(range(first, min(first + ROWS, len(items)))):
            y = 62 + line * 26  # each row is 26 pixels tall
            if index == row:  # draw the highlight bar behind the chosen row
                canvas.create_rectangle(25, y, 275, y + 26, fill=ACCENT, outline="")
            label = items[index]
            if len(label) > 26:  # too long for the screen
                label = label[:23] + "..."
            canvas.create_text(35, y + 13, text=label, fill=INK, anchor="w",
                               font=(FONT, 11, "bold"))
    elif state["current"] is None:
        canvas.create_text(150, 135, text="Nothing playing", fill=INK, font=(FONT, 11, "bold"))
    else:
        # Now Playing screen
        tags = state["tags"][state["current"]]
        title = tags["title"]
        if len(title) > TITLE_CHARS:  # long titles scroll
            loop = title + "     "  # gap before the title comes around again
            # How many scroll steps have passed since the song started
            step = int((time.time() - state["play_start"]) * 1000 / SCROLL_MS)
            # Wait START_PAUSE steps, then move one letter per step; % repeats the loop forever
            start = max(0, step - START_PAUSE) % len(loop)
            # Doubling the text lets the visible slice run past the end and wrap smoothly
            title = (loop + loop)[start:start + TITLE_CHARS]
        canvas.create_text(150, 76, text=title, fill=INK, font=(FONT, 13, "bold"))
        for y, key, size in [(96, "artist", 10), (113, "album", 9)]:
            name = tags[key]
            if len(name) > 32:
                name = name[:29] + "..."
            canvas.create_text(150, y, text=name, fill=INK, font=(FONT, size, "bold"))

        # Progress bar with elapsed, total and remaining time
        elapsed, length = state["position"], tags["length"]
        fraction = 0  # how much of the bar to fill, from 0 to 1
        total, left = "--:--", "--:--"  # shown if the duration is unknown
        if length > 0:
            elapsed = min(elapsed, length)
            fraction = elapsed / length
            # // gives whole minutes and % gives the leftover seconds, shown as m:ss
            total = f"{int(length) // 60}:{int(length) % 60:02d}"
            remaining = int(length) - int(elapsed)
            left = f"-{remaining // 60}:{remaining % 60:02d}"
        canvas.create_rectangle(40, 130, 260, 140, outline=INK)  # empty bar (220 pixels wide)
        # filled part of the bar
        canvas.create_rectangle(40, 130, 40 + 220 * fraction, 140, fill=INK, outline="")
        played = f"{int(elapsed) // 60}:{int(elapsed) % 60:02d}"
        canvas.create_text(40, 153, text=played, fill=INK, anchor="w", font=(FONT, 10, "bold"))
        canvas.create_text(150, 153, text=f"Length {total}", fill=INK, font=(FONT, 8, "bold"))
        canvas.create_text(260, 153, text=left, fill=INK, anchor="e", font=(FONT, 10, "bold"))
        if state["paused"]:
            status = "Paused"
        else:
            status = "Playing"
        canvas.create_text(150, 176, text=status, fill=INK, font=(FONT, 9, "bold"))

        # Volume bar: 180 pixels wide, so each volume point is 1.8 pixels
        canvas.create_rectangle(60, 197, 240, 207, outline=INK)
        canvas.create_rectangle(60, 197, 60 + 1.8 * state["volume"], 207, fill=INK, outline="")
        canvas.create_text(150, 219, text="Volume", fill=INK, font=(FONT, 8, "bold"))
    # Message line under the screen
    message = state["message"]
    if len(message) > 42:
        message = message[:39] + "..."
    canvas.create_text(150, 248, text=message, fill=INK, font=(FONT, 8, "bold"))

    # Wheel: a big circle with a smaller circle (the center button) on top
    canvas.create_oval(CX - OUTER, CY - OUTER, CX + OUTER, CY + OUTER, fill=WHEEL, outline="")
    canvas.create_oval(CX - INNER, CY - INNER, CX + INNER, CY + INNER, fill=ACCENT, outline="")
    # Each button label is (text, x, y)
    for label, x, y in [("MENU", CX, CY - 74), ("<<", CX - 74, CY),
                        (">>", CX + 74, CY), (">||", CX, CY + 74)]:
        canvas.create_text(x, y, text=label, fill=INK, font=(FONT, 11, "bold"))

def wheel(event): # organized with the help of Claude
    """Handle the mouse on the click wheel: press, drag (spin) and release (click)."""
    # Where the mouse is compared with the center of the wheel: how far away (distance) and
    # in which direction (angle, in radians)
    dx, dy = event.x - CX, event.y - CY
    distance = math.hypot(dx, dy)
    angle = math.atan2(dy, dx)

    if event.type == tk.EventType.ButtonPress:
        # Work out which part of the wheel was pressed. The wheel is split like a plus sign:
        # whichever of left/right or up/down the mouse is further along wins.
        if distance <= INNER:
            button = "center"
        elif distance > OUTER:
            button = None
        elif abs(dx) > abs(dy):
            if dx > 0:
                button = "next"
            else:
                button = "previous"
        else:
            if dy > 0:
                button = "play"
            else:
                button = "menu"
        # Start a new press: forget any earlier hold or drag
        state["button"] = button
        state["held"] = False
        state["last_angle"] = angle
        state["turned"] = 0.0
        # Only these buttons can be held down
        if button in ("center", "previous", "next"):
            state["press_time"] = time.time()
        else:
            state["press_time"] = None

    elif event.type == tk.EventType.Motion:
        # Dragging with the mouse down: only counts if it started on the ring and stays near it
        if state["button"] not in (None, "center") and INNER < distance <= OUTER + 20:
            # Wrap the difference into -pi..pi so crossing the left side doesn't jump
            change = (angle - state["last_angle"] + math.pi) % (2 * math.pi) - math.pi
            state["last_angle"] = angle
            state["turned"] += change  # add up the turning until it is big enough for one step
            if abs(state["turned"]) >= DIAL_STEP:
                state["press_time"] = None  # a drag cancels any hold
                state["held"] = True  # a drag is not a click
                if state["turned"] > 0:
                    step = 1  # clockwise moves down
                else:
                    step = -1
                state["turned"] = 0.0
                view = state["view"]
                if view == "playing":
                    # On Now Playing the wheel changes the volume, 5 points per step
                    state["volume"] = max(0, min(100, state["volume"] + 5 * step))
                    pygame.mixer.music.set_volume(state["volume"] / 100)
                else:
                    # In a menu, move the highlight (never past the first or last row)
                    count = {"main": 5, "groups": len(state["groups"]),
                             "songs": len(state["list"])}[view]
                    state["row"][view] = max(0, min(count - 1, state["row"][view] + step))
                draw()

    else:  # the mouse button was released: this is the click
        button = state["button"]
        state["button"] = None
        state["press_time"] = None
        # A hold or a drag already did its job, so only plain clicks do something here
        if button is not None and not state["held"]:
            state["message"] = ""
            if button == "center" and state["view"] == "playing":
                button = "play"  # the center acts as play/pause on Now Playing
            if button == "center":
                # Center button: what it does depends on which screen we are on
                view, row = state["view"], state["row"]
                if view == "songs":
                    # Play the chosen song, and make the shown list the playlist for Next/Previous
                    state["playlist"] = list(state["list"])
                    play(state["list"][row["songs"]])
                    state["view"] = "playing"
                elif view == "groups":
                    # Songs of the chosen artist or album, in album order
                    name = state["groups"][row["groups"]]
                    # Each match is (sort key, song index). Tuples sort by album, then disc,
                    # then track number, then title.
                    matches = []
                    for i, tags in enumerate(state["tags"]):
                        if tags[state["group_key"]] == name:
                            key = (tags["album"].lower(), tags["disc"], tags["track"],
                                   tags["title"].lower())
                            matches.append((key, i))
                    matches.sort()
                    state["list"] = [i for order, i in matches]  # keep only the song indexes
                    row["songs"] = 0
                    state["view"] = "songs"
                elif row["main"] == 0:
                    # Every song, sorted by title (ignoring capital letters)
                    titles = sorted((tags["title"].lower(), i)
                                    for i, tags in enumerate(state["tags"]))
                    state["list"] = [i for title, i in titles]
                    row["songs"] = 0
                    state["view"] = "songs"
                elif row["main"] in (1, 2):
                    # Artists (row 1) or Albums (row 2): build a sorted list of the different
                    # names. A set {...} removes repeats; key=str.lower ignores capital letters.
                    if row["main"] == 1:
                        state["group_key"] = "artist"
                    else:
                        state["group_key"] = "album"
                    state["groups"] = sorted({tags[state["group_key"]] for tags in state["tags"]},
                                             key=str.lower)
                    row["groups"] = 0
                    state["view"] = "groups"
                elif row["main"] == 3:
                    state["shuffle"] = not state["shuffle"]  # flip On/Off
                else:
                    state["view"] = "playing"
            elif button == "menu":
                state["view"] = "main"
            elif button == "previous":
                skip(-1)
            elif button == "next":
                skip(1)
            elif state["current"] is None:  # play/pause with nothing loaded: start the library
                state["playlist"] = list(range(len(state["tracks"])))
                play(0)
            # Otherwise the play/pause button: pause if playing, resume if paused
            elif state["paused"]:
                pygame.mixer.music.unpause()
                state["paused"] = False
            else:
                pygame.mixer.music.pause()
                state["paused"] = True
        draw()

def tick():
    """Runs every TICK_MS: hold actions, end of song, clock and screen refresh."""
    # The Now Playing screen is redrawn every tick so the time and the title keep moving.
    # Other screens are only redrawn when something changes.
    redraw = state["view"] == "playing"
    if state["current"] is not None:
        # get_pos() is the time played since the last play() call, in milliseconds, so add
        # the offset from where that play() started
        state["position"] = state["offset"] + max(pygame.mixer.music.get_pos(), 0) / 1000

    # A wheel button that has been held down long enough
    if state["press_time"] is not None and time.time() - state["press_time"] >= HOLD_MS / 1000:
        state["held"] = True  # so the release afterwards is not treated as a click
        redraw = True
        if state["button"] == "center":
            state["press_time"] = None  # a hold on the center only happens once
            if state["view"] == "songs":
                index = state["list"][state["row"]["songs"]]
                state["queue"].append(index)
                state["message"] = f"Queued: {state['tags'][index]['title']}"
        else:
            # Holding << or >> rewinds or fast forwards. Setting press_time like this makes
            # the hold fire again after 0.3 seconds, so it repeats while the button is down.
            state["press_time"] = time.time() - HOLD_MS / 1000 + 0.3
            if state["current"] is not None:
                # Where to jump to: a few seconds forward or back, never before the start
                if state["button"] == "next":
                    jump = SKIP_SECONDS
                else:
                    jump = -SKIP_SECONDS
                target = state["position"] + jump
                target = max(0.0, target)
                length = state["tags"][state["current"]]["length"]
                if length > 0:
                    target = min(target, max(0.0, length - 1))  # don't skip past the end
                # pygame cannot jump inside a song, so play it again starting at the new spot
                pygame.mixer.music.play(start=target)
                state["offset"] = target
                state["position"] = target
                if state["paused"]:
                    pygame.mixer.music.pause()

    # Move on when the song has ended: get_busy() is False once nothing is playing
    # (paused songs are skipped so a pause is not mistaken for the end)
    if (state["current"] is not None and not state["paused"]
            and not pygame.mixer.music.get_busy()):
        skip(1)
        redraw = True
    if redraw:
        draw()
    root.after(TICK_MS, tick)  # ask tkinter to run tick() again in TICK_MS milliseconds

# ---------- Main program ----------
# 1. Ask the user for the inputs (both functions check the answer and ask again if it is bad)
state["tracks"] = ask_tracks(MUSIC_FOLDER)      # list of song files
BODY, SCREEN, INK, ACCENT, WHEEL = ask_scheme()  # the five colors of the chosen scheme

# 2. Set up the audio (pygame volume is 0 to 1, so divide by 100)
pygame.mixer.init()
pygame.mixer.music.set_volume(state["volume"] / 100)

# 3. Set up the window
root = tk.Tk()
root.title("Python Pocket Player")
root.resizable(False, False)
state["tags"] = [read_tags(path) for path in state["tracks"]]  # read every song's tags once
canvas = tk.Canvas(root, width=300, height=500, bg=BODY, highlightthickness=0)
canvas.pack()

# 4. Send mouse press, drag and release on the canvas to the wheel() function
for sequence in ("<Button-1>", "<B1-Motion>", "<ButtonRelease-1>"):
    canvas.bind(sequence, wheel)

# 5. Draw the first screen, start the repeating timer, then let tkinter wait for the mouse
draw()
tick()
root.mainloop()