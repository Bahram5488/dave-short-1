set -e
ffmpeg -y -v error -framerate 24 -i full/%05d.jpg -f concat -i cap/list.txt -i mix.wav -filter_complex "[0]scale=1080:1920:flags=lanczos,unsharp=5:5:0.5,eq=saturation=1.10:contrast=1.03[v];[1]fps=24,format=rgba[c];[v][c]overlay=0:950:eof_action=pass,format=yuv420p[o]" -map "[o]" -map 2:a -af loudnorm=I=-14:TP=-1:LRA=11 -ar 48000 -c:v libx264 -preset fast -crf 17 -r 24 -c:a aac -b:a 192k -shortest -movflags +faststart waterpark.mp4
ffprobe -v error -show_entries stream=codec_name,width,height,nb_frames,duration -of compact waterpark.mp4
