# Videos in this repo

## `.realistic`
When the user's message starts with `.realistic`, the rest of it is the video they want.
Make it as realistic as the part of `castle/moonlit-castle.mp4` **after** the transition
(night-time stone castle, from about 2.5s on). Do not use the toy-block look or the wipe unless asked.

- The user accepts long renders and long videos: do not cut quality or length to save time.
  Say roughly how long it will take, then go ahead.
- Build it in code with Blender's Python module, using `castle/scene.py` (models, materials, light,
  animation) and `castle/finish.py` (bloom, grade, grain, sound, encode) as the starting point.
  Write a new scene in its own folder; leave `castle/` as it is.
- What gives the look: real geometry for each stone/part with small random wear, layered procedural
  materials with bump, a cool key light against warm practical lights, distance mist, AgX, Cycles
  with denoising, small camera drift, and movement tied to speed (feet do not slide).
- Default output: vertical 1080x1920, 24fps, with sound. Render at least 720x1280, 12 samples.

### Working method
- Setup: `python3 -m venv` outside the repo, then `pip install bpy numpy scipy pillow`
  (the bpy wheel needs a matching Python version). ffmpeg is also needed.
- Check low-res frames (360 wide) from every key moment before the full render, and look at them.
- The castle took about 30s per frame on 4 CPU cores. Background commands stop after 2 hours;
  `scene.py` skips frames that exist, so run the same command again to continue.
- Look at frames from the finished video, then send it to the user and push it to the working branch.
