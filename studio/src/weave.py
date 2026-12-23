"""A single browser band. The sheets align along a closed 3D curve, then the
camera moves inside it. Projection, lighting and occlusion share the mesh."""

import math
from functools import lru_cache as cache

import cv2 as cv
import numpy as np

from base import H, Plate, W, blur, finish, mosaic, out, paper, pix, s, unit, zoom
from interfaces import headline, window
from studio import Target, axes, context, faces, normalize
from titles import text_claim
from worlds import blend, sm

VS = """#version 330
in vec3 pos;
in vec3 uvw;
in vec3 normal;

out vec3 uv;
out vec3 n;
out vec3 wpos;

void main(){
  float d=2420.-pos.z;
  gl_Position=vec4(pos.x*(2420./960.),-pos.y*(2420./540.),d-950.,d);
  uv=uvw; n=normal; wpos=pos;
}
"""
FS = """#version 330
uniform sampler2DArray web;
uniform float time;
uniform float joined;
in vec3 uv;
in vec3 n;
in vec3 wpos;

out vec4 color;
void main(){
  vec3 norm=normalize(n);
  vec3 view=normalize(vec3(0.,0.,2420.)-wpos);
  vec3 nd=(dot(norm,view)>0.) ? norm : -norm;
  float nv=max(.0,dot(nd,view));
  vec3 look=reflect(-view,nd);
  vec3 tex=uv;
  if(dot(norm,view)<0.)tex.x=1.-tex.x;
  vec3 ink=texture(web,tex).rgb;
  vec2 sz=vec2(1120.,648.);
  vec2 loc=(.5-abs(uv.xy-.5))*sz;
  float corner=10.*(1.-joined);
  float sdf=length(max(corner-loc,0.))-corner;
  if(sdf>.1)discard;
  float edge=min(loc.x,loc.y);
  float light=dot(nd,normalize(vec3(-.3,-.74,.65)))*.5+.5;
  float atrium=exp(-pow(abs(look.x*.92+look.z*.3-.46*look.y-.16)*4.,2.));
  float strip=exp(-pow(abs(look.x*1.1-.48*look.y-.05*time-.08)*14.,2.));
  float rim=pow(1.-nv,3.);
  vec3 gloss=vec3(.69,.78,1.)*(.30*rim+.09*atrium+.16*strip*(.28+rim))*(.5+.5*joined);
  gloss+=vec3(.76,.80,.81)*.25*exp(-abs(look.x+.24*look.y+.63)*47.);
  float dark=smoothstep(-470.,250.,wpos.z);
  ink*= (.70+.36*light)*mix(.83,1.,dark);
  ink+=gloss;
  // Polished aluminium lips on the long outside rails, hairline joins between sites.
  float rail=1.-smoothstep(1.3,4.,loc.y);
  float hinge=1.-smoothstep(.2,2.,loc.x);
  float mirror=.57+.39*cos(look.x*11.+look.y*4.+time*.13);
  ink=mix(ink,vec3(.88,.94,1.)*mirror,max(rail,hinge*.68));
  // A glint rides the joined bezel on both sides of the film.
  float along=(uv.z+uv.x-time*.71-6.)*.785398;
  float flash=pow(max(0.,cos(along)),19.)*smoothstep(-2.,1.,time);
  ink+=mix(vec3(.48,.78,1.),vec3(1.,.75,.39),uv.y)*
         (flash*(2.5*exp(-loc.y*.21)+.53*exp(-loc.y*.031))+.11*exp(-loc.y*.037))*joined;
  if(edge<.6) ink+=vec3(.24);
  color=vec4(ink,clamp(.50+wpos.z/1650.,.04,1.));
}
"""

# Their centres follow a travelling roll around the original headline.
# Start, x, y, depth, width on screen, roll, yaw and pitch.
POSES = [
    (115, -607, -415, -365, 757, -6, 9, 4),
    (116, -72, -435, -238, 733, 1, -6, -2),
    (117, 593, -302, -119, 720, 5, -11, 2),
    (119, 734, 202, -16, 699, -4, -10, 5),
    (120, 287, 391, 69, 748, 2, -3, -5),
    (121, -362, 390, 145, 787, 3, 7, -4),
    (122, -684, 64, 200, 717, -5, 13, 2),
    (123, 76, 15, 320, 901, 2, -2, -3),
]
TILES = [0, 3, 2, 1, 7, 10, 9, 13]
NX = 91
NY = 9


def launch_page(k):
    page = Plate(0, 1120, 648)
    page.blit(headline(k) if k < 4 else window(k))
    return page.img


@cache(1)
def setup():
    ctx = context()
    shader = ctx.program(vertex_shader=VS, fragment_shader=FS)
    ims = np.stack([launch_page(i) for i in TILES])
    material = ctx.texture_array((1120, 648, len(ims)), 3, ims.tobytes(), alignment=1)
    material.repeat_x = material.repeat_y = False
    material.build_mipmaps()
    material.anisotropy = min(8.0, ctx.max_anisotropy)
    idx = faces(NX, NY)
    ix = np.concatenate([idx + i * NX * NY for i in range(len(ims))])
    ibo = ctx.buffer(ix.astype("i").tobytes())
    vbo = ctx.buffer(reserve=NX * NY * 9 * 4 * len(ims))
    va = ctx.vertex_array(shader, [(vbo, "3f 3f 3f", "pos", "uvw", "normal")], ibo)
    target = Target(2496, 1404)
    return material, shader, vbo, va, target


def path(a):
    x = 713 * np.sin(a)
    y = -284 * np.sin(2 * a)
    z = 353 * np.cos(a)
    return np.stack((x, y, z), -1)


@cache(1)
def arc():
    tt = np.linspace(0, math.tau, 3001)
    d = np.linalg.norm(np.diff(path(tt), axis=0), axis=1)
    u = np.r_[0, np.cumsum(d)]
    return u / u[-1], tt, u[-1]


def centre_and_width(k, f):
    distances, ts, total = arc()
    # Arc-length coordinates keep the content moving at equal speed through each turn.
    q = unit(f, 123, 146)
    roll = -0.48 + (f - 136) * 0.114 + 0.13 * s(f, 127, 137)
    a = np.interp(((np.linspace(0, 1, NX) + k - 7 + roll) / len(TILES)) % 1, distances, ts)
    P = path(a)
    t = normalize(path(a + 0.0001) - path(a - 0.0001))
    # Transport the tangent plane from the front crossing to the back crossing.
    b = normalize(np.cross(t, np.cross([0, 1, 0], t)))
    n = normalize(np.cross(t, b))
    twist = 0.27 * np.sin(2 * a + 0.42) + 0.45 * np.cos(a - 0.25) + 0.38 * (1.0 - q)
    b = b * np.cos(twist[:, None]) + n * np.sin(twist[:, None])
    v = (np.linspace(-0.5, 0.5, NY))[:, None, None]
    width = total / len(TILES) * 0.584
    # Carry some bending through the width like a stiff, coated screen.
    shell = P[None] + b[None] * v * width - n[None] * (v**2) * 13.0
    return shell


def shape(k, f):
    hit, x, y, z, w, ang, yaw, pitch = POSES[k]
    age = f - hit
    lead = out(unit(age, 0, 3))
    # The first and last surfaces start close to the original screen-recording angles.
    a = 1.0 - lead
    entry = 1 - (0.11 + 0.12 * (k == 7)) * a
    x += np.sign(x) * (82 if k != 7 else 380) * a
    y += np.sign(y) * 58 * a - 19 * lead
    w *= entry * (1.0 - 0.003 * age)
    u, v = np.meshgrid(np.linspace(-0.5, 0.5, NX), np.linspace(-0.5, 0.5, NY))
    a0 = 0.05 * np.sin(u * 2.7 + v * 0.75 + pitch) + 0.065 * a * np.cos(u * 6)
    d = 1 - z / 2420.0
    flat = (
        np.stack((u, v * 0.57857, a0), axis=2) * w @ axes(pitch, yaw + 23 * a, ang - 7 * a).T
        + np.float32([x, y, 0])
    ) * d
    flat[:, :, 2] += z
    # Release the corners first to peel each page from the previous one.
    twist = centre_and_width(k, f)
    cam = axes(13 - 19 * s(f, 126, 141), -34 + 46 * s(f, 124, 141), -13 + 16 * s(f, 125, 140))
    twist = twist @ cam.T
    lock = sm(
        124 - 0.7 + 1.4 * (k % 3) + 1.85 * (u - 0.5),
        133 + 0.38 * (k % 3) + 1.4 * (u + 0.5),
        float(f),
    )
    settle = 1.03 + 0.20 * (1 - s(f, 127, 139)) - 0.075 * s(f, 134, 141)
    new = twist * settle
    mesh = flat + (new - flat) * lock[:, :, None]
    mesh[:, :, 2] += np.sin(lock * math.pi) * (
        104 * np.cos(u * math.pi * 1.84 + k) + 65 + 30 * (k % 3)
    )
    # Dolly into the right opening. Angular momentum carries into the letter shot.
    q = unit(f, 140, 146.8) ** 2.1
    mesh = mesh @ axes(3 * q, 6 * q, -12 * q).T
    mesh[:, :, 0] -= 520 * q
    mesh[:, :, 1] -= 36 * q
    mesh[:, :, 2] += 420 * q
    tangent = np.gradient(mesh, axis=1)
    norm = normalize(np.cross(tangent, np.gradient(mesh, axis=0)))
    # Increase the focal length fast as we cross the aperture.
    mesh[:, :, :2] *= (1.0 - unit(f, 141.0, 146.79) ** 2.3 * 0.97) ** -1.54
    return np.dstack((mesh, u + 0.5, v + 0.5, np.full_like(v, k), norm))


def raw_surfaces(f):
    material, shader, vbo, va, tar = setup()
    tar.start(0, 0, 0, 0)
    material.use(0)
    shader["time"].value = f - 135
    shader["joined"].value = s(f, 124, 133)
    count = sum(f >= start for start, *_ in POSES)
    data = np.array([shape(i, f) for i in range(count)], dtype="f")
    vbo.write(data.tobytes())
    va.render(vertices=count * (NX - 1) * (NY - 1) * 6)
    return tar.read()


@cache(1)
def destination():
    from matrix import allshot

    return allshot(147)


def aperture(f, mask):
    # The portal matte is bounded by the inside edge of the real geometry.
    q = unit(f, 140, 146.8) ** 2.1
    x = int(960 + 429 * (1.0 - q))
    y = int(540 + 37 * (1.0 - q))
    mask = cv.morphologyEx(mask.astype("uint8"), cv.MORPH_CLOSE, np.ones((6, 6), "uint8"))
    if mask[y, x]:
        return np.zeros_like(mask)
    cv.floodFill(mask, None, (x, y), 2)
    return cv.dilate((mask == 2).astype("uint8"), np.ones((7, 7), "uint8"))


def composite(f, im=None):
    if im is None:
        im = raw_surfaces(f)
    depth = im[:, :, 3].copy()
    on = depth > 0
    # A variable-radius occlusion shadow separates the folds at the crossing.
    z = depth.astype("float32") / 255
    shadow = np.maximum(0, (blur(z, 42) - z) * 1.13)
    shadow += np.maximum(0, blur(z, 12) - z) * 0.62
    back = text_claim(int(f)) if f < 123 else paper().copy()
    ink = im[:, :, :3]
    lay = np.roll(blur(on.astype("float32"), 25), 14, axis=0)
    plate = pix(back * (1.0 - 0.39 * lay[:, :, None]))
    if f > 141:
        gate = aperture(f, on) * s(f, 141, 144.6)
        to_centre = 1 - unit(f, 141, 147) ** 2.1
        behind = zoom(
            destination(),
            1 - 0.46 * to_centre,
            tx=345 * to_centre,
            ty=49 * to_centre,
            alpha=-23 * to_centre,
        )
        plate = pix(blend(plate, behind, gate.astype("f")))
    return np.where(on[..., None], pix(ink * (1.0 - np.minimum(shadow, 0.7))[:, :, None]), plate)


def pages(f, raw=False):
    im = composite(f)
    if raw:
        return im
    if 126 <= f <= 133 or 144 <= f <= 146:
        # Short, continuous shutter for strong acceleration. Accumulate colour and visibility
        # on the graphics card's transparent background, then expose over the sharp print.
        shutter = 0.110 if f < 143 else 0.103
        acc = np.zeros_like(im, dtype="float32")
        opacity = np.zeros((H, W), dtype="float32")
        for d in np.linspace(-shutter, shutter, 8):
            sample = raw_surfaces(f + d)
            acc += sample[:, :, :3]
            opacity += np.float32(sample[:, :, 3] > 0)
        amt = 0.66 / 8
        im = pix(im * (1 - amt * opacity[:, :, None]) + acc * amt)
    if f >= 145:
        tiles = mosaic(im, c=19 if f == 145 else 27, gamma=1.09)
        im = cv.addWeighted(im, 0.74 if f == 145 else 0.29, tiles, 0.28 if f == 145 else 0.74, 0)
        if f == 146:
            im = cv.addWeighted(im, 0.78, destination(), 0.40, 0)
    return finish(im, f, 0.053, 0.085, 0.92, 0.61, 1 if f > 142 else 0)
