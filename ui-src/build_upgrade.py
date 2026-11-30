from pathlib import Path
import subprocess,tempfile,shutil,json,hashlib,base64,sys,os
R=Path(__file__).resolve().parents[1];U=R/'ui-src';S=R/'site-v2'
if S.exists():shutil.rmtree(S)
S.mkdir();seals=json.loads((R/'experiments/escalation-review-v2/original-file-seals.json').read_text())
with tempfile.TemporaryDirectory(prefix='routing-review-original-') as directory:
 t=Path(directory)
 for name in seals['files']:
  target=t/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes((R/name).read_bytes())
 gitdir=subprocess.check_output(['git','rev-parse','--absolute-git-dir'],cwd=R,text=True).strip()
 env={**os.environ,'GIT_DIR':gitdir,'GIT_WORK_TREE':str(t)}
 subprocess.run([sys.executable,'website/build.py'],cwd=t,env=env,check=True)
 shutil.copytree(t/'website/dist',S/'original');shutil.copytree(t/'website/fonts',S/'fonts')
meta={'index':json.loads((S/'original/data/index.json').read_text())['rows'],'freeze_sha256':hashlib.sha256((R/'freeze.json').read_bytes()).hexdigest(),'protocol_sha256':hashlib.sha256((R/'PROTOCOL.md').read_bytes()).hexdigest(),'chunks':{str(int(p.stem.split('-')[1])):hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted((S/'original/data').glob('cases-*.json'))}}
raw=(json.dumps(meta,separators=(',',':'))+'\n').encode();(S/'data.json').write_bytes(raw);js=(U/'review.mjs').read_bytes();html=(U/'template.html').read_text().replace('<!--CSS-->',(R/'website/style.css').read_text()+(U/'review.css').read_text()).replace('<!--EDITOR-->',(R/'website/editor.html').read_text()).replace('EVIDENCE_SHA',hashlib.sha256(raw).hexdigest()).replace('REVIEW_INTEGRITY','sha256-'+base64.b64encode(hashlib.sha256(js).digest()).decode());(S/'index.html').write_text(html)
for name in ['review.mjs','review-model.mjs']:shutil.copy(U/name,S/name)
print('Built escalation review with all2636cases and original app.')
