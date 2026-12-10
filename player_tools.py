"""
Course Number: ENGR 13300
Semester: Fall 2026

Description:
    Some helper functions for music_player.py. These functions read the metadata from MP3 and OGG files, and ask the user for a folder of songs and a color scheme.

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
from pathlib import Path

from mutagen import File as read_audio

# Each scheme is a name and five colors written as hex codes (#RRGGBB), in this order:
# BODY, SCREEN, INK, ACCENT, WHEEL (INK is drawn on the other four, so they stay light)
SCHEMES = {
    "Classic White": ("#f2f2f2", "#cfe3d4", "#222222", "#9bb7d4", "#ffffff"),  # default
    "Seafoam": ("#94bdc1", "#f4e9cd", "#1f3a3d", "#caefc6", "#e8dcc0"),
    "Sunset": ("#f2b8a2", "#fff3e0", "#4a2c2a", "#ffd166", "#fde2d6"),
    "Lavender": ("#c9b8e8", "#f5f0ff", "#2d2250", "#f4b8e4", "#e6dcf7"),
}


def read_tags(path): # made with some help from Claude
    """Return a song's metadata, with fallbacks for anything missing."""
    # Start with fallback values so a song with missing tags still works.
    # path.stem is the file name without ".mp3".
    tags = {"title": path.stem, "artist": "Unknown Artist", "album": "Unknown Album",
            "length": 0, "disc": 1, "track": 9999}  # no track number: goes last
    # easy=True gives the same tag names ("title", "artist"...) for MP3 and OGG files
    try:
        audio = read_audio(path, easy=True)
    except Exception:  # a damaged tag shouldn't stop the player from opening
        return tags
    if audio is None:  # mutagen could not recognise the file type
        return tags
    tags["length"] = audio.info.length  # duration in seconds
    if audio.tags is not None:  # some files have no tags at all
        for key in ("title", "artist", "album"):
            values = audio.tags.get(key)  # tags are stored as lists, like ["Song name"]
            if values and values[0].strip():  # use it only if it is not empty or blank
                tags[key] = values[0].strip()
        # Track and disc numbers are text like "3" or "3/12", so turn them into whole numbers
        for key in ("disc", "track"):
            values = audio.tags.get(key + "number")
            if values:
                try:
                    tags[key] = int(values[0].split("/")[0])  # "3/12" means track 3 of 12
                except ValueError:
                    pass  # unreadable number: keep the default
    return tags


def ask_tracks(folder):
    """Error check: keep asking until the folder holds at least one MP3 or OGG file.
    Returns the sorted list of song files."""
    while True:  # repeat until we return a good list
        if not folder.is_dir():
            print(f"Error: {folder} is not a folder.")
        else:
            # iterdir() lists everything in the folder; keep only the MP3 and OGG files
            tracks = []
            for p in folder.iterdir():
                if p.suffix.lower() in (".mp3", ".ogg"):
                    tracks.append(p)
            tracks.sort()
            if tracks:
                return tracks  # a good folder: leave the loop
            print(f"Error: no MP3 or OGG files found in {folder}")
        # Bad folder: print the error above, then ask again. strip() removes extra spaces and the
        # quotation marks Windows adds when you copy a path.
        answer = input("Type the path of a folder with songs: ").strip().strip('"')
        if answer:  # an empty answer just asks again
            folder = Path(answer).expanduser()


def ask_scheme():
    """Error check: keep asking until the user picks a listed color scheme.
    Returns the colors in the order BODY, SCREEN, INK, ACCENT, WHEEL."""
    names = list(SCHEMES)  # the scheme names, in order
    print("Color schemes:")
    for number, name in enumerate(names, start=1):
        print(f"  {number}. {name}")
    while True:  # repeat until the answer is valid
        answer = input("Pick a scheme by number (Enter for 1): ").strip()
        if answer == "":
            return SCHEMES[names[0]]
        try:
            choice = int(answer)  # fails with ValueError if the answer is not a whole number
        except ValueError:
            print("Error: please type a number, like 2.")
            continue  # go back to the top of the loop and ask again
        if 1 <= choice <= len(names):  # a valid choice; lists start at 0, so subtract 1
            return SCHEMES[names[choice - 1]]
        print(f"Error: choose a number from 1 to {len(names)}.")