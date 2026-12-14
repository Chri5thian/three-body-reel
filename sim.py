"""Three body simulations for the reel (G = 1, planar).

Act 1: figure-eight choreography (Chenciner and Montgomery 2000), three equal masses.
Act 2: Burrau's Pythagorean problem, masses 3, 4, 5 at rest on a 3-4-5 triangle; chaotic, ends in an ejection.
Writes act1.json and act2.json with per-frame positions and densely sampled trails (display units).
"""
import json, sys
import numpy as np
from scipy.integrate import solve_ivp

FPS = 30
SUB = 8  # trail samples per frame


def rhs(m):
    m = np.asarray(m, float)
    def f(t, s):
        p = s[:6].reshape(3, 2); v = s[6:].reshape(3, 2)
        a = np.zeros((3, 2))
        for i in range(3):
            for j in range(3):
                if i != j:
                    d = p[j] - p[i]
                    a[i] += m[j] * d / np.linalg.norm(d) ** 3
        return np.concatenate([v.ravel(), a.ravel()])
    return f


def energy(m, s):
    p = s[:6].reshape(3, 2); v = s[6:].reshape(3, 2)
    k = 0.5 * sum(m[i] * v[i] @ v[i] for i in range(3))
    u = -sum(m[i] * m[j] / np.linalg.norm(p[i] - p[j]) for i in range(3) for j in range(i + 1, 3))
    return k + u


def integrate(m, s0, t_end):
    sol = solve_ivp(rhs(m), (0, t_end), s0, method="DOP853", rtol=1e-13, atol=1e-13, dense_output=True)
    assert sol.success, sol.message
    e0, e1 = energy(m, s0), energy(m, sol.y[:, -1])
    print(f"  steps={sol.t.size}  rel energy drift={(e1 - e0) / abs(e0):.2e}")
    return sol


def export(name, m, sol, t_end, n_frames, scale, rotate90, extra):
    def disp(P):  # P: (..., 3, 2) sim coords -> display (x, y)
        P = P * scale
        if rotate90:
            P = np.stack([-P[..., 1], P[..., 0]], axis=-1)
        return P
    tf = np.linspace(0, t_end, n_frames)
    ts = np.linspace(0, t_end, (n_frames - 1) * SUB + 1)
    pf = disp(sol.sol(tf)[:6].T.reshape(-1, 3, 2))
    ps = disp(sol.sol(ts)[:6].T.reshape(-1, 3, 2))
    out = {"masses": list(map(float, m)), "fps": FPS, "sub": SUB, "n_frames": n_frames,
           "t_end": t_end, "frames": pf.round(5).tolist(), "trail": ps.round(5).tolist(), **extra}
    json.dump(out, open(f"{name}.json", "w"))
    print(f"  {name}.json: {n_frames} frames, x {pf[...,0].min():.2f}..{pf[...,0].max():.2f}, y {pf[...,1].min():.2f}..{pf[...,1].max():.2f}")


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "export"

    # Act 1: figure eight
    m1 = [1.0, 1.0, 1.0]
    x1 = np.array([0.97000436, -0.24308753]); v3 = np.array([-0.93240737, -0.86473146])
    s1 = np.concatenate([x1, -x1, [0, 0], -v3 / 2, -v3 / 2, v3])
    T = 6.32591398
    print("act1 figure-eight")
    sol1 = integrate(m1, s1, 2 * T)

    # Act 2: Pythagorean problem
    m2 = [3.0, 4.0, 5.0]
    s2 = np.array([1, 3, -2, -1, 1, -1, 0, 0, 0, 0, 0, 0], float)
    print("act2 pythagorean")
    sol2 = integrate(m2, s2, 80.0)

    if mode == "scan":
        ts = np.linspace(0, 80, 1601)
        P = sol2.sol(ts)[:6].T.reshape(-1, 3, 2)
        r = np.linalg.norm(P, axis=2)
        for k in range(0, 1601, 80):
            print(f"t={ts[k]:5.1f}  r=" + " ".join(f"{x:6.2f}" for x in r[k]))
        dmin = [min(np.linalg.norm(P[:, i] - P[:, j], axis=1)) for i, j in [(0, 1), (0, 2), (1, 2)]]
        print("closest approaches", dmin)
        sys.exit()

    t2 = float(sys.argv[2]) if len(sys.argv) > 2 else 70.0
    export("act1", m1, sol1, 2 * T, 12 * FPS, 2.6, True, {"title": "figure-eight"})
    export("act2", m2, sol2, t2, 24 * FPS, 0.9, False, {"title": "pythagorean"})
