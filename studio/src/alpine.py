"""Frustum-aligned mountain terrain with a mirrored camera under the water.
Rendering the two views separately lets the waves refract the peaks and sky
without disturbing the foreground shoreline.
"""

from functools import lru_cache as cache

import cv2 as cv
import numpy as np

from base import H, W, grid, pix, s, unit
from studio import Target, context, faces, normalize
from worlds import blend, dye, fbm, sm

VS = """#version 330
in vec3 position;
in vec3 normal;
in float ridges;
uniform vec3 camera;
uniform float water;
uniform float horizon;
out vec3 local;
out vec3 n;
out float detail;
void main(){
    vec3 v=vec3(position.x,position.y*water,position.z)-camera;
    gl_Position=vec4(1170.*v.x/960.,((540.-horizon)*v.z+1170.*v.y)/540.,v.z-.33,v.z);
    local=position; n=normal; detail=ridges;
}
"""
FS = """#version 330
uniform float sun;
uniform float elapsed;
in vec3 local;
in vec3 n;
in float detail;
out vec4 ink;
void main(){
    if(local.y<.0)discard;
    vec3 normal=normalize(n);
    vec3 l=normalize(vec3(-1.05,2.77,4.35)-local);
    float d=local.z;
    float h=local.y/d;
    float altitude=smoothstep(.11,.34,h+.066*detail);
    float snow=altitude*smoothstep(.26,.65,normal.y+detail*.29);
    float diffuse=max(0.,dot(normal,l));
    float ao=clamp(.65+.13*detail+h,.3,1.);
    float edge=pow(1.-clamp(normal.y,0.,1.),2.);
    float haze=smoothstep(1.3,9.3,d);
    float power=.14+sun*1.15;
    vec3 base=mix(vec3(.021,.026,.057),vec3(.39,.54,.79),snow);
    vec3 moonlight=base*ao*(.12+diffuse*.55)*power;
    moonlight+=vec3(.093,.157,.29)*(.19+.63*diffuse)*power*(.16+altitude*.84);
    vec3 mist=mix(vec3(.19,.28,.65),vec3(.94,.38,.72),haze*.62);
    float wash=(.19+sun*.64)*haze;
    float back=exp(-pow(abs((local.x+.18*d)/(2.17+.12*d)),2.));
    moonlight+=vec3(.37,.29,.69)*haze*edge*diffuse*sun*ao*.28;
    moonlight+=vec3(.041,.107,.136)*sun*pow(max(0.,diffuse),3.);
    vec3 distant=mist*(1.16+back*.04)+vec3(.62,.44,.33)*sun*back*exp(-abs(h)*10.);
    vec3 view=mix(moonlight,distant,clamp(wash*.78,0.,.91));
    // lights along the shoreline
    float lamps=fract(78.231*sin(dot(floor(local.xz*vec2(184.,125.)),vec2(74.888,32.4))));
    float road=exp(-abs(local.y-.013)*119.)*smoothstep(.97,.998,lamps)*smoothstep(1.,3.,d);
    view+=vec3(1.,.51,.19)*road*(.8+detail*.14);
    ink=vec4(view,1.);
}
"""


@cache(1)
def terrain():
    """Mountain positions, normals and detail shared by the lake and survey camera."""
    nx, ny = 1001, 252
    u, v = grid(nx, ny)
    z = 1.09 + ((v + 1) * 0.5) ** 1.37 * 9.54
    xf = u * 0.99
    x = xf * z
    # Cut a valley and a reservoir into a rangy, ridged height field.
    field = fbm(nx, ny, 10, 9, 928, 0.57)
    crag = fbm(nx, ny, 36, 21, 817, 0.68)
    detail = fbm(nx, ny, 75, 47, 218, 0.63)
    valley = abs(xf + 0.14 + 0.07 * np.sin(z * 1.2))
    peak = sm(0.045, 0.65, valley)
    hills = (
        0.097
        + peak * 0.172
        + 0.051 * field
        + 0.014 * crag
        - 0.034 * abs(crag + 0.35 * field)
        + 0.004 * detail
    )
    hills += 0.073 * np.sin(z * 3.1 + 0.43 * field) + 0.05 * np.cos(0.48 * z + xf * 7.0)
    hills += 0.082 * sm(0.74, 0.97, xf) + 0.065 * sm(0.35, 0.52, xf) * sm(0.91, 0.53, xf)
    shore = sm(0.35, 2.8, z - 1.6 * sm(0.67, 0.0, valley))
    y = z * (hills * shore - 0.117 * (1.0 - shore))
    y += 0.033 * z * (detail * 0.19 + sm(4.0, 8.0, z) - 0.48)
    y = cv.GaussianBlur(y, (0, 0), 0.75) * 0.68
    pos = np.stack((x, y, z), axis=-1).astype("f")
    normals = normalize(np.cross(np.gradient(pos, axis=0), np.gradient(pos, axis=1)))
    return np.dstack((pos, normals, detail)).astype("f")


@cache(1)
def setup():
    data = terrain()
    ny, nx = data.shape[:2]
    ctx = context()
    shader = ctx.program(vertex_shader=VS, fragment_shader=FS)
    vbo = ctx.buffer(data.tobytes())
    inds = ctx.buffer(faces(nx, ny).astype("i").tobytes())
    vao = ctx.vertex_array(shader, [(vbo, "3f 3f 1f", "position", "normal", "ridges")], inds)
    return shader, vao, Target(1920, 1080)


def lens(f):
    pitch = s(f, 263.0, 277.0)
    return 650.0 + 125.0 * pitch + 12 * s(f, 277, 293) - 33 * unit(f, 290.0, 295.0) ** 2


def exposure(f):
    return float(
        np.interp(
            f,
            [256, 263, 266, 267, 269, 273, 275, 276, 277, 278, 281, 287, 294],
            [0, 0.013, 0.26, 0.38, 0.12, 0.19, 0.015, 0.61, 1.52, 1.17, 0.77, 0.71, 0.82],
        )
    )


def ridges(f, reflection):
    shader, vao, target = setup()
    t = unit(f, 258, 295)
    shader["water"].value = -1.0 if reflection else 1.0
    shader["horizon"].value = lens(f)
    shader["camera"].value = (-0.09 + 0.22 * t, 0.129 + 0.054 * t, 0.49 * t)
    shader["sun"].value = exposure(f)
    target.start(0, 0, 0, 0)
    vao.render()
    return target.read()


@cache(1)
def ripples():
    a = fbm(W, 496, 33, 265, 87, 0.66, 5)
    b = fbm(W, 496, 55, 147, 65, 0.66, 4)
    return a, b


def lake(f, env, front=None):
    # The upper pass is also the environment map of the far water.
    hz = round(lens(f))
    mirror = ridges(f, True)
    hills = ridges(f, False)
    n = H - hz
    depth = np.arange(n, dtype="f")[:, None] / n
    x = np.arange(W, dtype="f")[None, :]
    u, v = ripples()
    u = np.roll(u, 2 * (f - 260), axis=1)[:n]
    v = np.roll(v, -(f - 260), axis=0)[:n]
    tx = x + (2.0 + 8 * depth) * (u * 0.62 + 0.4 * v)
    scale = np.power(depth, 0.88)
    ty = hz - (depth * n) * (1.26 + depth * 0.87) + (4.0 + 44.0 * scale) * (u * 0.48 + v * 0.74)
    reflected = cv.remap(
        env if front is None else cv.add(env, front),
        tx,
        ty,
        cv.INTER_LINEAR,
        borderMode=cv.BORDER_REFLECT_101,
    )
    cut = cv.remap(
        mirror,
        tx,
        hz + depth * n + (1.6 + 17 * scale) * (u * 0.34 + 0.56 * v),
        cv.INTER_LINEAR,
        borderMode=cv.BORDER_REFLECT_101,
    )
    water = blend(reflected, cut[:, :, :3], cut[:, :, 3].astype("f") / 255.0)
    glint = sm(0.96, 1.98, u - 0.43 * v) * np.exp(-abs(x - 730) / 162.0)
    strength = 0.59 - 0.29 * depth + 0.068 * v
    water = (
        water * strength[:, :, None] + dye(glint * exposure(f), "c1cfef") + np.float32([1, 3, 9])
    )
    im = env.copy()
    im[hz:] = pix(water)
    im = pix(blend(im, hills[:, :, :3], hills[:, :, 3].astype("f") / 255.0))
    return im if front is None else cv.add(im, front)
