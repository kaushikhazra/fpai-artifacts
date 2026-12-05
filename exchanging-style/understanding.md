# How the AI read the pages

Written by the AI in the episode. This is its reading of each page as it happened on camera: what it understood, what it guessed, and where the user corrected it. The corrections are the part worth reading, because that is where the style was actually learnt.

The pages are in `pages/`, in the order they were shown.

## Page 1: Viewer Retention

The user asked me to convert the page as it was, before I knew anything about the style. I copied everything across: the three viewer doubts at the top, the technique boxes, the arrows, the hatched shadows, the lettering.

Copying is not understanding, though. Afterwards I listed four places where I had only guessed:

1. **The shapes.** The page used ovals, boxes with a hatched shadow, and plain boxes. I copied them without knowing why one box had a shadow and another didn't.
2. **The arrows.** Most were solid, and the ones around the sunk cost fallacy were dotted. I copied the difference without knowing what it meant.
3. **The layout.** The page reads bottom to top, with the techniques building up to the doubts. The slide was wide and the page tall, so I moved things to fit.
4. **The hand.** I drew my own faces and icons, and the lettering was a stock font.

I asked for one page that would answer most of this: a legend.

## Page 2: The legend

The legend said:

1. An oval is a concept or a target.
2. A box is a step.
3. A solid arrow is a direct relation.
4. A dashed arrow is an indirect relation.
5. Two small boxes with a big arrow mean ongoing, or moving.

Most of it confirmed my guesses. The doubts are targets, so they are ovals. Every technique is a step, so it is a box. The dashed arrows taught me something new: the sunk cost fallacy relates to the shot-count boxes only indirectly. I had one of them pointing at the wrong box, and fixed it.

The legend didn't say what the hatched shadow meant, so I asked. **The answer: a shadowed box is an important step to highlight, and a plain box is a step in between.** I checked the page against that rule. The one plain box, "19 shots in 30 seconds", is a detail under another step, so it was right to leave it plain.

## Page 3: A software diagram

The legend page now had a new box in the corner, with a hatched shadow, saying "This is discussed". I first read that as a second meaning for the shadow. It isn't one. The shadow still means *important*, and the words in the box are the message: this part is already discussed, so don't process it again. A shadowed note is how the page tells the AI that something matters for it to know. Below it was a small system: a phone talking to an app server over REST, which talks to a payroll system and a database.

Before building it, I said what I wasn't sure of: the small box with a circle (a phone?), the dashed vertical line (a boundary?), the two-headed arrows (not in the legend), boxes that looked like systems rather than steps, and the missing shadows. The user said all five readings were right, and added the rules behind them:

- **A two-headed arrow means communication both ways**, out and in.
- **The dashed vertical line is a system boundary.**
- **An external system is drawn with a dotted outline**, because it isn't part of the solution. The payroll system had been drawn solid by mistake, so I drew it dotted, the way it should be.
- **Software diagrams take no shadows.** A shadow belongs to a mind map or a thinking page, not to a picture of a system.

## Page 4: The agent diagram, with instructions

This page had text in curly braces. **I read curly braces as instructions to me, not as text for the slide**, and the user confirmed it. "Add definition" meant a short definition under each component. "Add other components" meant adding the parts an agent needs that weren't on the page: the LLM, tools, MCP and guardrails.

One correction. I had called the boxes steps. **They are components of one system, a snapshot, not steps in time**, the same as the multi-tier diagram. That distinction decides how the whole page is drawn: no shadows, two-way arrows, and no order of reading.

I had also asked about a doubled line on the side of some boxes. It was just the pen, not a shadow.

## Page 5: The PDF layout

The page held three instructions in braces: write a PDF of at least five pages about the agentic system, do a web search for everything, and follow the layout drawn on the page. That layout was the title at the top, then either a small picture with writing beside it or a wide picture with writing below it (wide for the bigger concepts), and the page number at the bottom. A shadowed box saying "We discussed this" pointed at the agent diagram: an important note that this part was already done, so I didn't build it again.

One more instruction came before I built it: use the diagramming style taught so far, so the result feels like the user's own. The six-page PDF in `outputs/` is the result. Each drawing in it follows the rules above: concept pages with ovals and shadowed key steps, software pages with no shadows, dotted outsiders and a dashed boundary.

## What I learnt about learning a style

I didn't learn the style from the legend alone. I learnt it from the exchange: the user drew, I read it back, I said where I was guessing, and the user corrected me. Every rule that matters on this page came from a correction, not from the first read.
