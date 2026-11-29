#!/usr/bin/env python3
"""Exercise release gating and resume/immutability without network mutations."""
import hashlib,json,os,subprocess,tempfile
from pathlib import Path
SCRIPT=Path(__file__).with_name('publish_release.sh').resolve()
SHA='a'*40
MOCK='''#!/usr/bin/env python3
import json,os,sys
from pathlib import Path
args=sys.argv[1:];mode=os.environ['CASE']
with open(os.environ['CALLS'],'a') as f:f.write(json.dumps(args)+'\\n')
if args[:2]==['release','view']:
 if mode in ('published','draft','other-draft'):
  print(json.dumps({'isDraft':mode!='published','targetCommitish':('b'*40 if mode=='other-draft' else 'a'*40)}));sys.exit(0)
 sys.exit(1)
if args[0]=='api':
 if args[1].endswith('/commits/main'):
  print('b'*40 if mode=='stale' else 'a'*40);sys.exit(0)
 if mode=='other-tag':print('b'*40);sys.exit(0)
 sys.exit(1)
if args[:2]==['release','upload'] and mode=='upload-fails':sys.exit(1)
sys.exit(0)
'''
with tempfile.TemporaryDirectory(prefix='7zip-release-test-') as tmp:
 root=Path(tmp);bin=root/'bin';bin.mkdir();gh=bin/'gh';gh.write_text(MOCK);gh.chmod(0o755)
 assets=root/'dist';assets.mkdir()
 names=['7zFM-linux-x86_64','7zFM-windows-x86_64.exe','7zFM-macos-x86_64.tar.gz','7zFM-macos-arm64.tar.gz']
 for name in names:
  data=('isolated fixture '+name).encode();(assets/name).write_bytes(data)
  (assets/(name+'.sha256')).write_text(hashlib.sha256(data).hexdigest()+'  '+name+'\n')
 for case,success in [('new',True),('stale',True),('published',True),('draft',True),('other-draft',False),('other-tag',False),('upload-fails',False)]:
  work=root/case;work.mkdir();calls=work/'calls'
  env=dict(os.environ,PATH=str(bin)+os.pathsep+os.environ['PATH'],TAG='29112026',GITHUB_SHA=SHA,GH_REPO='test/repo',RUNNER_TEMP=str(work),GITHUB_RUN_ID='123',GITHUB_REF_NAME='main',GITHUB_STEP_SUMMARY=str(work/'summary'),GH_TOKEN='fixture-only',GITHUB_TOKEN='fixture-only',CASE=case,CALLS=str(calls))
  result=subprocess.run(['bash',str(SCRIPT),str(assets)],env=env,capture_output=True,text=True)
  assert (result.returncode==0)==success,(case,result.stdout,result.stderr)
  commands=[json.loads(line) for line in calls.read_text().splitlines()]
  has=lambda command:any(row[:2]==['release',command] for row in commands)
  if case in ('published','stale'):assert not any(has(c) for c in ['create','upload','edit'])
  elif case in ('other-draft','other-tag'):assert not has('upload') and not has('edit')
  elif case=='upload-fails':assert has('upload') and not has('edit')
  else:
   assert has('upload') and has('edit') and has('create')==(case=='new')
   edit=next(row for row in commands if row[:2]==['release','edit'])
   assert '--draft=false' in edit and '--prerelease=false' in edit and '--latest' in edit
   upload=next(row for row in commands if row[:2]==['release','upload'])
   assert all(name in upload for name in names) and 'SHA256SUMS' in upload
  print('PASS:',case)
 # Corrupt bytes must stop before any GitHub command or publication.
 (assets/names[0]).write_bytes(b'corrupted')
 calls=root/'corrupt-calls';env.update(CASE='new',CALLS=str(calls))
 result=subprocess.run(['bash',str(SCRIPT),str(assets)],env=env,capture_output=True,text=True)
 assert result.returncode and not calls.exists()
 print('PASS: checksum failure prevents all GitHub mutations')
