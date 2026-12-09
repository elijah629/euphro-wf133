#!/usr/bin/env python3
"""Offscreen GLES2 triangle via the real Lima render node.
Run under an ARMv7 rootfs with Mesa EGL/GBM/GLES and Python 3.
Fails if the renderer is not Lima/Mali-400 or pixel readback is wrong.
"""
import ctypes as C
import glob
import os
import sys

I = C.c_int
U = C.c_uint
P = C.c_void_p
F = C.c_float
S = C.c_char_p
def lib(name):
    return C.CDLL(name)
def bind(l, name, restype, args):
    f = getattr(l, name)
    f.restype = restype
    f.argtypes = args
    return f
egl = lib("libEGL.so.1")
gbm = lib("libgbm.so.1")
gl = lib("libGLESv2.so.2")
def e(name, ret, *args): return bind(egl, name, ret, args)
def g(name, ret, *args): return bind(gl, name, ret, args)
def arr(*values): return (I*len(values))(*values)
def check(ok, message):
    if not ok: raise RuntimeError(message)

nodes = sys.argv[1:] or glob.glob("/dev/dri/renderD*")
check(nodes, "No DRM render node")
fd = os.open(nodes[0], os.O_RDWR)
dev = bind(gbm,"gbm_create_device",P,[I])(fd)
check(dev,"gbm_create_device")
getproc = e("eglGetProcAddress",P,S)
addr = getproc(b"eglGetPlatformDisplayEXT")
check(addr,"EGL platform extension unavailable")
display = C.CFUNCTYPE(P,U,P,P)(addr)(0x31D7,dev,None) # EGL_PLATFORM_GBM_KHR
check(display,"EGL display")
major,minor = I(),I()
check(e("eglInitialize",U,P,P,P)(display,C.byref(major),C.byref(minor)),"eglInitialize")
check(e("eglBindAPI",U,U)(0x30A0),"eglBindAPI GLES")
cfg,num = P(),I()
attrs=arr(0x3033,4,0x3040,4,0x3024,8,0x3023,8,0x3022,8,0x3038)
check(e("eglChooseConfig",U,P,P,P,I,P)(display,attrs,C.byref(cfg),1,C.byref(num)) and num.value,"EGL config")
ctx=e("eglCreateContext",P,P,P,P,P)(display,cfg,None,arr(0x3098,2,0x3038))
check(ctx,"EGL context")
check(e("eglMakeCurrent",U,P,P,P,P)(display,None,None,ctx),"EGL surfaceless context")
renderer=g("glGetString",S,U)(0x1F01).decode()
print("GL_RENDERER:",renderer,flush=True)
check(("lima" in renderer.lower() or "mali400" in renderer.lower().replace("-","").replace(" ","")) and not any(x in renderer.lower() for x in ("softpipe","llvmpipe","swrast")),"Not hardware Lima")
tex,fbo=U(),U()
g("glGenTextures",None,I,P)(1,C.byref(tex))
g("glBindTexture",None,U,U)(0x0DE1,tex)
g("glTexParameteri",None,U,U,I)(0x0DE1,0x2801,0x2600)
g("glTexParameteri",None,U,U,I)(0x0DE1,0x2800,0x2600)
g("glTexImage2D",None,U,I,I,I,I,I,U,U,P)(0x0DE1,0,0x1908,64,64,0,0x1908,0x1401,None)
g("glGenFramebuffers",None,I,P)(1,C.byref(fbo))
g("glBindFramebuffer",None,U,U)(0x8D40,fbo)
g("glFramebufferTexture2D",None,U,U,U,U,I)(0x8D40,0x8CE0,0x0DE1,tex,0)
check(g("glCheckFramebufferStatus",U,U)(0x8D40)==0x8CD5,"incomplete FBO")
def shader(kind, source):
    s=g("glCreateShader",U,U)(kind)
    text=C.c_char_p(source)
    g("glShaderSource",None,U,I,P,P)(s,1,C.byref(text),None)
    g("glCompileShader",None,U)(s)
    status=I()
    g("glGetShaderiv",None,U,U,P)(s,0x8B81,C.byref(status))
    if not status.value:
        buf=C.create_string_buffer(4096)
        g("glGetShaderInfoLog",None,U,I,P,P)(s,4096,None,buf)
        raise RuntimeError(buf.value.decode())
    return s
vs=shader(0x8B31,b"attribute vec2 p; void main(){gl_Position=vec4(p,0.,1.);}")
fs=shader(0x8B30,b"precision mediump float; void main(){gl_FragColor=vec4(0.,1.,0.,1.);}")
prog=g("glCreateProgram",U)()
for s in (vs,fs): g("glAttachShader",None,U,U)(prog,s)
g("glBindAttribLocation",None,U,U,S)(prog,0,b"p")
g("glLinkProgram",None,U)(prog)
status=I()
g("glGetProgramiv",None,U,U,P)(prog,0x8B82,C.byref(status))
check(status.value,"shader link failed")
g("glUseProgram",None,U)(prog)
vertices=(F*6)(-0.8,-0.8,0.8,-0.8,0.,0.8)
g("glViewport",None,I,I,I,I)(0,0,64,64)
g("glClearColor",None,F,F,F,F)(1.,0.,0.,1.)
g("glClear",None,U)(0x4000)
g("glVertexAttribPointer",None,U,I,U,U,I,P)(0,2,0x1406,0,0,C.cast(vertices,P))
g("glEnableVertexAttribArray",None,U)(0)
g("glDrawArrays",None,U,I,I)(4,0,3)
g("glFinish",None)()
def pixel(x,y):
    out=(C.c_ubyte*4)()
    g("glReadPixels",None,I,I,I,I,U,U,P)(x,y,1,1,0x1908,0x1401,out)
    return tuple(out)
center,corner=pixel(32,32),pixel(0,0)
print("Center:",center,"Corner:",corner,flush=True)
check(center==(0,255,0,255) and corner==(255,0,0,255),"unexpected pixels")
check(g("glGetError",U)()==0,"GL error")
print("PASS: hardware GLES2 triangle rendered and read back")
