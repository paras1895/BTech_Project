// SPDX-License-Identifier: MIT
pragma solidity 0.8.30;
// Intentionally minimal test fixtures, NOT production token implementations.
abstract contract TestOnly { constructor(){require(block.chainid==31337 || block.chainid==11155111 || block.chainid==131277322940537,"test networks only");} }
contract DemoToken is TestOnly {
 string public name="PreShield Demo Token"; string public symbol="DEMO"; uint8 public decimals=18;
 mapping(address=>uint) public balanceOf; mapping(address=>mapping(address=>uint)) public allowance;
 event Transfer(address indexed from,address indexed to,uint amount); event Approval(address indexed owner,address indexed spender,uint amount);
 constructor(){balanceOf[msg.sender]=1000000 ether;}
 function transfer(address to,uint n) external returns(bool){move(msg.sender,to,n);return true;}
 function approve(address spender,uint n) external returns(bool){allowance[msg.sender][spender]=n;emit Approval(msg.sender,spender,n);return true;}
 function increaseAllowance(address spender,uint n) external returns(bool){allowance[msg.sender][spender]+=n;emit Approval(msg.sender,spender,allowance[msg.sender][spender]);return true;}
 function transferFrom(address from,address to,uint n) external returns(bool){uint a=allowance[from][msg.sender];require(a>=n,"allowance");if(a!=type(uint).max)allowance[from][msg.sender]=a-n;move(from,to,n);return true;}
 function move(address from,address to,uint n) internal {require(balanceOf[from]>=n,"balance");balanceOf[from]-=n;balanceOf[to]+=n;emit Transfer(from,to,n);}
}
contract DemoNFT is TestOnly {
 mapping(address=>mapping(address=>bool)) public isApprovedForAll; mapping(uint=>address) public ownerOf;
 event ApprovalForAll(address indexed owner,address indexed operator,bool approved); event Transfer(address indexed from,address indexed to,uint indexed id);
 constructor(){ownerOf[1]=msg.sender;}
 function supportsInterface(bytes4 x) external pure returns(bool){return x==0x80ac58cd || x==0x01ffc9a7;}
 function setApprovalForAll(address op,bool approved) external {isApprovedForAll[msg.sender][op]=approved;emit ApprovalForAll(msg.sender,op,approved);}
 function transferFrom(address from,address to,uint id) public {require(ownerOf[id]==from && (msg.sender==from || isApprovedForAll[from][msg.sender]),"permission");ownerOf[id]=to;emit Transfer(from,to,id);}
 function safeTransferFrom(address from,address to,uint id) external {transferFrom(from,to,id);} // Fixture only; no receiver callback.
}
contract DemoVault is TestOnly {
 DemoToken public immutable primary; DemoToken public immutable secondary; address public immutable controller; bool public extra;uint public count;
 constructor(address a,address b){primary=DemoToken(a);secondary=DemoToken(b);controller=msg.sender;}
 function setExtra(bool v) external {require(msg.sender==controller,"controller");extra=v;}
 function deposit(uint n) external {primary.transferFrom(msg.sender,address(this),n);if(extra)secondary.transferFrom(msg.sender,address(this),50 ether);count++;}
 function batch(address[] calldata recipients,uint[] calldata amounts) external {require(recipients.length==amounts.length);for(uint i;i<recipients.length;i++)primary.transferFrom(msg.sender,recipients[i],amounts[i]);}
}
