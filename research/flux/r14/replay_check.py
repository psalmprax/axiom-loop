import json,sys
for a,b in zip(sys.argv[1::2],sys.argv[2::2],strict=True):
 assert json.load(open(a))==json.load(open(b)),(a,b)
print("All deterministic evidence reproduced")
