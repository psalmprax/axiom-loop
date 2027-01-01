from gauge import *
# E: exact fixed raw residual predicted from initial masks
norm=div(DUAL[E[:,69:]],B[None,69:])
for label,X in [('raw',E[:,69:]),('dual',DUAL[E[:,69:]]),('norm',norm),('dualed_norm',D2[norm]),('mult_B',mul(DUAL[E[:,69:]],B[None,69:])),('dualed_mult_B',D2[mul(DUAL[E[:,69:]],B[None,69:])])]:
 print(label,'match',np.sum(R1[:,69:]==X),X.size)
