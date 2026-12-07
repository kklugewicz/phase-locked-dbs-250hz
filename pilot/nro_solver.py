import numpy as np, math
def nro_rk4(s, fs, f0, alpha=10.0, mult=5.0):
    nu = 2*np.pi*f0; w = mult*nu; T = 1/fs
    x = v = 0.0; out = np.empty(len(s))
    for i in range(1, len(s)):
        s0, s1 = s[i-1], s[i]; sm = 0.5*(s0+s1)
        f = lambda x, v, u: (v, u - alpha*v - w*w*x)
        k1 = f(x, v, s0); k2 = f(x+T/2*k1[0], v+T/2*k1[1], sm)
        k3 = f(x+T/2*k2[0], v+T/2*k2[1], sm); k4 = f(x+T*k3[0], v+T*k3[1], s1)
        x += T/6*(k1[0]+2*k2[0]+2*k3[0]+k4[0]); v += T/6*(k1[1]+2*k2[1]+2*k3[1]+k4[1])
        out[i] = math.hypot(x, v/nu)
        if not np.isfinite(out[i]) or out[i] > 1e6: return i/fs
    return None
for fs in (250.0, 500.0, 1000.0):
    for f0 in (13, 16, 20, 22, 23, 25, 30):
        t = np.arange(int(5*fs))/fs; s = np.cos(2*np.pi*f0*t)
        blow = nro_rk4(s, fs, f0)
        lam = abs(complex(-5.0, 5*2*np.pi*f0))/fs
        print(f'fs={fs:6.0f} f0={f0:3d} Hz  |lambda*T|={lam:4.2f}  RK4 NRO: {"BLOWS UP at t=%.2fs" % blow if blow else "stable"}')
