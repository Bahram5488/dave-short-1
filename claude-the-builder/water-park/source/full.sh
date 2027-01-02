for k in 0 1 2 3; do ../v/bin/python render.py full 648x1152 4 $k/4 all > fu$k.log 2>&1 & done; wait
