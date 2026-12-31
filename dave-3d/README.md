# 3D Dave test shot

Run from this folder (Python 3.13, ffmpeg):

    pip install bpy==5.3.1
    pip download anny==0.6.2 --no-deps -d dl && unzip -q dl/anny*.whl -d assets
    python scene.py "range(0,97)" 576,1024,12 full   # frames, width,height,samples, output folder
    python finish.py                                  # captions + audio -> dave-3d-test.mp4

- `dave.py`: the character. `scene.py`: city, animation, camera. `finish.py`: captions and sound.
- The body model is MakeHuman/MPFB data, CC0.
