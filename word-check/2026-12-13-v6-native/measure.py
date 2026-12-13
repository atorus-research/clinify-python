import subprocess, re, sys
for f in sys.argv[1:]:
    out = subprocess.run(['pdftotext','-bbox',f,'-'],capture_output=True,text=True).stdout
    ys = {}
    for m in re.finditer(r'yMin="([\d.]+)".*?>(Row(\d+)c1)<', out):
        ys[int(m.group(3))] = float(m.group(1))
    base = ys[2]-ys[1]
    gaps = {r: round(ys[r]-ys[r-1]-base,2) for r in (3,5,7,9)}
    print(f"{f:22s} plain pitch {base:.2f}  extra above: cellpad9 {gaps[3]}  spacebefore9 {gaps[5]}  auto {gaps[7]}  both {gaps[9]}")
