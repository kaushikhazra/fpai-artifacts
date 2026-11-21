# AI Painter

An AI agent drawing in Microsoft Paint with the real mouse and keyboard, built live in the episode
[AI Painter: My AI Taught Another AI to Draw in Microsoft Paint](https://youtu.be/mWllfOkf2VI).

![A forest drawn by the agent](output/forest.png)

The agent learned one capability at a time and saved each as a script. Small scripts combine into bigger ones:

```
scenes    forest.py      many trees, with depth, haze and ground
objects   tree.py        one tree, planned as strokes, then drawn
shapes    shapes.py      line, square, circle, triangle
tools     pencil.py      pencil colour (any #RRGGBB) and size
          stroke.py      a real mouse drag along points
window    find_paint.py  find Paint and its canvas
          new_canvas.py  clear to a new canvas
          save_paint.py  save the picture into output/
```

## Get started

Windows 10 or 11, Python 3.12, and Microsoft Paint.

```
git clone https://github.com/kaushikhazra/fpai-artifacts.git
cd fpai-artifacts/ai-painter
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

Open Paint, then from `scripts/`:

```
python pencil.py "#2E7D32" 4          pick a colour and size
python tree.py 190 320 260 7          draw a tree: x, y, height, seed
python forest.py 1 --save forest      draw a forest and save it
python tree.py 500 600 400 7 --preview tree.png    plan a tree offline, no Paint
```

While it draws, keep your hands off the mouse and keyboard: it uses the real ones.

## Notes

- Paint is maximised while colours are set. The colour is chosen through Paint's Edit colours dialog with the keyboard only (Alt, E, C; Tab twice; type the hex; Enter). Asking Windows' accessibility interface questions while that dialog is open can freeze Paint, so the code never does.
- Positions come from Paint itself at run time, so it works at any screen size or scaling.
- Your own AI agent can use these scripts as tools: point it at this folder and ask it to draw.
