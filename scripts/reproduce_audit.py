"""Reproduce dataset counts and exact overlaps. Python 3, standard library only."""
import argparse, collections, hashlib, io, json, pathlib, re, urllib.request, zipfile
import xml.etree.ElementTree as ET
URLS = {'ptxxlsx': 'https://raw.githubusercontent.com/blocksecteam/PTXPhish/main/dataset/PTXPHISH.xlsx', 'phishzip': 'https://zenodo.org/api/records/15076626/files/phishinghook.zip/content', 'daastx': 'https://raw.githubusercontent.com/blocksecteam/DaaS_dataset/main/profit_sharing_transactions.log', 'daasaff': 'https://raw.githubusercontent.com/blocksecteam/DaaS_dataset/main/affiliate_accounts.log', 'daasop': 'https://raw.githubusercontent.com/blocksecteam/DaaS_dataset/main/operator_accounts.log', 'daascontract': 'https://raw.githubusercontent.com/blocksecteam/DaaS_dataset/main/profit_sharing_contracts.log', 'sigtx': 'https://raw.githubusercontent.com/blocksecteam/phishing_contract_sigmetrics25/main/phishing_transactions.log', 'sigcontract': 'https://raw.githubusercontent.com/blocksecteam/phishing_contract_sigmetrics25/main/phishing_contracts.log'}
EXPECTED = {'ptxxlsx': 'a5bdc03757963d22a58b755caf08f058530658c34b5b38af428af0ee35b38ce0', 'phishzip': 'a3a0adf6b344e142a84e7106b01389c483af710f7ddacc6bebbde8f322fdaf6d', 'daastx': '446976df085a66c52699351c3dc1995320560b2d3767d6ac59342c71e3dc3ba7', 'daasaff': '028825cc2224da402691eb757b47d15f14897a4a6aa15c3e8b6297c0e7c39914', 'daasop': 'abc1873c550e2a6316f6b42d40bea3a2795eafc0a2a506953cb68200c780e944', 'daascontract': '567ebc839e37bd82a368169ef257c1bf7ebf2a309da68ae912e3d5fa6d81e7f2', 'sigtx': '6d6eeaafc9c901b068479b2e5dba929c0ff8056fc982d56a12faf7d2fcec4362', 'sigcontract': '858e60d5078659989aa160ad0890fb9b157910754e6127dafcef3f1c376e2e1e'}

def audit_local(input_dir):
 result={'audit_date':'2026-09-12','files':[],'ptxphish':{},'phishinghook':{}}
 for name in ['ptxxlsx','phishzip','daastx','daasaff','daasop','daascontract','sigtx','sigcontract']:
  path=input_dir / ('audit_'+name); b=path.read_bytes()
  obj={'name':name,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
  if name not in ['ptxxlsx','phishzip']:
   a=[x.strip() for x in b.decode().splitlines() if x.strip()];obj.update(records=len(a),unique_records=len(set(a)))
  result['files'].append(obj)
 z=zipfile.ZipFile(input_dir / 'audit_ptxxlsx'); ns={'s':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
 strings=[''.join(x.itertext()) for x in ET.fromstring(z.read('xl/sharedStrings.xml'))]
 cols=collections.defaultdict(list)
 for c in ET.fromstring(z.read('xl/worksheets/sheet1.xml')).findall('.//s:c',ns):
  v=c.find('s:v',ns)
  if v is None:continue
  t=strings[int(v.text)] if c.get('t')=='s' else v.text
  if int(re.sub('[A-Z]','',c.get('r')))>4 and re.fullmatch('0x[0-9a-fA-F]{64}',t):cols[re.sub('[0-9]','',c.get('r'))].append(t.lower())
 badcols=['A','C','E','H','J','L','O','Q','S','V','X']; benigncols=['AA','AB']
 mal=set(x for k in badcols for x in cols[k]); good=set(x for k in benigncols for x in cols[k])
 result['ptxphish']={'column_counts':{k:len(v) for k,v in cols.items()},'malicious_hashes':len(mal),'benign_hashes':len(good),'class_overlap':len(mal&good),'note':'Exclude source columns, including Y which contains one hash. README reports 808 Wallet-function rows, workbook has 806.'}
 sig=set(pathlib.Path(input_dir / 'audit_sigtx').read_text().lower().splitlines()); daas=set(pathlib.Path(input_dir / 'audit_daastx').read_text().lower().splitlines())
 result['overlap']={'PTX_positive_SIGMETRICS_tx':len(mal&sig),'PTX_positive_DaaS_sharing_tx':len(mal&daas),'SIGMETRICS_DaaS_tx':len(sig&daas),'PTX_benign_SIGMETRICS_tx':len(good&sig)}
 z=zipfile.ZipFile(input_dir / 'audit_phishzip'); zz=zipfile.ZipFile(io.BytesIO(z.read('phishinghook/artifact/dataset/bytecodes/unique_bytecodes.zip')))
 sets={name:set(x.strip().lower() for x in zz.read(name).decode().splitlines() if x.strip()) for name in zz.namelist()}
 result['phishinghook']={k:len(v) for k,v in sets.items()};result['phishinghook']['exact_cross_class_bytecode_overlap']=len(set.intersection(*sets.values()))
 return result

if __name__ == '__main__':
 p=argparse.ArgumentParser()
 p.add_argument('--input-dir',type=pathlib.Path,required=True)
 p.add_argument('--download',action='store_true',help='Acquire about 242 MB from original publishers; hashes must match audited releases.')
 p.add_argument('--output',type=pathlib.Path,default=pathlib.Path('reproduced_observations.json'))
 a=p.parse_args(); a.input_dir.mkdir(parents=True,exist_ok=True)
 for name,url in URLS.items():
  path=a.input_dir / ('audit_'+name)
  if a.download and not path.exists():
   urllib.request.urlretrieve(url,path)
  if not path.exists():p.error('Missing '+str(path)+'; use --download or supply original files.')
  digest=hashlib.sha256(path.read_bytes()).hexdigest()
  if digest != EXPECTED[name]:p.error('Source drift / file mismatch for '+name+': '+digest)
 result=audit_local(a.input_dir)
 a.output.write_text(json.dumps(result,indent=2)+'\n')
 print(json.dumps({'ptxphish':result['ptxphish'],'phishinghook':result['phishinghook'],'overlap':result['overlap']},indent=2))
