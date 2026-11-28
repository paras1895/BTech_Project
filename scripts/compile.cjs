const fs=require('fs'),solc=require('solc');
const input={language:'Solidity',sources:{'Demo.sol':{content:fs.readFileSync('contracts/Demo.sol','utf8')}},settings:{optimizer:{enabled:true,runs:200},evmVersion:'shanghai',outputSelection:{'*':{'*':['abi','evm.bytecode.object','evm.deployedBytecode.object','evm.deployedBytecode.immutableReferences']}}}};
const out=JSON.parse(solc.compile(JSON.stringify(input)));
for(const e of out.errors||[]){if(e.severity==='error'){console.error(e.formattedMessage);process.exitCode=1;}}
if(process.exitCode)process.exit();
fs.mkdirSync('artifacts/contracts',{recursive:true});
for(const [name,c] of Object.entries(out.contracts['Demo.sol'])){
const artifact=JSON.stringify({name,compiler:solc.version(),abi:c.abi,bytecode:'0x'+c.evm.bytecode.object,runtime:'0x'+c.evm.deployedBytecode.object,immutableReferences:c.evm.deployedBytecode.immutableReferences},null,2);
fs.writeFileSync(`artifacts/contracts/${name}.json`,artifact);fs.mkdirSync('dist/contracts',{recursive:true});fs.writeFileSync(`dist/contracts/${name}.json`,artifact);
}
fs.writeFileSync('artifacts/contracts/compiler-input.json',JSON.stringify(input,null,2));console.log('Compiled test-only contracts:',Object.keys(out.contracts['Demo.sol']).join(', '));
