"""Small offscreen 3D stage shared by the paper, terrain and aerial shots."""

import os
from functools import lru_cache as cache

import cv2 as cv
import moderngl as gl
import numpy as np

from base import H, W

os.environ.setdefault("LP_NUM_THREADS", "2")


@cache(1)
def context():
    c = gl.create_standalone_context(require=330, backend="egl")
    return c


def normalize(x):
    return x / np.maximum(np.linalg.norm(x, axis=-1, keepdims=True), 1e-8)


def axes(a, b, c):
    x, y, z = np.radians([a, b, c])
    sa, sb, sc = np.sin([x, y, z])
    ca, cb, cc = np.cos([x, y, z])
    pitch = np.array([[1.0, 0, 0], [0, ca, -sa], [0, sa, ca]])
    yaw = np.array([[cb, 0, sb], [0, 1, 0], [-sb, 0, cb]])
    roll = np.array([[cc, -sc, 0], [sc, cc, 0], [0, 0, 1]])
    return (roll @ yaw @ pitch).astype("f")


def faces(w, h):
    q = np.arange(w * h, dtype="i").reshape(h, w)[:-1, :-1].ravel()
    return np.stack((q, q + 1, q + w, q + w, q + 1, q + w + 1), axis=1).ravel()


class Target:
    def __init__(self, w=W, h=H, channels=4):
        ctx = context()
        self.w, self.h = w, h
        self.channels = channels
        self.image = ctx.texture((w, h), channels, dtype="f1")
        self.depth = ctx.depth_renderbuffer((w, h))
        self.buffer = ctx.framebuffer([self.image], self.depth)

    def start(self, *co):
        ctx = context()
        self.buffer.use()
        ctx.enable_only(gl.DEPTH_TEST)
        ctx.depth_func = "<="
        ctx.viewport = 0, 0, self.w, self.h
        ctx.wireframe = False
        ctx.depth_mask = True
        self.buffer.clear(*co)

    def read(self, w=W, h=H):
        px = np.frombuffer(
            self.buffer.read(components=self.channels, alignment=1), np.uint8
        ).reshape((self.h, self.w, self.channels))[::-1]
        if (w, h) == (self.w, self.h):
            return px.copy()
        return cv.resize(px, (w, h), interpolation=cv.INTER_AREA)

    def release(self):
        for x in (self.buffer, self.depth, self.image):
            x.release()


# Camera-space sprites swept between two shutter samples. A soft centre and
# rounded ends keep subpixel streaks legible after downsampling and H.264.
STREAK_VS = """#version 330
in vec2 corner;
in vec2 start;
in vec2 stop;
in vec3 dye;
in float radius;
out vec3 power;
out vec2 uv;
flat out float len;
void main(){
    vec2 d=stop-start;
    float l=length(d), w=max(radius,.54);
    vec2 tangent=l>.01?d/l:vec2(1.,0.);
    vec2 along=(stop+start)*.5+(l*.5+2.6*w)*corner.x*tangent;
    vec2 shift=vec2(-tangent.y,tangent.x)*corner.y*w*2.6;
    vec2 pos=(along+shift-vec2(960.,540.))/vec2(960.,-540.);
    gl_Position=vec4(pos,0.,1.);
    len=l*.5/w;
    uv=corner*vec2(len+2.6,2.6);
    power=dye*min(1.,radius/.54);
}"""
STREAK_FS = """#version 330
in vec3 power;
in vec2 uv;
flat in float len;
out vec4 color;
void main(){
    float x=max(abs(uv.x)-len,0.);
    float d=x*x+uv.y*uv.y;
    color=vec4(power*exp(-1.5*d),0.);
}"""


@cache(1)
def _streak_system():
    ctx = context()
    shader = ctx.program(vertex_shader=STREAK_VS, fragment_shader=STREAK_FS)
    q = ctx.buffer(np.float32([(-1.0, -1.0), (1.0, -1.0), (-1.0, 1.0), (1.0, 1.0)]).tobytes())
    points = ctx.buffer(reserve=65536 * 8 * 4)
    va = ctx.vertex_array(
        shader, [(q, "2f", "corner"), (points, "2f 2f 3f 1f /i", "start", "stop", "dye", "radius")]
    )
    return Target(W, H, 3), points, va


def streaks(a, b, color, width):
    tar, vbo, va = _streak_system()
    ctx = context()
    tar.start(0, 0, 0, 0)
    ctx.enable_only(gl.BLEND)
    ctx.blend_func = (gl.ONE, gl.ONE)
    points = np.column_stack((a, b, color, width)).astype("f")
    for start in range(0, len(points), 65536):
        batch = points[start : start + 65536]
        vbo.write(batch.tobytes())
        va.render(mode=gl.TRIANGLE_STRIP, vertices=4, instances=len(batch))
    return tar.read()


QUAD_VS = """#version 330
out vec2 uv;
void main(){
    vec2 tri=vec2((gl_VertexID<<1)&2,gl_VertexID&2);
    uv=vec2(tri.x,1.-tri.y);
    gl_Position=vec4(tri*2.-1.,0.,1.);
}
"""


def upload(data, wrap=True):
    h, w = data.shape[:2]
    tex = context().texture(
        (w, h), data.shape[2] if data.ndim == 3 else 1, data.tobytes(), alignment=1
    )
    tex.repeat_x = tex.repeat_y = wrap
    tex.build_mipmaps()
    return tex
