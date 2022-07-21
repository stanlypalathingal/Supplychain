//SPDX-License-Identifier: MIT
pragma solidity ^0.5.0;

contract Barcode {
    address public owner = msg.sender;
    uint public creationTime = now;
    bytes32 barcode;
    // only the owner of the contract can push data
    modifier onlyBy(address _account){
        require (msg.sender ==_account, "Sender not authorized");
        _;
    }
    // this function is what we call to set the variable andit cost some ether to do so.
    function set(bytes32 x) public onlyBy(owner){
        barcode = x;
    }

    // this function return the value of x, and it cost no ether to do so
    function get() public view returns(bytes32){
        return barcode;
    }
}

