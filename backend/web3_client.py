import os
from dotenv import load_dotenv
from web3 import Web3

load_dotenv()

RPC_URL = os.getenv("RPC_URL", "http://127.0.0.1:8545")
PRIVATE_KEY = os.getenv("LOCAL_PRIVATE_KEY")

w3 = Web3(Web3.HTTPProvider(RPC_URL))

def is_connected():
    return w3.is_connected()

def block_number():
    return w3.eth.block_number

def local_account():
    return w3.eth.account.from_key(PRIVATE_KEY)
