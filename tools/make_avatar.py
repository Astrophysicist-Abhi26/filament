"""Draws docs/riya.svg: a cartoon astronomer, not a likeness. Bold ink lines, flat shading, a photon spinning above her V sign
and shades that drop when she is tapped (class "cool" on the svg) or now and then by themselves.
Run from the repository root: python tools/make_avatar.py"""
import math
import os
import random
import re

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "docs", "riya.svg")
INK = "#1b0d35"
random.seed(4)


def rays(cx, cy, r, n=18):
    out = []
    for k in range(n):
        a, b = 2 * math.pi * k / n, 2 * math.pi * (k + .5) / n
        out.append(f"M{cx} {cy}L{cx + r * math.cos(a):.1f} {cy + r * math.sin(a):.1f}L{cx + r * math.cos(b):.1f} {cy + r * math.sin(b):.1f}Z")
    return "".join(out)


def spiral(turns=1.15, r=30, n=26, phase=0.0):
    pts = []
    for k in range(n + 1):
        t = k / n
        a = phase + turns * 2 * math.pi * t
        pts.append((r * t * math.cos(a), r * t * math.sin(a)))
    return "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in pts)


def galaxy(x, y, s, tilt, c1, c2, cls="spin"):
    arms = "".join(f'<path d="{spiral(phase=p)}" fill="none" stroke="{c}" stroke-width="7" stroke-linecap="round"/>' for p, c in ((0, c1), (math.pi, c2)))
    return (f'<g transform="translate({x} {y}) rotate({tilt}) scale({s} {s * .62:.2f})"><circle r="34" fill="{c1}" opacity=".22"/><g class="{cls}">{arms}</g>'
            f'<circle r="9" fill="#fff3c4"/></g>')


def star(x, y, r, c="#fff3c4", d=0.0):
    k = r * .28
    return (f'<path class="tw" style="animation-delay:{d:.1f}s" d="M{x} {y - r}L{x + k:.1f} {y - k:.1f}L{x + r} {y}L{x + k:.1f} {y + k:.1f}L{x} {y + r}'
            f'L{x - k:.1f} {y + k:.1f}L{x - r} {y}L{x - k:.1f} {y - k:.1f}Z" fill="{c}"/>')


def eye(cx, side):
    """side -1 is the eye on the left of the picture."""
    x = lambda v: f"{cx + side * v:.1f}"
    lid = f"M{x(-16)} 219C{x(-13)} 203 {x(8)} 199 {x(18)} 214"
    return (f'<g class="eye"><path d="{lid}C{x(15)} 231 {x(-11)} 233 {x(-16)} 219Z" fill="#fff"/>'
            f'<circle cx="{cx + 1.5}" cy="217" r="10.6" fill="#4a2412"/><circle cx="{cx + 1.5}" cy="219" r="7" fill="#7d4423"/><circle cx="{cx + 1.5}" cy="217" r="5.2" fill="#160a08"/>'
            f'<circle cx="{cx + 5.4}" cy="212.6" r="3.7" fill="#fff"/><circle cx="{cx - 2.6}" cy="222" r="1.7" fill="#fff"/>'
            f'<path d="{lid}M{x(17)} 213L{x(25)} 205M{x(12)} 207L{x(17)} 199" fill="none" stroke="{INK}" stroke-width="4.6" stroke-linecap="round"/></g>')


STYLE = """
.spin{animation:spin 16s linear infinite}@keyframes spin{to{transform:rotate(360deg)}}
.rays{transform-origin:220px 220px;animation:spin 90s linear infinite}
.tw{transform-box:fill-box;transform-origin:center;animation:tw 2.8s ease-in-out infinite}@keyframes tw{50%{transform:scale(.35);opacity:.5}}
.who{transform-origin:220px 430px;animation:sway 6s ease-in-out infinite}@keyframes sway{0%,100%{transform:rotate(-1.4deg)}50%{transform:rotate(1.4deg)}}
.head{transform-origin:214px 296px;animation:nod 7s ease-in-out infinite}@keyframes nod{0%,100%{transform:rotate(-3deg)}45%{transform:rotate(2deg)}60%{transform:rotate(2deg)}}
.eye{transform-box:fill-box;transform-origin:center;animation:blink 5.2s infinite}@keyframes blink{0%,93%,100%{transform:scaleY(1)}96%{transform:scaleY(.08)}}
.brow{animation:brow 7s ease-in-out infinite}@keyframes brow{0%,38%,72%,100%{transform:none}46%,64%{transform:translateY(-7px)}}
.hairb{transform-origin:220px 120px;animation:hair 5s ease-in-out infinite}@keyframes hair{50%{transform:rotate(1.6deg)}}
.arm{transform-origin:362px 440px;animation:arm 3.4s ease-in-out infinite}@keyframes arm{50%{transform:translateY(-5px) rotate(-1.5deg)}}
.orb{transform-box:fill-box;transform-origin:center;animation:orb 1.7s ease-in-out infinite}@keyframes orb{50%{transform:translateY(-6px) scale(1.07)}}
.ring{transform-box:fill-box;transform-origin:center;animation:spin 2.6s linear infinite}
.shades{animation:shades 14s ease-in-out infinite;transition:transform .35s cubic-bezier(.3,1.5,.5,1)}
@keyframes shades{0%,62%,90%,100%{transform:translateY(0)}65%,87%{transform:translateY(83px)}}
.glint{animation:glint 14s linear infinite}@keyframes glint{0%,67%{transform:translateX(-70px)}74%,100%{transform:translateX(150px)}}
.cool .shades{animation:none;transform:translateY(83px)}.cool .brow{animation:none;transform:translateY(-9px)}
@media (prefers-reduced-motion:reduce){*{animation:none!important}}
"""

HAIR, HAIR2, SHINE = "#2a1526", "#3d1c33", "#8c3a5e"
SKIN, SHADE, BLUSH = "#e2a578", "#c98658", "#f0756f"


def avatar():
    bg = (f'<circle cx="220" cy="226" r="190" fill="#3a1a78"/><g clip-path="url(#rv-disc)"><path class="rays" d="{rays(220, 220, 330)}" fill="#4d2596"/>'
          f'<circle cx="220" cy="226" r="190" fill="url(#rv-glow)"/>'
          + "".join(f'<circle cx="{x}" cy="{y}" r="{6 - (y - 300) / 34:.1f}" fill="#ff5ca8" opacity=".35"/>' for y in range(300, 420, 17) for x in range(28 + (y // 17 % 2) * 9, 420, 18))
          + galaxy(84, 118, .95, -24, "#4fd8ff", "#ff8fc6") + galaxy(66, 268, .55, 20, "#ffd447", "#ff5ca8")
          + star(140, 70, 9, d=.4) + star(48, 192, 7, "#4fd8ff", 1.2) + star(300, 62, 7, "#ff8fc6", 2) + "</g>"
          + f'<circle cx="220" cy="226" r="190" fill="none" stroke="{INK}" stroke-width="7"/>'
          + '<circle cx="220" cy="226" r="198" fill="none" stroke="url(#rv-rim)" stroke-width="9"/>')
    hair_back = (f'<g class="hairb"><path d="M214 74C142 72 104 122 104 190C104 240 122 262 108 306C98 338 74 350 78 384C84 408 124 414 150 404L292 404C322 412 352 398 352 372'
                 f'C352 348 330 334 326 300C322 262 336 238 330 186C322 116 284 76 214 74Z" fill="{HAIR}" stroke="{INK}" stroke-width="6" stroke-linejoin="round"/>'
                 f'<path d="M124 292C120 332 96 352 102 382M142 300C142 340 124 360 130 394M310 300C314 334 334 350 332 376M292 306C294 342 308 362 304 392" fill="none" stroke="{SHINE}" stroke-width="5" stroke-linecap="round" opacity=".75"/></g>')
    body = (f'<path d="M190 288L188 340C200 356 236 356 246 340L244 288Z" fill="{SHADE}" stroke="{INK}" stroke-width="5"/>'
            # turtleneck
            f'<path d="M176 326C196 316 240 316 258 326L264 440H170Z" fill="#53c7b4" stroke="{INK}" stroke-width="5" stroke-linejoin="round"/>'
            f'<path d="M188 324V350M202 320V352M217 319V352M232 320V352M246 324V350" stroke="#2f9988" stroke-width="4" stroke-linecap="round"/>'
            f'<path d="M172 352C196 362 238 362 262 352" fill="none" stroke="{INK}" stroke-width="4"/>'
            # bomber jacket
            f'<path d="M170 334C128 344 82 358 66 446H196C192 408 184 366 170 334Z" fill="#ff3f8f" stroke="{INK}" stroke-width="6" stroke-linejoin="round"/>'
            f'<path d="M264 334C306 344 352 358 370 446H240C244 408 252 366 264 334Z" fill="#ff3f8f" stroke="{INK}" stroke-width="6" stroke-linejoin="round"/>'
            f'<path d="M80 446C88 402 104 380 128 366L112 446ZM356 446C350 408 336 384 314 368L326 446Z" fill="#c91f74"/>'
            f'<path d="M170 334C160 336 150 339 146 342C158 366 176 388 192 398C188 372 180 352 170 334ZM264 334C274 336 284 339 288 342C276 366 260 388 246 398C248 372 254 352 264 334Z" fill="#ffd447" stroke="{INK}" stroke-width="5" stroke-linejoin="round"/>'
            # mission patch
            f'<g transform="translate(150 388)"><circle r="19" fill="#2b1463" stroke="#ffd447" stroke-width="4"/><g transform="scale(.4 .28) rotate(-20)">'
            f'<path d="{spiral()}" fill="none" stroke="#4fd8ff" stroke-width="8" stroke-linecap="round"/><path d="{spiral(phase=math.pi)}" fill="none" stroke="#ff8fc6" stroke-width="8" stroke-linecap="round"/><circle r="9" fill="#fff"/></g></g>')
    face = (f'<path d="M144 188C140 142 172 120 214 120C258 120 290 144 286 192C284 248 260 298 216 302C170 300 148 246 144 188Z" fill="{SKIN}" stroke="{INK}" stroke-width="5.5"/>'
            f'<path d="M286 192C284 248 260 298 216 302C206 301 198 299 190 295C238 292 264 246 266 168C280 172 286 180 286 192Z" fill="{SHADE}" opacity=".55"/>'
            f'<ellipse cx="164" cy="243" rx="15" ry="9" fill="{BLUSH}" opacity=".5"/><ellipse cx="266" cy="243" rx="14" ry="9" fill="{BLUSH}" opacity=".5"/>'
            f'<path d="M158 238l4 7M167 237l4 7M259 238l4 7M268 237l4 7" stroke="#d9534f" stroke-width="2.4" stroke-linecap="round" opacity=".6"/>'
            + eye(184, -1) + eye(246, 1) +
            f'<path d="M160 193C170 184 186 183 200 190" fill="none" stroke="{INK}" stroke-width="7.5" stroke-linecap="round"/>'
            f'<g class="brow"><path d="M230 184C242 172 260 172 271 184" fill="none" stroke="{INK}" stroke-width="7.5" stroke-linecap="round"/></g>'
            f'<path d="M213 230C211 240 209 245 214 248C218 250 222 248 224 246" fill="none" stroke="#a45f38" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/>'
            # lopsided grin
            f'<path d="M182 260C204 266 230 264 252 251C252 274 238 287 219 288C200 288 186 278 182 260Z" fill="#8a1f45" stroke="{INK}" stroke-width="4.6" stroke-linejoin="round"/>'
            f'<path d="M185 261C205 266 230 264 250 253C249 260 247 264 244 267C226 273 204 274 188 270C186 267 185 264 185 261Z" fill="#fff"/>'
            f'<path d="M202 284C212 277 228 277 236 281C226 289 210 290 202 284Z" fill="#ff7d92"/>'
            f'<path d="M251 247C254 247 257 249 257 253M178 256C178 259 179 262 182 263" fill="none" stroke="{INK}" stroke-width="4" stroke-linecap="round"/>')
    fringe = (f'<path d="M198 98C150 104 128 146 130 196C131 224 136 246 142 262C150 236 146 212 156 192C168 166 192 152 204 122C222 152 262 160 278 196C286 216 284 240 290 262'
              f'C300 240 306 212 302 180C296 126 258 92 198 98Z" fill="{HAIR}"/>'
              f'<path d="M142 262C150 236 146 212 156 192C168 166 192 152 204 122C222 152 262 160 278 196C286 216 284 240 290 262" fill="none" stroke="{INK}" stroke-width="5.5" stroke-linejoin="round" stroke-linecap="round"/>'
              f'<path d="M150 156C160 134 174 120 190 112M142 184C144 176 146 170 148 166M228 116C254 124 274 142 284 166" fill="none" stroke="{SHINE}" stroke-width="6" stroke-linecap="round"/>'
              f'<path d="M204 122C202 112 200 104 198 98" stroke="{INK}" stroke-width="4" stroke-linecap="round"/>')
    ear = (f'<g transform="translate(290 268)"><circle r="7" fill="#ffd447" stroke="{INK}" stroke-width="3.5"/><path d="M0 7V14" stroke="{INK}" stroke-width="3"/><g transform="translate(0 22)">{star(0, 0, 10, "#4fd8ff", 0).replace(chr(116) + "w", "st", 1)}</g></g>')
    lens = lambda x: f'M{x} 116H{x + 60}C{x + 62} 142 {x + 50} 158 {x + 30} 158C{x + 10} 158 {x - 2} 142 {x} 116Z'
    shades = (f'<g class="shades"><path d="M146 122C140 126 134 130 130 136M286 122C292 126 298 130 302 136" stroke="{INK}" stroke-width="7" stroke-linecap="round"/>'
              f'<path d="{lens(149)}{lens(223)}" fill="url(#rv-lens)" stroke="{INK}" stroke-width="6.5" stroke-linejoin="round"/><path d="M206 122H226" stroke="{INK}" stroke-width="7"/>'
              f'<g clip-path="url(#rv-lenses)"><path class="glint" d="M168 108L152 166H166L182 108ZM190 108L174 166H180L196 108Z" fill="#fff" opacity=".75"/>'
              f'<circle cx="188" cy="136" r="4" fill="#fff3c4"/><circle cx="262" cy="136" r="4" fill="#fff3c4"/><circle cx="188" cy="136" r="10" fill="#fff" opacity=".25"/><circle cx="262" cy="136" r="10" fill="#fff" opacity=".25"/></g></g>')
    arm = (f'<g class="arm"><path d="M330 446C330 400 336 366 344 340L394 346C398 380 402 410 398 446Z" fill="#ff3f8f" stroke="{INK}" stroke-width="6" stroke-linejoin="round"/>'
           f'<path d="M376 372C380 400 382 420 380 446H398C402 410 398 380 394 346Z" fill="#c91f74"/>'
           f'<path d="M340 344C356 336 382 338 398 348L394 364C380 354 356 352 340 360Z" fill="#ffd447" stroke="{INK}" stroke-width="5" stroke-linejoin="round"/>'
           # hand: a V sign, palm to the viewer, thumb folded across
           f'<path d="M346 344C336 330 334 312 338 296L318 232C314 218 333 211 339 225L362 278L380 222C385 208 404 214 400 229L388 290C394 306 396 328 392 346C378 340 362 339 346 344Z" fill="{SKIN}" stroke="{INK}" stroke-width="5.5" stroke-linejoin="round"/>'
           f'<path d="M352 300C352 286 368 284 371 296C374 284 390 286 390 300C390 312 384 318 376 318" fill="{SKIN}" stroke="{INK}" stroke-width="4.4" stroke-linecap="round" stroke-linejoin="round"/>'
           f'<path d="M339 302C334 312 340 326 352 326C364 328 376 324 378 314C380 306 370 303 362 307C354 310 348 306 339 302Z" fill="{SKIN}" stroke="{INK}" stroke-width="4.6" stroke-linejoin="round"/>'
           f'<path d="M322 229C321 220 332 217 335 226L336 230L324 234ZM384 224C388 215 398 218 396 228L395 232L383 228Z" fill="#ff3f8f"/>'
           f'<g class="orb"><circle cx="362" cy="172" r="40" fill="url(#rv-orb)"/><circle cx="362" cy="172" r="21" fill="#fff3c4" stroke="{INK}" stroke-width="5"/>'
           f'<path d="M349 173q4 -10 8 0t8 0t8 0" fill="none" stroke="#ff3f8f" stroke-width="4.4" stroke-linecap="round" stroke-linejoin="round"/>'
           f'<g class="ring"><path d="M332 172A30 30 0 0 1 362 142M392 172A30 30 0 0 1 362 202" fill="none" stroke="#4fd8ff" stroke-width="5" stroke-linecap="round"/></g></g></g>')
    style = re.sub(r"(^|[}\n])\.(?!cool)", r"\1.riya .", STYLE).replace(".cool ", ".riya.cool ").replace("{*{", "{.riya *{")
    return (f'<svg xmlns="http://www.w3.org/2000/svg" class="riya" viewBox="0 0 440 440" role="img" aria-labelledby="rt rd"><title id="rt">Riya</title>'
            f'<desc id="rd">Cartoon astronomer with long dark hair, one eyebrow raised and a confident grin, in a hot pink bomber jacket, making a V sign with a glowing X-ray photon above it.</desc>'
            f'<style>{style}</style><defs><clipPath id="rv-disc"><circle cx="220" cy="226" r="190"/></clipPath><clipPath id="rv-body"><path d="M0 0H440V226H410A190 190 0 0 1 30 226H0Z"/></clipPath>'
            f'<clipPath id="rv-lenses"><path d="{lens(149)}{lens(223)}"/></clipPath>'
            f'<radialGradient id="rv-glow" cx="50%" cy="42%"><stop offset="0" stop-color="#ff5ca8" stop-opacity=".75"/><stop offset=".55" stop-color="#ff5ca8" stop-opacity=".18"/><stop offset="1" stop-color="#ff5ca8" stop-opacity="0"/></radialGradient>'
            f'<radialGradient id="rv-orb"><stop offset="0" stop-color="#fff3c4"/><stop offset=".5" stop-color="#ffd447" stop-opacity=".55"/><stop offset="1" stop-color="#ff5ca8" stop-opacity="0"/></radialGradient>'
            f'<linearGradient id="rv-lens" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#20104d"/><stop offset=".55" stop-color="#7b2ff0"/><stop offset="1" stop-color="#ff5ca8"/></linearGradient>'
            f'<linearGradient id="rv-rim" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#4fd8ff"/><stop offset=".5" stop-color="#ff5ca8"/><stop offset="1" stop-color="#ffd447"/></linearGradient></defs>'
            f'{bg}<g clip-path="url(#rv-body)"><g class="who"><g class="head">{hair_back}</g>{body}<g class="head">{face}{fringe}{ear}{shades}</g></g>{arm}</g></svg>')


if __name__ == "__main__":
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(avatar())
