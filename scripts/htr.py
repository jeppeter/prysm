#! /usr/bin/env python


import logging
import hashlib
import struct

from strop import dump_buffer,dump_ints,ints_to_bytes


zero_hashs = []

def depth(chkcnt):
	reti = 0
	while True:
		if (chkcnt) <= (1 << reti):
			return reti
		reti += 1

def element_len(inb):
	reti = len(inb)
	reti = reti >> 5
	return reti

def get_element(inb,idx):
	offi = idx << 5
	if len(inb) < (offi + 32):
		raise Exception('need %d > len %d'%(offi+32,len(inb)))
	return inb[offi:offi+32]

def init_zero_hashs():
	if len(zero_hashs) != 0:
		return
	zero_hashs.append([])
	while len(zero_hashs[0]) < 32:
		zero_hashs[0].append(0)
	idx = 0
	while idx < 100:
		jdx = 0
		curval = b''
		while jdx < len(zero_hashs[idx]):
			curval += struct.pack('B',zero_hashs[idx][jdx])
			jdx += 1
		curval += curval

		m = hashlib.sha256()
		m.update(curval)
		nval = m.digest()
		zero_hashs.append([])
		idx += 1
		jdx = 0
		while jdx < len(nval):
			if isinstance(nval[jdx],int):
				v = nval[jdx]
			else:
				v = struct.unpack('B',nval[jdx])[0]
			zero_hashs[idx].append(v)
			jdx += 1
	return



def zero_hash_bytes(idx):
	outb = b''
	init_zero_hashs()
	curzero = zero_hashs[idx]
	idx = 0
	while idx < len(curzero):
		outb += struct.pack('B',curzero[idx])
		idx += 1
	return outb

def hash_pair(inb):
	outb = b''
	# now first to check 
	if (len(inb) % 64) != 0:
		raise Exception('need 64 align %d'%(len(inb)))
	idx = 0
	
	cnt = element_len(inb)
	logging.info('cnt %d'%(cnt))
	while idx < cnt:
		h = hashlib.sha256()
		h.update(get_element(inb,idx))
		h.update(get_element(inb,idx+1))
		outb += h.digest()
		logging.info('%s'%(dump_buffer(outb,'outb')))
		idx += 2
	return outb

def merkleize_chunk(inb,chkcnt):
	dep = depth(chkcnt)
	if len(inb) == 0:
		logging.info('return zero_bytes %d'%(dep))
		return zero_hash_bytes(dep)
	idx = 0
	while idx < dep:
		layerlen = element_len(inb)
		oddval = False
		if (layerlen % 2) != 0:
			oddval = True
		if oddval:
			inb += zero_hash_bytes(idx)
		logging.info('%s'%(dump_buffer(inb,'inb %d'%(idx))))
		outb = hash_pair(inb)
		logging.info('%s'%(dump_buffer(outb,'%d step'%(idx))))
		inb = outb
		idx += 1
	logging.info('%s'%(dump_buffer(inb,'out')))
	return inb



def merkleize_input(inb,limit):
	chkcnt = (len(inb) + 31) >> 5
	logging.info('inb %d chkcnt %d'%(len(inb),chkcnt))
	if limit == 0:
		res = merkleize_chunk(inb,chkcnt)	
	else:
		res = merkleize_chunk(inb,limit)
	return res


class MerkleHash(object):
	def __init__(self):
		self.buf = b''
		return

	def append_bytes(self,inb):
		self.buf += inb
		logging.info('%s'%(dump_buffer(self.buf,'buf')))
		idx = 0
		if (len(inb) % 32) != 0:
			idx = len(inb)
			while (idx % 32) != 0:
				self.buf += b'\x00'
				idx += 1
		logging.info('%s'%(dump_buffer(self.buf,'after buf')))
		return

	def index(self):
		return len(self.buf)


	def put_bytes(self,inb):
		logging.info('%s'%(dump_buffer(inb,'put_bytes')))
		if len(inb) <= 32:
			self.buf += inb
			logging.info('%s'%(dump_buffer(self.buf)))
			return
		idx = self.index()
		self.append_bytes(inb)
		self.merkleize(idx)
		logging.info('%s'%(dump_buffer(self.buf)))
		return

	def put_uint64(self,v64):
		inb = struct.pack('<q',v64)
		self.append_bytes(inb)
		return

	def merkleize(self,idx):
		outb = merkleize_input(self.buf[idx:],0)
		logging.info('%s'%(dump_buffer(outb,'outb')))
		self.buf = self.buf[:idx]
		self.buf += outb
		return

	def hash_root(self):
		if len(self.buf) != 32:
			raise Exception('buf len %d != 32'%(len(self.buf)))
		return self.buf

class DepositMessage(object):
	def __init__(self,rdict):
		self.pubkeys = ints_to_bytes(rdict['public'])
		self.cred = ints_to_bytes(rdict['cred'])
		self.amount = rdict['amount']
		return

	def hash_root(self):
		mk = MerkleHash()
		idx = mk.index()
		mk.put_bytes(self.pubkeys)
		mk.put_bytes(self.cred)
		mk.put_uint64(self.amount)
		mk.merkleize(idx)
		return mk.buf