#! /usr/bin/env python

from py_ecc.bls import G2ProofOfPossession as bls
import logging
import struct


def get_bls_privkey(privkey):
	privintval = 0
	if isinstance(privkey[0], int):
		idx = 0
		while idx < len(privkey):
			ccval = (privkey[idx] << (idx * 8))
			privintval += ccval
			idx += 1
	else:
		idx = 0
		while idx < len(privkey):
			val = struct.unpack('B',privkey[idx])
			ccval = (val << (8 * idx))
			privintval += ccval
			idx += 1
	return privintval


def bls_sign(privkey,msg):
	privint = get_bls_privkey(privkey)
	logging.info('privint 0x%x'%(privint))
	return bls.Sign(privint, msg)

