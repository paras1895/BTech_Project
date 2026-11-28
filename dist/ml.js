/* Portable inference over exported trained parameters; no network training or LLM. */
(function(root){
  function features(code){
    if(typeof code!=='string'||!/^0x(?:[0-9a-fA-F]{2})*$/.test(code)||code.length>262146)throw Error('Enter valid, even-length runtime bytecode.');
    const raw=Uint8Array.from(code.slice(2).match(/../g)||[],b=>parseInt(b,16));let body=raw,removed=false;
    const n=raw.length>=2?raw[raw.length-2]*256+raw[raw.length-1]:0;
    if(n>0&&n<=Math.min(raw.length-2,4096)){
      const bytes=raw.slice(raw.length-n-2,raw.length-2);let pos=0;
      function read(depth=0){
        if(depth>30||pos>=bytes.length)throw Error('CBOR bounds');
        const b=bytes[pos++],major=b>>5,info=b&31;let len=info;
        if(info>=24){const widths={24:1,25:2,26:4,27:8};const w=widths[info];if(!w||pos+w>bytes.length)throw Error('CBOR bounds');len=0;for(let i=0;i<w;i++)len=len*256+bytes[pos++];}
        if(!Number.isSafeInteger(len)||len<0)throw Error('CBOR integer');
        if(major===0||major===1||major===7)return len;
        if(major===2||major===3){if(pos+len>bytes.length)throw Error('CBOR bounds');const v=bytes.slice(pos,pos+len);pos+=len;return major===3?new TextDecoder('utf-8',{fatal:true}).decode(v):v;}
        if(major===6)return read(depth+1);
        if(major===4){if(len>4096)throw Error('CBOR length');for(let i=0;i<len;i++)read(depth+1);return null;}
        if(major===5){if(len>4096)throw Error('CBOR length');const keys=[];for(let i=0;i<len;i++){keys.push(read(depth+1));read(depth+1);}return {keys};}
        throw Error('CBOR type');
      }
      try{const value=read();if(pos===n&&value?.keys?.some(k=>['solc','ipfs','bzzr0','bzzr1'].includes(k))){body=raw.slice(0,raw.length-n-2);removed=true;}}catch{}
    }
    const counts=new Array(256).fill(0);let pc=0,total=0,truncated=false;
    while(pc<body.length){const op=body[pc],width=op>=0x60&&op<=0x7f?op-0x5f:0;counts[op]++;total++;truncated||=pc+width+1>body.length;pc+=width+1;}
    return {values:[...counts.map(n=>n/Math.max(1,total)),Math.log1p(body.length),Math.log1p(total)],size_bytes:body.length,instruction_count:total,metadata_removed:removed,delegatecall:counts[0xf4]>0,delegation_marker:code.toLowerCase().startsWith('0xef0100'),truncated_push:truncated};
  }
  function predict(code,model){
    if(model.feature_version!=='opcode-frequency-v1'||model.coefficients.length!==258)throw Error('Unsupported model schema');
    const f=features(code);let reason=null;
    if(!f.instruction_count)reason='No runtime contract code';else if(f.delegation_marker)reason='Delegated account code requires implementation analysis';else if(f.delegatecall)reason='DELEGATECALL present; hidden implementation behavior is outside model coverage';else if(f.size_bytes<model.training_size_range[0]||f.size_bytes>model.training_size_range[1])reason='Code length outside training range';
    const base={model_id:model.model_id,threshold:model.threshold,alert:false,target:'Publisher phishing label versus unflagged contract bytecode',score_meaning:'Uncalibrated corpus classifier output; not probability this transaction steals funds.'};
    if(reason)return {...base,status:'out_of_scope',score:null,reason};
    const terms=f.values.map((v,i)=>(v-model.mean[i])/model.scale[i]*model.coefficients[i]);const logit=model.intercept+terms.reduce((a,b)=>a+b,0),score=1/(1+Math.exp(-Math.max(-700,Math.min(700,logit))));
    const top=terms.map((v,i)=>i).sort((a,b)=>Math.abs(terms[b])-Math.abs(terms[a])).slice(0,6);
    return {...base,status:'scored',score,alert:model.threshold!==null&&score>=model.threshold,features:{code_bytes:f.size_bytes,instructions:f.instruction_count,metadata_removed:f.metadata_removed},contributions:top.map(i=>({feature:model.feature_names[i],value:f.values[i],contribution:terms[i]})),explanation_type:'Exact logistic log-odds contributions; associations, not causal behavior.'};
  }
  root.PreShieldML={features,predict};
})(typeof window==='undefined'?globalThis:window);
