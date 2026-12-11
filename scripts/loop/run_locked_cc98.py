import os, sys, time, subprocess
L = r"Test_Ai\loop_runs\unity.lock"
t0 = time.time()
while True:
    try:
        fd = os.open(L, os.O_CREAT | os.O_EXCL | os.O_WRONLY); os.close(fd); break
    except FileExistsError:
        if time.time() - t0 > 2400: sys.exit(2)
        time.sleep(20)
try:
    t = time.time()
    r = subprocess.call([sys.executable, r"Test_Ai\scripts\loop\cc98_check.py"] + sys.argv[1:])
    print("runtime %.0fs exit %d" % (time.time() - t, r))
finally:
    os.remove(L)
sys.exit(r)
