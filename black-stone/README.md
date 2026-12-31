# Black Stone short (84 s)

`black-stone.mp4` is the finished video, 1080x1920, 24 fps.

To re-render, run from this folder (Python 3.13, ffmpeg):

    pip install bpy==5.3.1 numpy scipy
    pip download anny==0.6.2 --no-deps -d dl && unzip -q dl/anny*.whl -d ../dave-3d/assets
    npm pack world-atlas@2 --pack-destination dl && tar xf dl/world-atlas-*.tgz -C dl
    python full.py      # frames -> out/<shot>/ (about 1.5-2 h on 4 cores; skips frames that exist)
    python sound.py     # voice + effects -> mix.wav, words.json, timing.json
    python re01.py      # opening shot again, at the speed this narrator needs
    python post.py      # grading, captions, final video (`python post.py words` redoes only captions and sound)

To redo one shot, delete `out/<shot>` and run `full.py` again.

- `shots.py`: the 18 shots and their start times (`CUTS`). `lib.py`: people, camels, materials.
- `tts.py`: narration text and ElevenLabs voice (Spuds Oxley - Grandpa, Eleven v4). `voice.mp3` and `align.json` are its output.
- `pins.json`: sentence times the shots were built for. `timing.json`: how they map to the current voice. `post.py` stretches the shots to fit and reuses finished files in `clips/`, so delete that folder after changing the voice.
- Body model: MakeHuman/MPFB, CC0. Font: Montserrat, OFL. Map: Natural Earth via world-atlas.
