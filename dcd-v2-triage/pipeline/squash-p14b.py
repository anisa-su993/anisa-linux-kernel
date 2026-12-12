# P14 (second pass, r6; folded into squash-p14.py in r11): a forced release
# is not answered, so the recovery paragraph must not say it is
# "acknowledged".  Kept as a check.
p = 'Documentation/driver-api/cxl/linux/cxl-driver.rst'
s = open(p).read()
assert s.count('a forced release of it needs\nno answer at all.') == 1
assert 'whether\ncooperative or forced, is acknowledged' not in s
print("p14b ok")
