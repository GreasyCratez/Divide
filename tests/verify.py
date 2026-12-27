from pathlib import Path
import numpy as np,subprocess,tempfile
D=Path(__file__).resolve().parents[1]
sdk=D.parents[1]
subprocess.run([str(sdk/'.sdk-tools/zigenv/Scripts/python.exe'),'-m','ziglang','c++','-std=c++17','-O2','-I'+str(sdk/'tools/host-sim'),'-I'+str(sdk/'framework'),str(D/'tests/adapter.cpp'),'-o',str(D/'build/control_test.exe')],check=True)
with tempfile.TemporaryDirectory() as tmp:
 a=Path(tmp)/'in';b=Path(tmp)/'out'
 for r in [44100,48000,96000]:
  def run(n,x,params):
   f=next((D/'build/native').glob('*.dll'))
   cmd=[str(D/'build/control_test.exe'),str(f),str(r),'113','-1',str(len(x)),str(a),str(b)]
   for k,v in params.items():cmd.extend((str(k),str(v)))
   x.astype('f').tofile(a)
   subprocess.run(cmd,check=True,capture_output=True)
   y=np.fromfile(b,'f').reshape(-1,2)
   assert np.isfinite(y).all() and np.max(abs(y))<=1
   return y
  def first(y):return [round(np.argmax(abs(z)>1e-6)*1000/r,3) for z in y.T]
  x=np.zeros((r,2));x[0]=.4
  x=np.sin(np.arange(r)[:,None]*np.array([60,6500])*2*np.pi/r)*.15
  for mode in range(4):
   y=run('Divide',x,{2:1,6:mode/3})
   amps=np.sqrt(np.mean(y.reshape(50,-1,2)**2,axis=1))[3:]
   ratio=amps.min(axis=0)/amps.max(axis=0)
   corr=np.corrcoef(amps.T)[0,1]
   print(r,mode,ratio,corr)
   assert [corr>.95,corr<-.9,ratio[0]<.3 and ratio[1]>.85,ratio[1]<.3 and ratio[0]>.85][mode]
  for name,count,active in [('Divide', 20, 11)]:
   y=run(name,x,{active:0})
   assert np.max(abs(y-x))<1e-6
   for v in [0,1]:run(name,x,{**dict.fromkeys(range(count),v),active:1,count-1:1})

