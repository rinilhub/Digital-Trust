import hashlib
import json
import time
import os

LEDGER_FILE = 'blockchain_ledger.json'

class BlockchainLedger:
    def __init__(self):
        self.chain = []
        self._load_ledger()
        if not self.chain:
            self._create_genesis_block()

    def _create_genesis_block(self):
        genesis_block = {
            'index': 0,
            'timestamp': time.time(),
            'data': 'Genesis Block',
            'previous_hash': '0',
            'hash': self._calculate_hash(0, '0', time.time(), 'Genesis Block')
        }
        self.chain.append(genesis_block)
        self._save_ledger()

    def _calculate_hash(self, index, previous_hash, timestamp, data):
        value = str(index) + str(previous_hash) + str(timestamp) + json.dumps(data, sort_keys=True)
        return hashlib.sha256(value.encode()).hexdigest()

    def add_record(self, record_data):
        previous_block = self.chain[-1]
        index = len(self.chain)
        timestamp = time.time()
        previous_hash = previous_block['hash']
        
        current_hash = self._calculate_hash(index, previous_hash, timestamp, record_data)
        
        new_block = {
            'index': index,
            'timestamp': timestamp,
            'data': record_data,
            'previous_hash': previous_hash,
            'hash': current_hash
        }
        
        self.chain.append(new_block)
        self._save_ledger()
        return new_block

    def verify_integrity(self):
        for i in range(1, len(self.chain)):
            current = self.chain[i]
            previous = self.chain[i-1]
            
            # Check if recorded hash is correct
            recomputed_hash = self._calculate_hash(
                current['index'], 
                current['previous_hash'], 
                current['timestamp'], 
                current['data']
            )
            if current['hash'] != recomputed_hash:
                return False, f"Block {i} hash modified"
            
            # Check if links are correct
            if current['previous_hash'] != previous['hash']:
                return False, f"Chain broken at block {i}"
                
        return True, "Integrity verified"

    def _save_ledger(self):
        with open(LEDGER_FILE, 'w') as f:
            json.dump(self.chain, f, indent=4)

    def _load_ledger(self):
        if os.path.exists(LEDGER_FILE):
            try:
                with open(LEDGER_FILE, 'r') as f:
                    self.chain = json.load(f)
            except:
                self.chain = []

    def get_record_by_hash(self, doc_hash):
        for block in self.chain:
            if isinstance(block['data'], dict) and block['data'].get('image_hash') == doc_hash:
                return block
        return None

    def get_record_by_doc_id(self, doc_id):
        for block in self.chain:
            if isinstance(block['data'], dict) and block['data'].get('doc_id') == doc_id:
                return block['data']
        return None
