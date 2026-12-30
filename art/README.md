`lighthouse.py` draws the picture on the front page with Blender (`pip install bpy`, version 5.3.1):

    python art/lighthouse.py wide.png wide 1 110 .2
    python art/lighthouse.py tall.png tall 1 110 .2

`wide` is for computers and `tall` for phones. The numbers are the scale, the samples and the exposure; `.3 32 .2` is a
quick preview. Export as WebP: 2880 and 1600 pixels wide, and 1290 and 800 for phones.
