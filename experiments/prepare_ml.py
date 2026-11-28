"""Prepare the licensed released bytecodes, quarantine conflicts, freeze groups."""
import collections, gzip, hashlib, io, json, pathlib, zipfile
from sklearn.model_selection import GroupShuffleSplit
from preshield.features import extract, VERSION
from scripts.download_ml_data import SHA256, URL
ROOT = pathlib.Path(__file__).resolve().parents[1]
SEED = 20260914

def main():
    source = ROOT/'data/raw/phishinghook.zip'
    if hashlib.sha256(source.read_bytes()).hexdigest()!=SHA256: raise ValueError('Unverified source archive')
    with zipfile.ZipFile(source) as z:
        nested = z.read('phishinghook/artifact/dataset/bytecodes/unique_bytecodes.zip')
    records = []; invalid = []; counts = {}
    with zipfile.ZipFile(io.BytesIO(nested)) as z:
        for name in sorted(z.namelist()):
            if name.endswith('/'): continue
            lower = name.lower()
            if 'unflagged' in lower or 'benign' in lower or 'not_phishing' in lower: label = 0
            elif 'phishing' in lower: label = 1
            else: raise ValueError('Review label mapping for '+name)
            lines = sorted(set(v.strip().lower() for v in z.read(name).decode().splitlines() if v.strip()))
            counts[name] = {'label':label,'unique_lines':len(lines)}
            for code in lines:
                try:
                    f = extract(code)
                    if not f['instruction_count']: raise ValueError('Empty code')
                    records.append({'code':'0x'+code.removeprefix('0x'),'label':label,'source_file':name,**{k:v for k,v in f.items() if k!='values'}})
                except ValueError as e: invalid.append({'source_file':name,'sha256':hashlib.sha256(code.encode()).hexdigest(),'reason':str(e)})
    assert {r['label'] for r in records}=={0,1}
    labels_by_raw = collections.defaultdict(set); labels_by_normalized = collections.defaultdict(set)
    for r in records:
        labels_by_raw[r['runtime_hash']].add(r['label']); labels_by_normalized[r['normalized_hash']].add(r['label'])
    bad_raw = {k for k,v in labels_by_raw.items() if len(v)>1}
    bad_normalized = {k for k,v in labels_by_normalized.items() if len(v)>1}
    quarantined = [r for r in records if r['normalized_hash'] in bad_normalized]
    usable = sorted((r for r in records if r['normalized_hash'] not in bad_normalized), key=lambda r:r['runtime_hash'])
    labels = [r['label'] for r in usable]; groups = [r['structural_group'] for r in usable]
    train, held = next(GroupShuffleSplit(n_splits=1,train_size=.6,random_state=SEED).split(usable,labels,groups))
    valid0,test0 = next(GroupShuffleSplit(n_splits=1,train_size=.5,random_state=SEED+1).split(held,[labels[i] for i in held],[groups[i] for i in held]))
    indices = {'train':list(train),'validation':[held[i] for i in valid0],'test':[held[i] for i in test0]}
    distributions = {}
    for split, ix in indices.items():
        for i in ix: usable[i]['split']=split
        y = collections.Counter(labels[i] for i in ix)
        if len(y)!=2: raise ValueError('Both classes required in every split; dataset gate failed')
        distributions[split]={'samples':len(ix),'phishing':y[1],'unflagged':y[0],'groups':len({groups[i] for i in ix})}
    folder = ROOT/'data/corpus'; folder.mkdir(parents=True,exist_ok=True)
    dest = folder/'phishinghook_bytecodes.jsonl.gz'
    payload = ''.join(json.dumps(r,sort_keys=True)+'\n' for r in usable).encode()
    dest.write_bytes(gzip.compress(payload,mtime=0))
    manifests=ROOT/'data/manifests'; manifests.mkdir(exist_ok=True)
    (manifests/'ml-splits.json').write_text(json.dumps([{k:r[k] for k in ['runtime_hash','normalized_hash','structural_group','label','split']} for r in usable],indent=2))
    (manifests/'ml-quarantine.json').write_text(json.dumps({'invalid':invalid,'conflicting':[{k:r[k] for k in ['runtime_hash','normalized_hash','label']} for r in quarantined]},indent=2))
    audit = {'source':'PhishingHook v5','url':URL,'record':'https://zenodo.org/records/15076626','license':'CC-BY-4.0','source_archive_sha256':SHA256,'source_files':counts,
        'input_rows':sum(v['unique_lines'] for v in counts.values()),'invalid_rows':len(invalid),'exact_cross_class_codes':len(bad_raw),'normalized_cross_class_codes':len(bad_normalized),'quarantined_conflicting_rows':len(quarantined),
        'usable_rows':len(usable),'structural_groups':len(set(groups)),'distributions':distributions,'seed':SEED,'feature_version':VERSION,
        'corpus_sha256':hashlib.sha256(dest.read_bytes()).hexdigest(),'corpus_file':'data/corpus/phishinghook_bytecodes.jsonl.gz',
        'label_meaning':{'1':'Publisher phishing/Phish-Hack flag','0':'Unflagged, not independently adjudicated benign'},
        'scope':'Ethereum mainnet runtime contract code; no transaction labels, campaign IDs, address mappings or per-code timestamps in this subset',
        'reported_collection_period':'October 2023–October 2024, per associated paper',
        'split_method':'GroupShuffleSplit by complete opcode sequence excluding PUSH operands, 60/20/20 groups',
        'remaining_leakage_risks':['Near-clones with changed opcode sequences may cross splits.','No verified campaign split or temporal split.','Publisher sampling and noisy unflagged labels may encode selection bias.']}
    (manifests/'ml-dataset.json').write_text(json.dumps(audit,indent=2)+'\n')
    print(json.dumps(audit,indent=2))
if __name__=='__main__': main()
