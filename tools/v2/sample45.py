from pathlib import Path
s=Path("work/qc.py").read_text()
exec(s.split("samples={}")[0])
exec(s[s.index(" def feature"):s.index(" strip=")].replace("\n ","\n").lstrip())
seq=sorted((root/"dense45").glob("*.jpg"))
print(len(seq))
with ThreadPoolExecutor(3) as ex:
 data=list(ex.map(feature,enumerate(seq)))
 for step in [4,2,1]:
  part=data[::step]
  print(step,list(ex.map(match,zip(part,part[1:]))))
