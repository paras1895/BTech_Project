import json,pathlib
def lookup(address, cutoff, path=None):
 if not path or not pathlib.Path(path).exists():return {'status':'unavailable','records':[]}
 rows=json.loads(pathlib.Path(path).read_text())
 valid=[r for r in rows if r.get('address','').lower()==address.lower() and r.get('known_at',float('inf'))<=cutoff and r.get('validated') is True and r.get('source')]
 return {'status':'available','records':valid,'cutoff':cutoff}
